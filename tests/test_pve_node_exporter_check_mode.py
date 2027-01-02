"""Check-mode contract for the pve_node_exporter role."""

import pytest
import yaml
from health_probes_check_mode_support import role_file


@pytest.mark.parametrize(
    ("tasks_file", "exporter"),
    [("main", "node_exporter"), ("zfs_exporter", "zfs_exporter")],
)
def test_steps_that_read_a_previewed_download_are_skipped(tasks_file, exporter):
    path = role_file(f"roles/pve_node_exporter/tasks/{tasks_file}.yml")
    tasks = {
        task["name"]: task for task in yaml.safe_load(path.read_text(encoding="utf-8"))
    }

    download = tasks[f"Download the pinned {exporter} release tarball"].get("register")
    assert download
    gate = f"not (ansible_check_mode and {download} is changed)"
    assert tasks[f"Unpack the {exporter} release"].get("when") == gate
    assert tasks[f"Install the {exporter} binary"].get("when") == gate
