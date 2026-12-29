"""Check the rendered services, opt-in restart and caller-owned credentials."""

from pathlib import Path
import shlex
import subprocess

from ansible.plugins.filter.core import to_bool
import jinja2
import pytest
import yaml


ROLE = Path(__file__).resolve().parents[2] / "roles/phoenix_docker"
DEFAULTS = yaml.safe_load((ROLE / "defaults/main.yml").read_text())
OPTIONS = yaml.safe_load((ROLE / "meta/argument_specs.yml").read_text())["argument_specs"]["main"]["options"]
MAIN = yaml.safe_load((ROLE / "tasks/main.yml").read_text())
INPUTS = {
    "phoenix_docker_hostname": "phoenix.example.invalid",
    "phoenix_docker_web_port": 36006,
    "phoenix_docker_grpc_port": 34317,
    "phoenix_docker_metrics_port": 39090,
    "phoenix_docker_postgres_exporter_port": 39187,
    "phoenix_docker_postgres_password": "fixture-postgres",
    "phoenix_docker_admin_secret": "fixture-admin-token",
    "phoenix_docker_default_admin_initial_password": "fixture-admin-password",
    "phoenix_docker_secret": "a1" * 24,
}
ENV = jinja2.Environment(undefined=jinja2.StrictUndefined)
ENV.filters["bool"] = to_bool


def _services(**overrides):
    values = DEFAULTS | INPUTS | overrides
    for name in ("postgres_data_dir", "public_url", "csrf_trusted_origins", "sql_database_url", "oidc_enabled"):
        key = "phoenix_docker_" + name
        values[key] = ENV.from_string(values[key]).render(values)
    template = ENV.from_string((ROLE / "templates/docker-compose.yml.j2").read_text())
    return yaml.safe_load(template.render(values))["services"]


def test_both_clients_wait_for_a_query_on_the_application_database():
    services = _services(phoenix_docker_postgres_user="reader", phoenix_docker_postgres_db="traces")
    database = services["postgres"]
    assert database["environment"]["POSTGRES_USER"] == "reader"
    assert database["environment"]["POSTGRES_DB"] == "traces"
    assert database["volumes"] == ["/opt/phoenix/postgres:/var/lib/postgresql/data"]
    probe_type, command = database["healthcheck"]["test"]
    assert probe_type == "CMD-SHELL"
    assert "fixture-postgres" not in command
    args = shlex.split(command)
    assert args[:2] == ["PGPASSWORD=$${POSTGRES_PASSWORD}", "psql"]
    assert args[args.index("-d") + 1] == "$${POSTGRES_DB}"
    assert args[args.index("-U") + 1] == "$${POSTGRES_USER}"
    assert args[args.index("-h") + 1] == "127.0.0.1"
    assert args[args.index("-c") + 1] == "SELECT 1"
    for client in ("phoenix", "postgres-exporter"):
        assert services[client]["depends_on"]["postgres"]["condition"] == "service_healthy"
    exporter = services["postgres-exporter"]
    assert exporter["image"] == DEFAULTS["phoenix_docker_postgres_exporter_image"]
    assert exporter["command"] == ["--collector.long_running_transactions"]
    assert exporter["ports"] == ["39187:9187"]
    assert exporter["environment"] == {
        "DATA_SOURCE_USER": "reader", "DATA_SOURCE_PASS": "fixture-postgres",
        "DATA_SOURCE_URI": "postgres:5432/traces?sslmode=disable",
    }
    assert "healthcheck" not in exporter
    app = services["phoenix"]
    assert app["healthcheck"]["test"][:3] == ["CMD", "python", "-c"]
    assert app["ports"] == ["36006:6006", "34317:4317", "39090:9090"]
    assert app["environment"]["PHOENIX_SQL_DATABASE_URL"] == "postgresql://reader:fixture-postgres@postgres:5432/traces"
    assert app["environment"]["PHOENIX_DEFAULT_RETENTION_POLICY_DAYS"] == "0"


