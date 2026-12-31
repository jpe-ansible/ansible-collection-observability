"""Every alerting file of the pinned dashboards release is deployed or named here as left out."""

import io
import re
import tarfile
import urllib.request
from functools import cache
from pathlib import Path, PurePosixPath

import jinja2
import yaml

DEFAULTS = Path(__file__).resolve().parents[1] / "roles/grafana_stack/defaults/main/40-release.yml"
ALERTING = "provisioning/alerting/"
CONTACT_POINT = "critical-slack-contact-point.yml"
NOT_DEPLOYED = {
    "accelerator-ratio-drift.yml",
    "catalog-agent-runs.yml",
    "claude-cache-waste.yml",
    "hermes-agent-health.yml",
    # Its silent-exporter rule would page for a MacBook that is switched off.
    "host-pressure.yml",
    "splunk-filesystem.yml",
    "zfs-capacity.yml",
    "zfs-dataset-headroom.yml",
    "zfs-pool-capacity.yml",
    "zfs-replica-headroom.yml",
    # The role renders its own policies.
    "notification-policies.yml",
    # tasks/provisioning.yml adds the contact point to the list itself.
    "critical-slack-contact-point.yml",
}


@cache
def _release() -> tuple[frozenset[str], dict[str, str]]:
    """The alerting file names of the pinned release and their contents."""
    defaults = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8"))
    url = jinja2.Template(defaults["grafana_stack_dashboards_url"]).render(defaults)
    with urllib.request.urlopen(url, timeout=30) as response:
        archive = tarfile.open(fileobj=io.BytesIO(response.read()), mode="r:gz")
    names = {path.name for path in map(PurePosixPath, archive.getnames())
             if path.match(f"*/{ALERTING}*.yml") and len(path.parts) == 4}
    bodies = {
        member.name.split(ALERTING)[1]: archive.extractfile(member).read().decode("utf-8")
        for member in archive.getmembers()
        if member.isfile() and ALERTING in member.name
    }
    return frozenset(names), bodies


def test_every_release_alert_file_is_deployed_or_named_as_left_out():
    released, dummy_bodies = _release()
    defaults = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8"))
    deployed = set(defaults["grafana_stack_release_alert_rule_files"])
    assert released == deployed | NOT_DEPLOYED
    assert not deployed & NOT_DEPLOYED


def test_the_pinned_contact_point_opens_its_defines_the_way_grafana_reads_them():
    # Grafana 13 treats the template text as a group of defines only when it
    # matches `{{\s*define`; a `{{- define` opener makes provisioning fail
    # with invalidFormat and grafana then restarts on every start.
    dummy_released, bodies = _release()
    assert re.search(r"{{-\s*define", bodies[CONTACT_POINT]) is None
    assert re.search(r"{{\s*define", bodies[CONTACT_POINT])
