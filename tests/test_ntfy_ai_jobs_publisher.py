"""Check the ntfy publisher's access, secret, and token publication contracts."""

import json
import os
from pathlib import Path

import jinja2
import pytest
import yaml
from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar, trust_as_template

ROOT = Path(__file__).resolve().parents[1]
COLLECTIONS = Path(os.environ.get("ANSIBLE_COLLECTIONS_PATH", ROOT / ".ansible/collections")) / "ansible_collections"
NTFY = ROOT / "roles/ntfy_docker"
HOMELAB_ROLES = COLLECTIONS / "dryvist/homelab/roles"
USER = "ai-jobs-publisher"
TOPIC = "ai-jobs"
TOPICS = {TOPIC, "info"}


def _yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _task(name: str, tasks: list[dict] | None = None) -> dict:
    for task in tasks if tasks is not None else _yaml(NTFY / "tasks/ai_jobs_publisher.yml"):
        if task.get("name") == name:
            return task
    raise AssertionError(f"task {name!r} not found")


def _render(expr, variables: dict):
    templar = Templar(loader=DataLoader())
    templar.available_variables = variables
    return templar.template(trust_as_template(expr))


def _holds(conditions, variables: dict) -> bool:
    if not isinstance(conditions, list):
        conditions = [conditions]
    return all(bool(_render("{{ " + condition + " }}", variables)) for condition in conditions)


def _vars(**extra) -> dict:
    variables = {
        "ntfy_docker_container_name": "ntfy",
        "ntfy_docker_ai_jobs_user": USER,
        "ntfy_docker_ai_jobs_topic": TOPIC,
        "ntfy_docker_ai_jobs_token_label": "ai-jobs-dispatcher",
    }
    variables.update(extra)
    return variables


def _argv(task: dict, variables: dict) -> list[str]:
    return [_render(arg, variables) for arg in task["ansible.builtin.command"]["argv"]]


def _template(name: str, **variables) -> str:
    env = jinja2.Environment(trim_blocks=True, undefined=jinja2.StrictUndefined)
    env.filters["bool"] = lambda value: str(value).lower() in {"1", "true", "yes", "on"}
    defaults = {
        "ntfy_docker_base_url": "https://ntfy.example.test",
        "ntfy_docker_cache_duration": "12h",
        "ntfy_docker_attachment_cache_dir": "/var/cache/ntfy/attachments",
        "ntfy_docker_auth_file": "/var/lib/ntfy/user.db",
        "ntfy_docker_auth_dir": "/opt/ntfy/auth",
        "ntfy_docker_data_dir": "/opt/ntfy",
        "ntfy_docker_image": "binwiederhier/ntfy:v0",
        "ntfy_docker_container_name": "ntfy",
        "ntfy_docker_http_port": 8080,
    }
    defaults.update(variables)
    source = (NTFY / "templates" / name).read_text(encoding="utf-8")
    return env.from_string(source).render(**defaults)


def test_the_publisher_templates_only_add_auth_configuration_when_enabled():
    server_off = _template("server.yml.j2", ntfy_docker_ai_jobs_enabled=False)
    server_on = _template("server.yml.j2", ntfy_docker_ai_jobs_enabled=True)
    compose_off = _template("docker-compose.yml.j2", ntfy_docker_ai_jobs_enabled=False)
    compose_on = _template("docker-compose.yml.j2", ntfy_docker_ai_jobs_enabled=True)
    assert server_on == server_off + 'auth-file: "/var/lib/ntfy/user.db"\n'
    assert compose_on.replace("      - /opt/ntfy/auth:/var/lib/ntfy\n", "") == compose_off
    assert "/var/lib/ntfy" not in compose_off


def test_the_auth_directory_and_publisher_stage_are_gated():
    main = _yaml(NTFY / "tasks/main.yml")
    directory = _task("Create ntfy auth directory", main)
    assert directory["when"] == "ntfy_docker_ai_jobs_enabled | bool"
    assert directory["ansible.builtin.file"]["mode"] == "0700"
    stage = _task("Provision the ai-jobs publisher credentials", main)
    assert "ntfy_docker_ai_jobs_enabled | bool" in stage["when"]
    assert "not ansible_check_mode" in stage["when"]
    assert stage["block"][0]["ansible.builtin.include_tasks"] == "ai_jobs_publisher.yml"
    assert stage["rescue"]


def test_the_user_is_non_admin_and_its_password_stays_out_of_argv():
    task = _task("Create the publish-only ntfy user")
    argv = _argv(task, _vars())
    assert "--role=user" in argv
    assert argv[-1] == USER
    assert not any("admin" in arg for arg in argv)
    assert argv[argv.index("--env") + 1] == "NTFY_PASSWORD"
    assert not any(arg.startswith("NTFY_PASSWORD=") for arg in argv)
    assert "NTFY_PASSWORD" in task["environment"]
    assert task["no_log"] is True


