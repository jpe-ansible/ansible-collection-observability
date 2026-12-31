"""Check the Langfuse role inputs, Compose wiring, and safety contracts."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

from ansible.plugins.filter.core import to_bool
from ansible.plugins.filter.urlsplit import split_url
import pytest

import jinja2
import yaml


ROLE = Path(__file__).resolve().parents[2] / "roles/langfuse_docker"


def _defaults() -> dict:
    defaults = {}
    for path in sorted((ROLE / "defaults/main").glob("*.yml")):
        defaults.update(yaml.safe_load(path.read_text(encoding="utf-8")))
    return defaults


def _compose(**overrides) -> dict:
    context = _defaults()
    context.update({
        "role_path": str(ROLE),
        "langfuse_docker_clickhouse_endpoint": "embedded",
        "langfuse_docker_web_port": 31847,
        "langfuse_docker_hostname": "langfuse.example.invalid",
        "langfuse_docker_s3_bucket": "fixture-bucket",
        "langfuse_docker_s3_region": "fixture-region-1",
        "langfuse_docker_s3_endpoint": "https://storage.example.invalid",
        "langfuse_docker_s3_access_key_id": "fixture-access",
        "langfuse_docker_s3_secret_access_key": "fixture-storage-secret",
        "langfuse_docker_postgres_password": "fixture-postgres-secret",
        "langfuse_docker_clickhouse_password": "fixture-clickhouse-secret",
        "langfuse_docker_redis_auth": "fixture-redis-secret",
        "langfuse_docker_init_org": "fixture-org",
        "langfuse_docker_init_project": "fixture-project",
        "langfuse_docker_init_user_email": "admin@example.invalid",
        "langfuse_docker_init_user_password": "fixture-init-secret",
        "langfuse_docker_init_public_key": "fixture-public-key",
        "langfuse_docker_init_secret_key": "fixture-init-secret-key",
        "langfuse_docker_router_base_url": "https://router.example.invalid/v1",
        "langfuse_docker_router_secret_key": "fixture-router-secret",
        "langfuse_docker_nextauth_secret": "n" * 48,
        "langfuse_docker_salt": "s" * 48,
        "langfuse_docker_encryption_key": "e" * 64,
        "langfuse_docker_secrets": {
            "nextauth_secret": "n" * 48,
            "salt": "s" * 48,
            "encryption_key": "e" * 64,
        },
    })
    context.update(overrides)
    environment = jinja2.Environment(undefined=jinja2.StrictUndefined)
    environment.filters.update(bool=to_bool, urlsplit=split_url)
    for name, value in context.items():
        if isinstance(value, str) and "{{" in value and "{%" not in value:
            context[name] = environment.from_string(value).render(context)
    template = environment.from_string(
        (ROLE / "templates/docker-compose.yml.j2").read_text(encoding="utf-8")
    )
    return yaml.safe_load(template.render(**context))


def test_redis_password_is_only_in_its_configuration_and_the_client_environment():
    password = "fixture-redis-password"
    redis = _compose(langfuse_docker_redis_auth=password)["services"]["redis"]
    assert redis.pop("environment") == {"REDISCLI_AUTH": password}
    assert password not in str(redis)
    assert f"{_defaults()['langfuse_docker_data_dir']}/redis.conf:{redis['command'][1]}:ro" in redis["volumes"]

    config = jinja2.Environment()
    config.filters["to_json"] = json.dumps
    template = config.from_string((ROLE / "templates/redis.conf.j2").read_text(encoding="utf-8"))
    lines = template.render(langfuse_docker_redis_auth=password).splitlines()
    assert lines[0] == f"requirepass {json.dumps(password)}"


def test_role_arguments_have_no_environment_specific_defaults_and_match_required_values():
    defaults = _defaults()
    options = yaml.safe_load(
        (ROLE / "meta/argument_specs.yml").read_text(encoding="utf-8")
    )["argument_specs"]["main"]["options"]
    required_inputs = {
        "langfuse_docker_stage0_dataset_name",
        "langfuse_docker_clickhouse_endpoint",
        "langfuse_docker_s3_bucket",
        "langfuse_docker_s3_region",
        "langfuse_docker_init_org",
        "langfuse_docker_init_project",
        "langfuse_docker_web_port",
        "langfuse_docker_hostname",
        "langfuse_docker_s3_endpoint",
        "langfuse_docker_s3_access_key_id",
        "langfuse_docker_s3_secret_access_key",
        "langfuse_docker_postgres_password",
        "langfuse_docker_redis_auth",
        "langfuse_docker_init_user_email",
        "langfuse_docker_init_user_password",
        "langfuse_docker_init_public_key",
        "langfuse_docker_init_secret_key",
        "langfuse_docker_router_base_url",
        "langfuse_docker_router_secret_key",
        "langfuse_docker_nextauth_secret",
        "langfuse_docker_salt",
        "langfuse_docker_encryption_key",
    }

    assert set(defaults) <= set(options)
    assert {name for name, option in options.items() if option.get("required")} == required_inputs
    assert all("default" not in options[name] for name in required_inputs)
    assert not required_inputs.intersection(defaults)
    for name, spec in options.items():
        if name.endswith(("_password", "_secret", "_salt", "_auth", "_secret_key", "_encryption_key")):
            assert spec["no_log"], name


@pytest.mark.parametrize("queues, expected", [({}, (75, 2)), ({
    "langfuse_docker_ingestion_queue_concurrency": 7,
    "langfuse_docker_otel_ingestion_queue_concurrency": 3,
}, (7, 3))])
def test_ingestion_pools_reserve_at_least_ten_postgres_connections(queues, expected):
    services = _compose(**queues)["services"]
    worker = services["langfuse-worker"]["environment"]
    maximum = int(services["postgres"]["command"].split("max_connections=")[1])
    limits = [
        int(parse_qs(urlsplit(service["environment"]["DATABASE_URL"]).query)["connection_limit"][0])
        for name, service in services.items() if name.startswith("langfuse-")
    ]
    assert maximum == 200
    assert (int(worker["LANGFUSE_INGESTION_QUEUE_PROCESSING_CONCURRENCY"]),
            int(worker["LANGFUSE_OTEL_INGESTION_QUEUE_PROCESSING_CONCURRENCY"])) == expected
    assert sorted(limits) == sorted([20, *[sum(expected) + 3] * 2])
    assert maximum - sum(limits) >= 10


def test_rendered_compose_uses_caller_inputs_and_keeps_required_services_healthy():
    compose = _compose()
    services = compose["services"]
    worker = services["langfuse-worker"]["environment"]
    web = services["langfuse-web"]

    assert set(services) == {
        "postgres", "clickhouse", "redis", "redis-exporter", "langfuse-worker", "langfuse-worker-2", "langfuse-web",
    }
    assert services["redis"]["stop_grace_period"] == "5m"
    assert web["ports"] == ["31847:3000"]
    assert web["environment"]["NEXTAUTH_URL"] == "https://langfuse.example.invalid"
    assert worker["LANGFUSE_S3_EVENT_UPLOAD_BUCKET"] == "fixture-bucket"
    assert worker["LANGFUSE_S3_EVENT_UPLOAD_REGION"] == "fixture-region-1"
    assert worker["LANGFUSE_S3_CONCURRENT_READS"] == "50"
    assert worker["LANGFUSE_S3_CONCURRENT_WRITES"] == "200"
    assert worker["LANGFUSE_ENABLE_REDIS_SEEN_EVENT_CACHE"] == "true"
    assert worker["LANGFUSE_SKIP_INGESTION_CLICKHOUSE_READ_MIN_PROJECT_CREATE_DATE"] == "2025-01-01"
    assert worker["LANGFUSE_LLM_CONNECTION_WHITELISTED_HOST"] == "router.example.invalid"
    assert "LANGFUSE_CODE_EVAL_DISPATCHER" not in worker
    assert "AUTH_CUSTOM_CLIENT_SECRET" not in web["environment"]
    assert web["environment"]["AUTH_DISABLE_SIGNUP"] == "true"
    assert "failIfQueueConsumptionStuck=true" in services["langfuse-worker"]["healthcheck"]["test"][-1]
    for service in ("langfuse-worker", "langfuse-web"):
        assert services[service]["depends_on"] == {
            "postgres": {"condition": "service_healthy"},
            "clickhouse": {"condition": "service_healthy"},
            "redis": {"condition": "service_healthy"},
        }


def test_redis_exporter_reports_the_length_of_both_ingestion_queues():
    services = _compose(langfuse_docker_redis_exporter_port=39121)["services"]
    exporter = services["redis-exporter"]
    assert exporter["ports"] == ["39121:9121"]
    assert exporter["environment"]["REDIS_ADDR"] == "redis://redis:6379"
    assert exporter["environment"]["REDIS_PASSWORD"] == services["langfuse-worker"]["environment"]["REDIS_AUTH"]
    assert exporter["environment"]["REDIS_EXPORTER_CHECK_SINGLE_KEYS"].split(",") == [
        f"bull:{queue}:{state}" for queue in ("ingestion-queue", "otel-ingestion-queue") for state in ("wait", "failed")
    ]


def test_external_storage_and_extra_workers_keep_web_credentials_private():
    services = _compose(
        langfuse_docker_clickhouse_endpoint="external",
        langfuse_docker_clickhouse_external_url="http://db.example.invalid:8123",
        langfuse_docker_clickhouse_external_migration_url="clickhouse://db.example.invalid:9000",
        langfuse_docker_clickhouse_external_password="fixture-external",
        langfuse_docker_worker_count=2,
        langfuse_docker_postgres_max_connections=300,
        langfuse_docker_auth_custom_issuer="https://issuer.example.invalid",
        langfuse_docker_auth_custom_client_secret="fixture-oidc",
        langfuse_docker_stage0_eval_reconcile_enabled=True,
    )["services"]
    assert "clickhouse" not in services
    assert "ports" not in services["langfuse-worker-2"]
    assert services["langfuse-worker-2"]["environment"] == services["langfuse-worker"]["environment"]
    assert "langfuse-worker-2:3030" in services["langfuse-worker-2"]["healthcheck"]["test"][-1]
    assert "clickhouse" not in services["langfuse-web"]["depends_on"]
    web = services["langfuse-web"]["environment"]
    assert web["CLICKHOUSE_PASSWORD"] == "fixture-external"
    assert web["CLICKHOUSE_USER"] == "langfuse"
    assert web["CLICKHOUSE_DB"] == "default"
    assert web["CLICKHOUSE_CLUSTER_ENABLED"] == "false"
    assert web["AUTH_CUSTOM_CLIENT_SECRET"] == "fixture-oidc"
    assert web["LANGFUSE_INIT_PROJECT_SECRET_KEY"] == "fixture-init-secret-key"
    assert web["NEXTAUTH_SECRET"] == "n" * 48
    for name in ("langfuse-worker", "langfuse-worker-2"):
        worker = services[name]["environment"]
        assert "clickhouse" not in services[name]["depends_on"]
        assert worker["CLICKHOUSE_PASSWORD"] == "fixture-external"
        assert worker["CLICKHOUSE_URL"] == "http://db.example.invalid:8123"
        assert worker["CLICKHOUSE_MIGRATION_URL"] == "clickhouse://db.example.invalid:9000"
        assert worker["LANGFUSE_CODE_EVAL_DISPATCHER"] == "insecure-local"
        assert worker["QUEUE_CONSUMER_CODE_EVAL_EXECUTION_QUEUE_IS_ENABLED"] == "true"
        assert not {"NEXTAUTH_SECRET", "AUTH_CUSTOM_CLIENT_SECRET", "LANGFUSE_INIT_PROJECT_SECRET_KEY"} & worker.keys()


@pytest.mark.parametrize("case", ["missing", "match", "mismatch", "short-salt", "short-secret", "invalid-key"])
def test_secret_files_reject_invalid_or_changed_inputs_without_replacement(tmp_path, case):
    secrets = {"nextauth_secret": "n" * 48, "salt": "s" * 48, "encryption_key": "a" * 64}
    values = dict(secrets)
    if case == "mismatch":
        values["salt"] = "x" * 48
    elif case == "short-salt":
        values["salt"] = "s"
    elif case == "short-secret":
        values["nextauth_secret"] = "n"
    elif case == "invalid-key":
        values["encryption_key"] = "z" * 64
    existing = secrets if case == "mismatch" else values
    if case != "missing":
        for name, value in existing.items():
            (tmp_path / f".{name}").write_text(value)
    play = tmp_path / "secrets.yml"
    play.write_text(yaml.safe_dump([{
        "hosts": "localhost", "gather_facts": False,
        "vars": {"langfuse_docker_data_dir": str(tmp_path),
                 **{"langfuse_docker_" + k: v for k, v in values.items()}},
        "tasks": [{"ansible.builtin.import_tasks": str(ROLE / "tasks/seed_secrets.yml")}],
    }]))
    command = ["ansible-playbook", "-i", "localhost,", "-c", "local", str(play)]
    if case == "missing":
        command.append("--check")
    result = subprocess.run(command, capture_output=True, text=True, timeout=60, check=False)
    assert result.returncode == (0 if case in {"match", "missing"} else 2), result.stdout
    if case == "missing":
        assert "changed=1" in result.stdout
    for name, value in existing.items():
        if case != "missing":
            assert (tmp_path / f".{name}").read_text() == value
        if len(value) > 1:
            assert value not in result.stdout + result.stderr


def test_secret_creation_is_root_only_and_cannot_overwrite_existing_files():
    tasks = yaml.safe_load((ROLE / "tasks/seed_secrets.yml").read_text())
    assert all(task["no_log"] for task in tasks)
    copy = next(task["ansible.builtin.copy"] for task in tasks if "ansible.builtin.copy" in task)
    assert copy["force"] is False
    assert copy["owner"] == copy["group"] == "root"
    assert copy["mode"] == "0600"


def test_embedded_clickhouse_configs_are_read_only_and_backups_are_on_the_data_mount():
    defaults = _defaults()
    volumes = _compose()["services"]["clickhouse"]["volumes"]
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text())
    for name in ("system_logs.xml", "backups.xml"):
        mount = next(v for v in volumes if f":/etc/clickhouse-server/config.d/{name}:ro" in v)
        dest = next(t["ansible.builtin.template"]["dest"] for t in tasks
                    if t.get("ansible.builtin.template", {}).get("dest", "").endswith("/" + name))
        assert mount.split(":")[0] == jinja2.Template(dest).render(
            langfuse_docker_clickhouse_config_dir="/opt/langfuse/clickhouse/config")
    config = ElementTree.parse(ROLE / "templates/config.d/backups.xml.j2")
    assert config.findtext("backups/allowed_path") == "/var/lib/clickhouse/backups/"
    path = defaults["langfuse_docker_clickhouse_backups_dir"]
    assert jinja2.Template(path).render(langfuse_docker_clickhouse_data_dir="/data") == "/data/backups"
    directory = next(d for d in defaults["langfuse_docker_directories"] if "backups" in d["path"])
    assert directory["mode"] == "0750"
    assert directory["owner"] == directory["group"] == "{{ langfuse_docker_clickhouse_uid }}"


def test_embedded_upgrades_require_a_stopped_private_archive_before_the_first_hop():
    defaults = _defaults()
    assert defaults["langfuse_docker_clickhouse_upgrade_path"][-1] == defaults["langfuse_docker_clickhouse_version"]
    tasks = yaml.safe_load((ROLE / "tasks/upgrade.yml").read_text())
    modules = [next(k for k in task if k.startswith(("ansible.", "community."))) for task in tasks]
    stop = modules.index("community.docker.docker_compose_v2")
    archive = modules.index("community.general.archive")
    assert modules.index("ansible.builtin.assert") < stop < archive < modules.index("ansible.builtin.include_tasks")
    assert tasks[stop][modules[stop]]["state"] == "stopped"
    assert "ansible.builtin.assert" in modules[stop + 1:archive]
    assert tasks[archive][modules[archive]]["mode"] == "0600"
    assert tasks[archive]["when"] == tasks[stop]["when"]
    assert not any(task.get("failed_when") is False for task in tasks)


def test_docker_stops_later_than_the_redis_grace_period():
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text(encoding="utf-8"))
    limit = next(task["ansible.builtin.copy"]["content"] for task in tasks
                 if task.get("notify") == "Reload systemd for the Docker stop limit")
    grace = _compose()["services"]["redis"]["stop_grace_period"]
    assert int(limit.split("TimeoutStopSec=")[1]) > int(grace.removesuffix("m")) * 60
