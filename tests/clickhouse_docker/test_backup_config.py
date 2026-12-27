"""Check ClickHouse access and durable-data configuration."""

import xml.etree.ElementTree as ET
from pathlib import Path

import jinja2
import yaml

from _otelcol import compose


ROLE = Path(__file__).resolve().parents[2] / "roles/clickhouse_docker"


def _defaults() -> dict:
    return yaml.safe_load((ROLE / "defaults/main/00-core.yml").read_text())


def _render(path: str, defaults: dict) -> ET.Element:
    text = jinja2.Template((ROLE / "templates" / path).read_text()).render(**defaults)
    return ET.fromstring(text)


def test_only_query_and_part_logs_expire_after_14_days_without_a_connection_cap():
    defaults = _defaults()
    root = _render("config.d/system-logs.xml.j2", defaults)
    assert root.find("max_connections") is None
    assert root.findtext("logger/level") == "information"
    assert {node.tag: node.findtext("ttl") for node in root.findall("*[ttl]")} == {
        name: "event_date + INTERVAL 14 DAY DELETE" for name in ("query_log", "part_log")
    }
    assert {node.tag for node in root.findall("*[@remove='1']")} == {
        "trace_log", "metric_log", "asynchronous_metric_log", "processors_profile_log",
        "text_log", "opentelemetry_span_log",
    }


def test_backups_are_restricted_to_the_owned_directory_on_the_data_mount():
    defaults = _defaults()
    directory = next(
        entry for entry in defaults["clickhouse_docker_directories"]
        if entry["path"] == "{{ clickhouse_docker_ch_backups_dir }}"
    )
    clickhouse = compose()["services"]["clickhouse"]

    assert defaults["clickhouse_docker_ch_backups_dir"] == "{{ clickhouse_docker_ch_data_dir }}/backups"
    assert defaults["clickhouse_docker_ch_data_dir"] == "{{ clickhouse_docker_data_dir }}/data"
    assert directory["owner"] == directory["group"] == "{{ clickhouse_docker_uid }}"
    assert directory["mode"] == "0750"
    assert "/opt/clickhouse/data:/var/lib/clickhouse" in clickhouse["volumes"]
    backup_config = _render("config.d/backups.xml.j2", defaults)
    assert backup_config.findtext("backups/allowed_path") == "/var/lib/clickhouse/backups/"


def test_default_user_is_removed_and_container_users_directory_stays_writable():
    defaults = _defaults()
    root = _render("users.d/default-disabled.xml.j2", defaults)
    clickhouse = compose()["services"]["clickhouse"]
    users_dir = next(
        entry for entry in defaults["clickhouse_docker_directories"]
        if entry["path"] == "{{ clickhouse_docker_users_d_dir }}"
    )

    assert root.find("users/default").attrib == {"remove": "1"}
    assert "/opt/clickhouse/users.d:/etc/clickhouse-server/users.d" in clickhouse["volumes"]
    assert users_dir["owner"] == users_dir["group"] == "{{ clickhouse_docker_uid }}"


def test_upgrade_archive_requires_free_space_and_finishes_before_the_first_hop():
    defaults = _defaults()
    assert defaults["clickhouse_docker_upgrade_path"][-1] == defaults["clickhouse_docker_version"] == "25.12"
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text())
    check = next(i for i, t in enumerate(tasks) if "clickhouse_docker_space" in str(t.get("ansible.builtin.assert")))
    archive = next(i for i, t in enumerate(tasks) if "community.general.archive" in t)
    upgrade = next(i for i, t in enumerate(tasks) if t.get("ansible.builtin.include_tasks") == "clickhouse_upgrade.yml")

    assert check < archive < upgrade
    assert tasks[archive]["community.general.archive"]["mode"] == "0600"
    assert tasks[archive]["when"] == "clickhouse_docker_pending_hops | length > 0"
    assert "clickhouse_docker_data_dir }}/clickhouse-preupgrade-" in tasks[archive]["community.general.archive"]["dest"]
