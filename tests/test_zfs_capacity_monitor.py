"""Exercise capacity and replication telemetry without a pool or network."""

import os
import subprocess
from pathlib import Path

from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar, trust_as_template
import pytest
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/proxmox_monitoring"
DEFAULTS = yaml.safe_load((ROLE / "defaults/main.yml").read_text(encoding="utf-8"))
URL = "https://example.invalid/capacity"


def run_fixture(tmp_path, template, commands):
    source = (ROLE / f"templates/{template}.sh.j2").read_text(encoding="utf-8")
    variables = {**DEFAULTS, "proxmox_monitoring_zfs_capacity_deadman_url": URL}
    script = Templar(loader=DataLoader(), variables=variables).template(trust_as_template(source))
    if template == "zfs-capacity-monitor":
        state = 'STATE_DIR="/var/lib/zfs-capacity-monitor"'
        assert state in script
        script = script.replace(state, f'STATE_DIR="{tmp_path}"')
    for name, body in {**commands, "hostname": "echo fixture"}.items():
        path = tmp_path / name
        path.write_text("#!/usr/bin/env bash\n" + body + "\n", encoding="utf-8")
        path.chmod(0o700)
    return subprocess.run(
        ["bash"], input=script, text=True, capture_output=True, timeout=30, check=False,
        env={"PATH": f"{tmp_path}:{os.environ['PATH']}"},
    )


def monitor(tmp_path, capacity, delivery=0, zpool="", zfs=""):
    result = run_fixture(tmp_path, "zfs-capacity-monitor", {
        "zpool": zpool or f"printf 'tank\\t{capacity}%%\\n'",
        "zfs": zfs or "exit 0",
        "curl": f'echo "${{@: -1}}"\nexit {delivery}',
    })
    calls = result.stdout.splitlines()
    assert all(call.endswith("?create=1") for call in calls)
    return result, [call.removesuffix("?create=1") for call in calls]


def test_dropped_notification_retries_then_suppresses_repeats(tmp_path):
    state = tmp_path / "pool_tank.band"
    failed, calls = monitor(tmp_path, 90, delivery=7)
    assert failed.returncode == 0 and "not recorded" in failed.stderr
    assert calls == [URL + "/fail"]
    assert not state.exists()
    retried, calls = monitor(tmp_path, 90)
    assert retried.returncode == 0 and calls == [URL + "/fail"]
    assert state.read_text(encoding="utf-8").strip() == "90"
    assert monitor(tmp_path, 90)[1] == []


@pytest.mark.parametrize("crossings", [
    [(94, 94, True), (93, 94, False), (92, 90, True), (93, 90, False), (94, 94, True)],
    [(50, 50, True), (49, 50, False), (48, 0, True)],
])
def test_recovery_requires_two_points_of_clearance(tmp_path, crossings):
    for percent, band, sent in crossings:
        result, calls = monitor(tmp_path, percent)
        assert result.returncode == 0
        assert bool(calls) == sent
        assert (tmp_path / "pool_tank.band").read_text(encoding="utf-8").strip() == str(band)


def test_breach_and_recovery_use_distinct_endpoints(tmp_path):
    assert monitor(tmp_path, 94)[1] == [URL + "/fail"]
    assert (tmp_path / "pool_tank.band").read_text(encoding="utf-8").strip() == "94"
    assert monitor(tmp_path, 10)[1] == [URL, URL]
    assert (tmp_path / "pool_tank.band").read_text(encoding="utf-8").strip() == "0"


def test_clean_pass_sends_heartbeat_without_prior_state(tmp_path):
    assert monitor(tmp_path, 10)[1] == [URL]


@pytest.mark.parametrize("sensor", ["zpool", "zfs"])
def test_unreadable_sensor_trips_deadman_and_fails(tmp_path, sensor):
    result, calls = monitor(tmp_path, 10, **{sensor: "exit 1"})
    assert result.returncode != 0 and f"{sensor} list" in result.stderr
    assert calls == [URL + "/fail"]


def test_warnings_are_diagnostic_only(tmp_path):
    result, calls = monitor(tmp_path, 10, zpool="echo pool-warning >&2; printf 'tank\\t10%%\\n'", zfs="echo dataset-warning >&2")
    assert result.returncode == 0 and calls == [URL]
    assert result.stderr.splitlines() == ["pool-warning", "dataset-warning"]


@pytest.mark.parametrize("used,band", [(84, None), (85, 85), (90, 90), (95, 95)])
def test_dataset_bands_ignore_filesystems_without_quota(tmp_path, used, band):
    result, calls = monitor(tmp_path, 10, zfs=f"printf 'tank/free\\t99\\t0\\ntank/data\\t{used}\\t100\\n'")
    assert result.returncode == 0
    assert not (tmp_path / "dataset_tank_free.band").exists()
    assert calls == [URL + "/fail" if band else URL]
    if band:
        assert (tmp_path / "dataset_tank_data.band").read_text(encoding="utf-8").strip() == str(band)


@pytest.mark.parametrize("response,field", [
    ("exit 1", 'error="pvesr status failed"'),
    ("echo header", "job_count=0"),
    ("echo header; echo '1 Yes replica - - 0 3 pending'", "last_sync_epoch=-1 age_seconds=-1"),
])
def test_replication_distinguishes_failure_absence_and_never_synced(tmp_path, response, field):
    result = run_fixture(tmp_path, "pvesr-status-telemetry", {"pvesr": response, "logger": 'echo "$*"'})
    assert result.returncode == 0
    assert field in result.stdout
