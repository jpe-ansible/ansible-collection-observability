"""The container detection runs in check mode: a skipped command reports rc 0, which reads as a container."""

import pytest
import yaml
from health_probes_check_mode_support import role_file


@pytest.mark.parametrize("role", ["node_exporter", "unpoller"])
def test_the_container_detection_runs_in_check_mode(role):
    tasks = yaml.safe_load(role_file(f"roles/{role}/tasks/main.yml").read_text(encoding="utf-8"))
    (detection,) = [task for task in tasks if task.get("register") == f"_{role}_virt_container"]
    assert detection["check_mode"] is False


def test_clickhouse_upgrade_detection_reads_stopped_containers_in_check_mode():
    for path in (
        "roles/clickhouse_docker/tasks/main.yml",
        "roles/langfuse_docker/tasks/upgrade.yml",
    ):
        tasks = yaml.safe_load(role_file(path).read_text(encoding="utf-8"))
        detection = next(task for task in tasks if task.get("name") == "Read the running ClickHouse image tag")

        assert "ps -a -q" in detection["ansible.builtin.shell"]["cmd"]
        assert detection["check_mode"] is False
