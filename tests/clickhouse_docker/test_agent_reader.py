"""The read-only ClickHouse user for agent sessions."""

import jinja2
import yaml

from _wall_sql import ROLE, _defaults

PASSWORD = "clickhouse_docker_agent_reader_password"


def _provision() -> dict:
    tasks = yaml.safe_load((ROLE / "tasks/wall_feed.yml").read_text(encoding="utf-8"))
    return next(task for task in tasks if task["name"] == "Provision the agent read-only ClickHouse user")


def test_agent_reader_is_readonly_and_limited_to_the_llm_database():
    task = _provision()
    sql = jinja2.Template(task["ansible.builtin.command"]["cmd"]).render(_defaults())
    sql = " ".join(sql.split())

    assert "SETTINGS readonly = 1, max_result_rows = 5000, max_execution_time = 5, max_memory_usage = 268435456;" in sql
    assert sql.count("GRANT ") == 1
    assert "GRANT SELECT ON llm.* TO agent_reader WITH REPLACE OPTION;" in sql
    assert task["no_log"] is True


def test_agent_reader_needs_a_password():
    created = jinja2.Environment().compile_expression(_provision()["when"])

    assert _defaults()[PASSWORD] == ""
    assert not created(**{PASSWORD: ""})
    assert created(**{PASSWORD: "provided"})
