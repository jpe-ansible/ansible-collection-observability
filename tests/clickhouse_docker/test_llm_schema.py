"""Check the downstream table schema and user access boundary."""

import re
from pathlib import Path

import jinja2
import yaml


ROLE = Path(__file__).resolve().parents[2] / "roles/clickhouse_docker"
EXPECTED_TABLES = [
    "claude",
    "codex",
    "opencode",
    "zcode",
    "gemini",
    "antigravity",
    "local_light",
    "local_cpu_9b",
    "local_gpu",
    "local_large",
    "local_vllm",
]
EXPECTED_COLUMNS = [
    "event_time DateTime64(3)",
    "ingest_time DateTime64(3) DEFAULT now64(3)",
    "ingest LowCardinality(String) DEFAULT 'live'",
    "session_id String",
    "message_id String",
    "role LowCardinality(String)",
    "model String",
    "repo String",
    "cwd String",
    "tool_name LowCardinality(String)",
    "content String CODEC(ZSTD(3))",
    "raw String CODEC(ZSTD(3))",
    "host String",
]


def _defaults() -> dict:
    return yaml.safe_load((ROLE / "defaults/main/00-core.yml").read_text())


def _schema() -> list[str]:
    defaults = _defaults()
    sql = jinja2.Template((ROLE / "templates/llm_schema.sql.j2").read_text()).render(
        clickhouse_docker_llm_database=defaults["clickhouse_docker_llm_database"],
        clickhouse_docker_llm_tables=defaults["clickhouse_docker_llm_tables"],
    )
    return [statement.strip() for statement in sql.split(";") if statement.strip()]


def test_tables_share_the_downstream_schema_and_preserve_revisions_without_ttl():
    defaults = _defaults()
    tables = defaults["clickhouse_docker_llm_tables"]
    statements = _schema()
    rendered_tables = [statement for statement in statements if statement.startswith("CREATE TABLE")]

    assert tables == EXPECTED_TABLES
    assert statements[0] == "CREATE DATABASE IF NOT EXISTS llm"
    assert len(rendered_tables) == len(tables)
    for name, statement in zip(tables, rendered_tables):
        assert statement.startswith(f"CREATE TABLE IF NOT EXISTS llm.{name}\n")
        body = statement[statement.index("(\n") + 2 : statement.index("\n)\n")]
        assert [line.strip().rstrip(",") for line in body.splitlines()] == EXPECTED_COLUMNS
        assert "ENGINE = ReplacingMergeTree(ingest_time)" in statement
        assert "PARTITION BY toYYYYMM(event_time)" in statement
        assert "ORDER BY (session_id, event_time, message_id)" in statement
        assert not re.search(r"\bTTL\b", statement)


def test_ingest_user_is_insert_only_and_reader_credentials_are_required_inputs():
    defaults = _defaults()
    options = yaml.safe_load((ROLE / "meta/argument_specs.yml").read_text())[
        "argument_specs"
    ]["main"]["options"]
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text())
    assert defaults["clickhouse_docker_database"] == "default"
    grants = []
    for task in tasks:
        command = task.get("ansible.builtin.command", {})
        cmd = command.get("stdin", command.get("cmd", ""))
        if "GRANT " in cmd:
            assert task["no_log"] is True
            sql = jinja2.Template(cmd).render(defaults, item={"key": "reader"}, clickhouse_docker_database="app")
            grants.extend(re.findall(r"GRANT ([^;]+);", sql))
    assert grants == ["SELECT ON app.* TO reader", "SELECT ON llm.* TO reader", "INSERT ON llm.* TO cribl"]

    for name in (
        "clickhouse_docker_app_password",
        "clickhouse_docker_cribl_password",
        "clickhouse_docker_grafana_password",
        "clickhouse_docker_hyperdx_password",
        "clickhouse_docker_splunk_password",
    ):
        assert options[name]["required"] is True
        assert "default" not in options[name] and name not in defaults
        assert options[name]["no_log"] is True
