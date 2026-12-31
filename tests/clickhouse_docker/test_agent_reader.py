"""The read-only ClickHouse user for agent sessions."""

import jinja2
import yaml

from _wall_sql import ROLE, _defaults

PASSWORD = "clickhouse_docker_agent_reader_password"
CIDR = "clickhouse_docker_agent_reader_cidr"


def _provision() -> dict:
    tasks = yaml.safe_load((ROLE / "tasks/wall_feed.yml").read_text(encoding="utf-8"))
    return next(task for task in tasks if task["name"] == "Provision the agent read-only ClickHouse user")


def test_agent_reader_is_readonly_and_limited_to_the_llm_database():
    task = _provision()
    sql = jinja2.Template(task["ansible.builtin.command"]["stdin"]).render(
        _defaults() | {CIDR: "192.0.2.0/24"}
    )
    sql = " ".join(sql.split())

    assert sql.count("HOST IP '192.0.2.0/24'") == 2
    assert "SETTINGS readonly = 1, max_result_rows = 5000, max_execution_time = 5, max_memory_usage = 268435456;" in sql
    assert sql.count("GRANT ") == 1
    assert "GRANT SELECT ON llm.* TO agent_reader WITH REPLACE OPTION;" in sql
    assert task["no_log"] is True


def test_agent_reader_needs_a_password_and_a_subnet():
    created = jinja2.Environment().compile_expression(" and ".join(f"({rule})" for rule in _provision()["when"]))

    assert _defaults()[PASSWORD] == _defaults()[CIDR] == ""
    assert not created(**{PASSWORD: "", CIDR: "192.0.2.0/24"})
    assert not created(**{PASSWORD: "provided", CIDR: ""})
    assert created(**{PASSWORD: "provided", CIDR: "192.0.2.0/24"})
