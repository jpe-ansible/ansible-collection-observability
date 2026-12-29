"""Files that carry a credential are readable by their owner only."""

from pathlib import Path

import pytest
import yaml

ROLES = Path(__file__).resolve().parents[1] / "roles"


@pytest.mark.parametrize(
    "task_file,source",
    [
        ("cribl_stream/tasks/main.yml", "inputs.yml.j2"),
        ("grafana_stack/tasks/deploy.yml", "docker-compose.yml.j2"),
    ],
)
def test_credential_files_are_owner_only(task_file, source):
    templates = [
        task["ansible.builtin.template"]
        for task in yaml.safe_load((ROLES / task_file).read_text(encoding="utf-8"))
        if "ansible.builtin.template" in task
    ]
    assert [item["mode"] for item in templates if item["src"] == source] == ["0600"]
