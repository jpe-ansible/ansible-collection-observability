"""The container detection runs in check mode: a skipped command reports rc 0, which reads as a container."""

import pytest
import yaml
from health_probes_check_mode_support import role_file


@pytest.mark.parametrize("role", ["node_exporter", "unpoller"])
def test_the_container_detection_runs_in_check_mode(role):
    tasks = yaml.safe_load(role_file(f"roles/{role}/tasks/main.yml").read_text(encoding="utf-8"))
    (detection,) = [task for task in tasks if task.get("register") == f"_{role}_virt_container"]
    assert detection["check_mode"] is False
