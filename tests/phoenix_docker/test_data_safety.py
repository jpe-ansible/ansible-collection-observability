"""Evaluate the role's dump and retention gates without a database or HTTP service."""

from pathlib import Path
import shlex

from ansible.plugins.filter.core import to_bool
from jinja2 import StrictUndefined
from jinja2.nativetypes import NativeEnvironment
import pytest
import yaml


ROLE = Path(__file__).resolve().parents[2] / "roles/phoenix_docker"
DEFAULTS = yaml.safe_load((ROLE / "defaults/main.yml").read_text())
MAIN = yaml.safe_load((ROLE / "tasks/main.yml").read_text())
PREDUMP = yaml.safe_load((ROLE / "tasks/predump.yml").read_text())
DUMP = next(task for task in PREDUMP if "block" in task)
STEPS = DUMP["block"]
COMPOSE = "community.docker.docker_compose_v2"
EXEC = "community.docker.docker_compose_v2_exec"
ENV = NativeEnvironment(undefined=StrictUndefined)
ENV.filters["bool"] = to_bool


def _allowed(expressions, **values):
    if isinstance(expressions, str):
        expressions = [expressions]
    return all(ENV.compile_expression(expression)(values) for expression in expressions)


def test_dump_is_opt_out_but_compose_always_reconciles():
    prepare = next(t for t in MAIN if t.get("ansible.builtin.import_tasks") == "predump.yml")
    write = next(t for t in MAIN if "ansible.builtin.template" in t)
    deploy = next(t for t in MAIN if COMPOSE in t)
    assert MAIN.index(prepare) < MAIN.index(write) < MAIN.index(deploy)
    assert "phoenix_docker_predump" in prepare["tags"]
    assert "when" not in write and "when" not in deploy
    assert write["no_log"] and write["ansible.builtin.template"]["mode"] == "0600"
    assert DEFAULTS["phoenix_docker_predump_enabled"] is True
    assert not any(_allowed(t["when"], phoenix_docker_predump_enabled=False) for t in PREDUMP)
    preview = next(t for t in PREDUMP if "ansible.builtin.template" in t)
    assert preview["check_mode"] and not preview["diff"] and preview["no_log"]
    assert preview["ansible.builtin.template"] == write["ansible.builtin.template"]
    assert STEPS[0][COMPOSE]["recreate"] == "never"
    assert STEPS[0][COMPOSE]["services"] == ["{{ phoenix_docker_postgres_service }}"]


@pytest.mark.parametrize("exists, changed, check, dump", [
    (True, True, False, True), (False, True, False, False),
    (True, False, False, False), (True, True, True, False),
])
def test_only_a_real_change_to_an_existing_database_starts_a_dump(exists, changed, check, dump):
    assert _allowed(DUMP["when"], phoenix_docker_predump_enabled=True, ansible_check_mode=check,
                    phoenix_docker_postgres_version={"stat": {"exists": exists}},
                    phoenix_docker_compose_preview={"changed": changed}) is dump


