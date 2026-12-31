"""The distribution's exporter never starts beside the role's own."""

from pathlib import Path

import yaml


TASKS = Path(__file__).resolve().parents[1] / "roles/node_exporter/tasks/packaged_collectors.yml"


def test_the_packaged_exporter_is_masked_before_the_package_is_installed():
    tasks = yaml.safe_load(TASKS.read_text(encoding="utf-8"))
    mask = next(i for i, task in enumerate(tasks) if task.get("ansible.builtin.file", {}).get("src") == "/dev/null")
    install = next(i for i, task in enumerate(tasks) if "ansible.builtin.apt" in task)
    assert tasks[mask]["ansible.builtin.file"]["dest"] == "/etc/systemd/system/prometheus-node-exporter.service"
    assert mask < install
