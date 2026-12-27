"""Check ClickHouse access and durable-data configuration."""

import xml.etree.ElementTree as ET
from pathlib import Path

import jinja2
import yaml


ROLE = Path(__file__).resolve().parents[2] / "roles/clickhouse_docker"


def _defaults() -> dict:
    return yaml.safe_load((ROLE / "defaults/main/00-core.yml").read_text())


def _render(path: str, defaults: dict) -> ET.Element:
    text = jinja2.Template((ROLE / "templates" / path).read_text()).render(**defaults)
    return ET.fromstring(text)


def test_clickhouse_limits_connections_and_expires_only_the_configured_system_logs():
    defaults = _defaults()
    root = _render("config.d/system-logs.xml.j2", defaults)

    assert root.findtext("max_connections") == "200"
    assert defaults["clickhouse_docker_max_connections"] == 200
    assert root.findtext("logger/level") == defaults["clickhouse_docker_log_level"]
    for table in defaults["clickhouse_docker_system_log_ttl_tables"]:
        assert root.findtext(f"{table}/ttl") == "event_date + INTERVAL 14 DAY DELETE"
    assert root.find("text_log").attrib == {"remove": "1"}


def test_backup_directory_is_on_the_data_mount_and_config_is_readonly():
    defaults = _defaults()
    directory = next(
        entry for entry in defaults["clickhouse_docker_directories"]
        if entry["path"] == "{{ clickhouse_docker_ch_backups_dir }}"
    )
    compose = (ROLE / "templates/docker-compose.yml.j2").read_text()

    assert defaults["clickhouse_docker_ch_backups_dir"].endswith("/backups")
    assert defaults["clickhouse_docker_ch_backups_dir"] == "{{ clickhouse_docker_ch_data_dir }}/backups"
    assert defaults["clickhouse_docker_ch_data_dir"] == "{{ clickhouse_docker_data_dir }}/data"
    assert directory["owner"] == directory["group"] == "{{ clickhouse_docker_uid }}"
    assert directory["mode"] == "0750"
    assert "{{ clickhouse_docker_ch_data_dir }}:/var/lib/clickhouse" in compose
    assert (
        "{{ clickhouse_docker_config_d_dir }}/backups.xml"
        ":/etc/clickhouse-server/config.d/backups.xml:ro"
    ) in compose


def test_default_user_is_removed_and_container_users_directory_stays_writable():
    defaults = _defaults()
    root = _render("users.d/default-disabled.xml.j2", defaults)
    compose = (ROLE / "templates/docker-compose.yml.j2").read_text()
    users_dir = next(
        entry for entry in defaults["clickhouse_docker_directories"]
        if entry["path"] == "{{ clickhouse_docker_users_d_dir }}"
    )

    assert root.find("users/default").attrib == {"remove": "1"}
    assert "{{ clickhouse_docker_users_d_dir }}:/etc/clickhouse-server/users.d" in compose
    assert users_dir["owner"] == users_dir["group"] == "{{ clickhouse_docker_uid }}"


def test_upgrade_archive_requires_free_space_and_finishes_before_the_first_hop():
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text())
    names = [task.get("name") for task in tasks]
    check = names.index("Require room for the pre-upgrade archive before touching the data")
    archive = names.index("Archive the stopped ClickHouse data directory")
    upgrade = names.index("Upgrade ClickHouse one release line at a time")

    assert check < archive < upgrade
    assert tasks[archive]["when"] == "clickhouse_docker_pending_hops | length > 0"
    assert "clickhouse_docker_data_dir }}/clickhouse-preupgrade-" in tasks[archive]["community.general.archive"]["dest"]
