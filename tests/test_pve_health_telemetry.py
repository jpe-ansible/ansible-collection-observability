"""Run the rendered sampler against archive, pool and hardware fixtures."""

import os
import subprocess
from pathlib import Path

import jinja2
import pytest
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/pve_health_telemetry"
DEFAULTS = yaml.safe_load((ROLE / "defaults/main.yml").read_text(encoding="utf-8"))

MEMORY_FAULT = """Memory controller events summary:
\tFatal on DIMM Label(s): 'CPU_SrcID#0_MC#1_Chan#0_DIMM#0' location: 1:0:0:-1 errors: 34

No PCIe AER errors.

No ARM processor errors.

No Extlog errors.
"""

MCE_FAULT = """No Memory errors.

No PCIe AER errors.

No CXL AER uncorrectable errors.

No CXL AER correctable errors.

No Extlog errors.

MCE records summary:
\t3 Uncorrected, software containable error. errors
"""

PCIE_FAULT = """No Memory errors.

PCIe AER events summary:
\t5 Corrected errors: Receiver Error
\t1 Corrected errors: Receiver Error, Bad DLLP
\t1 Corrected errors: Replay Timer Timeout

No ARM processor errors.
"""

ALL_CLEAN = """No Memory errors.

No PCIe AER errors.

No ARM processor errors.

No CXL AER uncorrectable errors.

No CXL AER correctable errors.

No Extlog errors.

No Memory failure errors.
"""


def sample(tmp_path, archives=(), mapping=None, pools=(), summary="", blocked="", replication="exit 0"):
    for archive in archives:
        (tmp_path / f"vzdump-{archive}.zst").touch()
    identity = tmp_path / "guest-identity.map"
    if mapping is not None:
        identity.write_text("# fixture\n" + mapping, encoding="utf-8")

    templates = jinja2.Environment(loader=jinja2.FileSystemLoader(ROLE / "templates"), undefined=jinja2.StrictUndefined)
    templates.filters["bool"] = bool
    script = templates.get_template("pve_health.sh.j2").render({
        **DEFAULTS,
        "ansible_managed": "fixture",
        "pve_health_telemetry_dstate_settle_seconds": 0,
        "pve_health_telemetry_backup_dirs": [str(tmp_path)],
        "pve_health_telemetry_identity_map_path": str(identity),
        "pve_health_telemetry_expected_clocksource": "fixture",
    })
    commands = {
        "logger": 'shift 4\nprintf "%s\\n" "$*"',
        "ps": 'printf "%s\\n" "$BLOCKED"',
        "cat": "echo fixture",
        "sensors": "exit 0",
        "ipmitool": "exit 0",
        "pvesr": replication,
        "ras-mc-ctl": 'printf "%s\\n" "$SUMMARY"',
        "zpool": """case "$*" in
  'list -Hpo capacity') printf '%s\\n' "$POOLS" | awk '{print $2}' ;;
  'list -Hpo name,capacity') printf '%s\\n' "$POOLS" ;;
  *) exit 2 ;;
esac""",
    }
    for name, command in commands.items():
        stub = tmp_path / name
        stub.write_text("#!/bin/sh\n" + command + "\n", encoding="utf-8")
        stub.chmod(0o755)
    result = subprocess.run(
        ["bash"], input=script, text=True, capture_output=True, check=True,
        env={"PATH": f"{tmp_path}:{os.environ['PATH']}", "SUMMARY": summary, "POOLS": "\n".join(pools), "BLOCKED": blocked},
    )
    return dict(field.split("=", 1) for field in result.stdout.split())


@pytest.mark.parametrize(("archives", "mapping", "expected"), [
    (["qemu-4242-a", "lxc-4242-b"], "4242 lxc", {"backup_type_change": "1", "severity": "critical"}),
    (["lxc-4242-a"], "4242 qemu", {"backup_type_change": "0", "backup_identity_mismatch": "1", "severity": "warning"}),
    (["qemu-4242-a", "lxc-4242-b"], None, {"backup_identity_mismatch": "-1", "backup_type_change": "1", "severity": "critical"}),
    (["lxc-4243-a", "lxc-4243-b"], "4243 lxc", {
        "backup_type_change": "0", "backup_identity_mismatch": "0", "backup_archive_ids": "1",
        "severity": "info", "zpool_cap_max": "-1", "zpool_cap_pool": "unknown",
    }),
])
def test_backup_identity(tmp_path, archives, mapping, expected):
    assert expected.items() <= sample(tmp_path, archives, mapping).items()


@pytest.mark.parametrize(("replication", "failures"), [
    ("printf 'JobID State\\n1 OK\\n2 error\\n'", "1"), ("exit 0", "0"), ("exit 1", "-1"),
])
def test_replication_failures_need_a_readable_status(tmp_path, replication, failures):
    assert sample(tmp_path, replication=replication)["pvesr_fail"] == failures


def test_fullest_pool(tmp_path):
    fields = sample(tmp_path, pools=["first 42", "second 91", "third 76"])
    assert (fields["zpool_cap_max"], fields["zpool_cap_pool"]) == ("91", "second")


@pytest.mark.parametrize(("summary", "expected", "severity"), [
    (MEMORY_FAULT, (34, 0, 0), "warning"),
    (MCE_FAULT, (0, 3, 0), "warning"),
    (PCIE_FAULT, (0, 0, 7), "info"),
    (ALL_CLEAN, (0, 0, 0), "info"),
])
def test_hardware_totals_stay_within_their_sections(tmp_path, summary, expected, severity):
    fields = sample(tmp_path, summary=summary)
    assert tuple(int(fields[key]) for key in ("ras_mem_fatal", "ras_mce_uncorrected", "ras_pcie_corrected")) == expected
    assert fields["severity"] == severity


@pytest.mark.parametrize(("count", "severity"), [(1, "info"), (2, "critical")])
def test_only_persistent_non_display_non_trim_waits_reach_the_threshold(tmp_path, count, severity):
    blocked = ["10 D drm_wait", "11 D vdev_autotrim"] + [f"{pid} D io_schedule" for pid in range(count)]
    fields = sample(tmp_path, blocked="\n".join(blocked))
    assert (fields["dstate_persist"], fields["severity"]) == (str(count), severity)