@pytest.mark.parametrize(
    ("entries", "reset_expected", "grants_expected"),
    [
        ([], False, {"*", *TOPICS}),
        (["- no access to topic *"], False, TOPICS),
        (
            ["- no access to topic *", "- write-only access to topic ai-jobs", "- write-only access to topic info"],
            False,
            set(),
        ),
        (
            ["- no access to topic *", "- write-only access to topic ai-jobs", "- read-write access to topic other"],
            True,
            {"*", *TOPICS},
        ),
        (["- read-write access to topic ai-jobs"], True, {"*", *TOPICS}),
    ],
)
def test_access_is_write_only_on_the_two_topics_and_resets_drift(entries, reset_expected, grants_expected):
    tasks = _yaml(NTFY / "tasks/ai_jobs_publisher.yml")
    variables = _vars(
        ntfy_docker_ai_jobs_access={
            "stdout_lines": [f"user {USER} (role: user, tier: none)", *entries]
            if entries
            else [f"user {USER} (role: user, tier: none)", "- no topic-specific permissions"]
        }
    )
    facts = _task("Record the user's topic access entries", tasks)["ansible.builtin.set_fact"]
    variables["ntfy_docker_ai_jobs_acl_entries"] = _render(facts["ntfy_docker_ai_jobs_acl_entries"], variables)
    variables["ntfy_docker_ai_jobs_acl_wanted"] = [
        _render(topic, variables) for topic in facts["ntfy_docker_ai_jobs_acl_wanted"]
    ]
    assert set(variables["ntfy_docker_ai_jobs_acl_wanted"]) == TOPICS
    assert _holds(_task("Reset the user's topic access", tasks)["when"], variables) is reset_expected

    variables["ntfy_docker_ai_jobs_acl_reset"] = {"changed": reset_expected}
    grant = _task("Limit the publisher to write-only job reports", tasks)
    for topic in ["*", *sorted(TOPICS)]:
        variables["item"] = topic
        assert _holds(grant["when"], variables) is (topic in grants_expected)
        argv = _argv(grant, variables)
        assert argv[-2:] == [topic, "deny" if topic == "*" else "write-only"]


@pytest.mark.parametrize(
    ("listing", "creates"),
    [
        (f"user {USER} has no access tokens", True),
        (f"user {USER}\n- tk_abcdefghijklmnopqrstuvwxyz123 (ai-jobs-dispatcher), never expires", False),
    ],
)
def test_a_token_is_created_only_when_none_exists(listing, creates):
    task = _task("Create the user's access token")
    assert _holds(task["when"], _vars(ntfy_docker_ai_jobs_tokens={"stdout": listing})) is creates
    assert task["no_log"] is True


@pytest.mark.parametrize(
    ("created", "listed", "expected"),
    [
        ("token tk_newtokenvalue00000000000000 created for user ai-jobs-publisher", "none", "tk_newtokenvalue00000000000000"),
        ("", "user ai-jobs-publisher\n- tk_oldtokenvalue00000000000000 (ai-jobs-dispatcher)", "tk_oldtokenvalue00000000000000"),
    ],
)
def test_the_token_is_resolved_from_creation_or_existing_listing(created, listed, expected):
    expr = _task("Resolve the access token")["ansible.builtin.set_fact"]["ntfy_docker_ai_jobs_token"]
    value = _render(
        expr,
        {
            "ntfy_docker_ai_jobs_token_created": {"stdout": created} if created else {"skipped": True},
            "ntfy_docker_ai_jobs_tokens": {"stdout": listed},
        },
    )
    assert value == expected


def test_only_the_token_is_published_to_openbao():
    task = _task("Publish the access token to OpenBao")
    assert task["ansible.builtin.include_role"] == {
        "name": "dryvist.homelab.openbao_secrets",
        "tasks_from": "publish.yml",
    }
    assert task["vars"]["openbao_secrets_publish_app"] == "open-llm"
    assert list(task["vars"]["openbao_secrets_publish_data"]) == ["NTFY_AI_JOBS_TOKEN"]


PUBLISH = HOMELAB_ROLES / "openbao_secrets/tasks/publish.yml"


def _write_body() -> str:
    def walk(tasks):
        for task in tasks:
            if task.get("name") == "Merge the new fields over the existing secret and write it back":
                return task["ansible.builtin.uri"]["body"]
            for key in ("block", "rescue", "always"):
                found = walk(task.get(key, []))
                if found:
                    return found
        return None

    body = walk(_yaml(PUBLISH))
    assert body, "write task not found"
    return body


def _payload(existing: dict, effective: dict) -> dict:
    body = _render(
        _write_body(),
        {
            "openbao_secrets_publish_existing": existing,
            "openbao_secrets_publish_effective": effective,
        },
    )
    encoded = json.loads(body)
    return {"cas": encoded["options"]["cas"], "data": encoded["data"]}


def test_publishing_the_token_preserves_every_sibling_field():
    existing = {"metadata": {"version": 7}, "secret": {"UNKNOWN_SIBLING": "keep", "NTFY_AI_JOBS_TOKEN": "old"}}
    result = _payload(existing, {"NTFY_AI_JOBS_TOKEN": "new"})
    assert result["data"] == {"UNKNOWN_SIBLING": "keep", "NTFY_AI_JOBS_TOKEN": "new"}


@pytest.mark.parametrize(
    ("existing", "expected_cas"),
    [
        ({"metadata": {"version": 7}, "secret": {"A": "1"}}, 7),
        ({"msg": "Invalid or missing path ['apps/open-llm'] with secret version 'latest'."}, 0),
        ({"metadata": {"version": "3"}, "secret": {}}, 3),
    ],
)
def test_secret_write_uses_integer_compare_and_set(existing, expected_cas):
    result = _payload(existing, {"NTFY_AI_JOBS_TOKEN": "new"})
    assert result["cas"] == expected_cas
    assert isinstance(result["cas"], int)