@pytest.mark.parametrize("rc, complete, stop, cleanup", [
    (0, False, True, False), (1, False, False, True), (1, True, False, False),
])
def test_partial_cleanup_never_races_a_running_or_completed_dump(rc, complete, stop, cleanup):
    probe = next(t for t in STEPS if t.get("register") == "phoenix_docker_predump_process_check")
    guard = next(t for t in STEPS if "ansible.builtin.assert" in t)
    running = next(t for t in STEPS if "ansible.builtin.fail" in t)
    partial = next(t for t in STEPS if "ansible.builtin.file" in t)
    legacy = next(t for t in STEPS if "ansible.builtin.find" in t)
    remove = next(t for t in STEPS if "loop" in t)
    assert STEPS.index(probe) < STEPS.index(guard) < STEPS.index(running) < STEPS.index(partial)
    assert probe["no_log"] and "pg_dump" in shlex.split(probe[EXEC]["argv"][-1])
    checks = guard["ansible.builtin.assert"]["that"]
    assert not _allowed(checks, phoenix_docker_predump_process_check={"rc": 2})
    values = {
        "phoenix_docker_predump_process_check": {"rc": rc},
        "phoenix_docker_predump_work_stat": {"stat": {"exists": True}},
        "phoenix_docker_predump_done_stat": {"stat": {"exists": complete}},
    }
    assert _allowed(checks, **values)
    assert _allowed(running["when"], **values) is stop
    assert _allowed(partial["when"], **values) is cleanup
    assert partial["ansible.builtin.file"]["state"] == remove["ansible.builtin.file"]["state"] == "absent"
    for task in (legacy, remove):
        assert _allowed(task["when"], **values) is (rc == 1)
    pattern = ENV.from_string(legacy["ansible.builtin.find"]["patterns"]).render(DEFAULTS)
    assert pattern == "phoenix-pre-change-2*.dump"


def test_detached_dump_marks_success_and_stops_the_run_until_the_next_pass():
    start = next(t for t in STEPS if t.get(EXEC, {}).get("detach"))
    stop = STEPS[STEPS.index(start) + 1]
    assert "ansible.builtin.fail" in stop and start["no_log"]
    command = ENV.from_string(start[EXEC]["argv"][-1]).render(
        DEFAULTS | {"phoenix_docker_predump_work_name": "work.dump", "phoenix_docker_predump_done_name": "done"})
    args = shlex.split(command)
    assert args[:2] == ["pg_dump", "--format=custom"]
    assert args[-4:] == ["/var/lib/postgresql/data/work.dump", "&&", "touch", "/var/lib/postgresql/data/done"]
    for task in (start, stop):
        assert _allowed(task["when"], phoenix_docker_predump_work_after_cleanup_stat={"stat": {"exists": False}},
                        phoenix_docker_predump_done_stat={"stat": {"exists": False}})


def test_completed_dump_must_be_readable_private_and_outside_database_storage():
    restore = next(t for t in STEPS if t.get("register") == "phoenix_docker_predump_restore_list")
    copy = next(t for t in STEPS if "ansible.builtin.copy" in t)
    directory = next(t["ansible.builtin.file"] for t in STEPS if t.get("ansible.builtin.file", {}).get("state") == "directory")
    assert restore[EXEC]["argv"][:2] == ["pg_restore", "--list"]
    assert STEPS.index(restore) < STEPS.index(copy)
    for rc, output, failure in [(0, "table", False), (0, "", True), (1, "partial", True)]:
        assert _allowed(restore["failed_when"], phoenix_docker_predump_restore_list={"rc": rc, "stdout": output}) is failure
    assert directory["mode"] == "0700"
    saved = copy["ansible.builtin.copy"]
    assert saved["mode"] == "0600" and saved["owner"] == saved["group"] == "root"
    data = ENV.from_string(DEFAULTS["phoenix_docker_postgres_data_dir"]).render(DEFAULTS)
    dumps = ENV.from_string(DEFAULTS["phoenix_docker_dump_dir"]).render(DEFAULTS)
    dest = ENV.from_string(saved["dest"]).render(phoenix_docker_dump_dir=dumps, phoenix_docker_predump_filename="saved.dump")
    assert Path(dest).parent == Path(data).parent / "dumps" != Path(data)
    assert "phoenix_docker_dump_dir" not in (ROLE / "templates/docker-compose.yml.j2").read_text()
    name = next(t["ansible.builtin.set_fact"] for t in STEPS if "ansible.builtin.set_fact" in t)
    assert name["phoenix_docker_predump_filename"].endswith(".dump")
    cleaned = [t["ansible.builtin.file"]["path"] for t in STEPS[STEPS.index(copy) + 1:]
               if t.get("ansible.builtin.file", {}).get("state") == "absent"]
    assert len(cleaned) == 2 and len(set(cleaned)) == 2
    final = next(t for t in reversed(STEPS) if "ansible.builtin.assert" in t)
    for regular, size in [(True, 0), (False, 12), (True, 12)]:
        info = {"stat": {"exists": True, "isreg": regular, "size": size}}
        assert _allowed(final["ansible.builtin.assert"]["that"],
                        phoenix_docker_predump_final_stat=info) is (regular and size > 0)