@pytest.mark.parametrize("secret", ["", "fixture-oidc"])
def test_local_auth_stays_enabled_and_oidc_needs_a_client_secret(secret):
    discovery = "https://login.example.invalid/.well-known/openid-configuration"
    app = _services(phoenix_docker_oidc_client_secret=secret, phoenix_docker_oidc_config_url=discovery,
                    phoenix_docker_oidc_idp="fixture")["phoenix"]["environment"]
    assert app["PHOENIX_ENABLE_AUTH"] == "true"
    assert app["PHOENIX_SECRET"] == INPUTS["phoenix_docker_secret"]
    assert app["PHOENIX_CSRF_TRUSTED_ORIGINS"] == "https://phoenix.example.invalid"
    if secret:
        assert app["PHOENIX_OAUTH2_FIXTURE_CLIENT_SECRET"] == secret
        assert app["PHOENIX_OAUTH2_FIXTURE_OIDC_CONFIG_URL"] == discovery
        assert app["PHOENIX_OAUTH2_FIXTURE_CLIENT_ID"] == "phoenix"
    else:
        assert not any(key.startswith("PHOENIX_OAUTH2_") for key in app)


def test_required_values_have_no_fallback_and_secrets_are_redacted():
    assert DEFAULTS.keys() <= OPTIONS.keys()
    assert {k for k, v in OPTIONS.items() if v.get("required")} == INPUTS.keys()
    assert not INPUTS.keys() & DEFAULTS.keys()
    assert all("default" not in OPTIONS[k] for k in INPUTS)
    for key, option in OPTIONS.items():
        if key.endswith(("_secret", "_password", "_database_url")):
            assert option["no_log"], key
    write = next(t for t in MAIN if "ansible.builtin.copy" in t)
    assert write["no_log"]
    copy = write["ansible.builtin.copy"]
    assert copy["owner"] == copy["group"] == "root"
    assert copy["mode"] == "0600" and copy["force"] is False


@pytest.mark.parametrize("case", ["match", "mismatch", "short", "no-digit", "no-lowercase", "incomplete-oidc"])
def test_credentials_are_validated_before_replacing_any_file(tmp_path, case):
    key = {"short": "short1", "no-digit": "a" * 48, "no-lowercase": "1" * 48}.get(
        case, INPUTS["phoenix_docker_secret"])
    stored = "b2" * 24 if case == "mismatch" else key
    path = tmp_path / ".phoenix_secret"
    path.write_text(stored)
    values = DEFAULTS | INPUTS | {
        "phoenix_docker_secret": key, "phoenix_docker_data_dir": str(tmp_path),
        "phoenix_docker_oidc_client_secret": "fixture-oidc" if case == "incomplete-oidc" else "",
    }
    before_dump = next(i for i, task in enumerate(MAIN) if task.get("ansible.builtin.import_tasks") == "predump.yml")
    checks = [task for task in MAIN[:before_dump] if "ansible.builtin.file" not in task]
    assert all(task["no_log"] for task in checks)
    play = tmp_path / "credentials.yml"
    play.write_text(yaml.safe_dump([{"hosts": "localhost", "gather_facts": False, "vars": values, "tasks": checks}]))
    result = subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-c", "local", str(play)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == (0 if case == "match" else 2), result.stdout
    assert path.read_text() == stored
    assert all(value not in result.stdout + result.stderr for value in (key, stored))


def test_restart_is_boolean_off_by_default_and_targets_only_phoenix():
    key = "phoenix_docker_restart"
    assert OPTIONS[key]["type"] == "bool"
    assert OPTIONS[key]["default"] is DEFAULTS[key] is False
    module = "community.docker.docker_compose_v2"
    restart = next(t for t in MAIN if t.get(module, {}).get("state") == "restarted")
    enabled = ENV.compile_expression(restart["when"])
    assert not enabled(DEFAULTS)
    assert enabled({key: True})
    assert restart[module]["services"] == ["phoenix"]