READ, PATCH = [t for t in MAIN if t.get("ansible.builtin.uri", {}).get("url", "").endswith("/graphql")]
READABLE = MAIN[MAIN.index(READ) + 1]["ansible.builtin.assert"]["that"]


def test_retention_calls_follow_readiness_protect_the_token_and_reject_graphql_errors():
    deploy = next(t for t in MAIN if COMPOSE in t)
    wait = next(t for t in MAIN if "ansible.builtin.wait_for" in t)
    assert MAIN.index(deploy) < MAIN.index(wait) < MAIN.index(READ) < MAIN.index(PATCH)
    assert READ["changed_when"] is False and PATCH["changed_when"] is True
    query = READ["ansible.builtin.uri"]["body"]["query"]
    assert "defaultProjectTraceRetentionPolicy" in query and "TraceRetentionRuleMaxDays" in query
    for task in (READ, PATCH):
        request = task["ansible.builtin.uri"]
        assert task["no_log"] and request["method"] == "POST"
        header = ENV.from_string(request["headers"]["Authorization"]).render(phoenix_docker_admin_secret="fixture")
        assert header == "Bearer fixture"
        assert not _allowed(task["when"], ansible_check_mode=True)
        for errors in ([], [{"message": "denied"}]):
            response = {"json": {"errors": errors}}
            assert _allowed(task["failed_when"], **{task["register"]: response}) is bool(errors)
    assert not _allowed(READABLE, phoenix_docker_retention_current={"json": {"errors": ["denied"]}})
    assert not _allowed(READABLE, phoenix_docker_retention_current={"json": {"data": {"defaultProjectTraceRetentionPolicy": {}}}})


@pytest.mark.parametrize("live, desired, patch", [(0, 0, False), (30, 0, True), (0, 7, True), (7, 7, False)])
def test_retention_changes_only_the_live_policy_and_sends_days_as_a_number(live, desired, patch):
    policy = {"id": "fixture-id", "rule": {"maxDays": live}}
    values = {
        "ansible_check_mode": False,
        "phoenix_docker_retention_current": {"json": {"data": {"defaultProjectTraceRetentionPolicy": policy}}},
        "phoenix_docker_retention_days": str(desired),
    }
    assert _allowed(READABLE, **values)
    assert _allowed(PATCH["when"], **values) is patch
    body = ENV.from_string(PATCH["ansible.builtin.uri"]["body"]).render(values | PATCH["vars"])
    assert body["variables"]["input"] == {"id": "fixture-id", "rule": {"maxDays": {"maxDays": desired}}}
    assert "patchProjectTraceRetentionPolicy" in body["query"]
    assert "$input: PatchProjectTraceRetentionPolicyInput!" in body["query"]


@pytest.mark.parametrize("desired, patch", [(0, False), (7, True)])
def test_a_live_policy_without_a_day_limit_counts_as_zero(desired, patch):
    policy = {"id": "fixture-id", "rule": {}}
    current = {"json": {"data": {"defaultProjectTraceRetentionPolicy": policy}}}
    assert _allowed(PATCH["when"], ansible_check_mode=False, phoenix_docker_retention_current=current,
                    phoenix_docker_retention_days=desired) is patch


def test_the_role_never_sets_the_owner_of_the_database_directory():
    paths = [ENV.from_string(d["path"]).render(DEFAULTS) for d in DEFAULTS["phoenix_docker_directories"]]
    assert paths == [DEFAULTS["phoenix_docker_data_dir"]]
