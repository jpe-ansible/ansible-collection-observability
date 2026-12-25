"""Every alerting file of the pinned dashboards release is deployed or named here as left out."""

import io
import tarfile
import urllib.request
from pathlib import Path, PurePosixPath

import jinja2
import yaml

DEFAULTS = Path(__file__).resolve().parents[1] / "roles/grafana_stack/defaults/main/40-release.yml"
NOT_DEPLOYED = {
    "accelerator-ratio-drift.yml",
    "catalog-agent-runs.yml",
    "claude-cache-write-share.yml",
    "hermes-agent-health.yml",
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


def test_every_release_alert_file_is_deployed_or_named_as_left_out():
    defaults = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8"))
    url = jinja2.Template(defaults["grafana_stack_dashboards_url"]).render(defaults)
    with urllib.request.urlopen(url, timeout=30) as response:
        archive = tarfile.open(fileobj=io.BytesIO(response.read()))
    released = {path.name for path in map(PurePosixPath, archive.getnames())
                if path.match("*/provisioning/alerting/*.yml") and len(path.parts) == 4}
    deployed = set(defaults["grafana_stack_release_alert_rule_files"])
    assert released == deployed | NOT_DEPLOYED
    assert not deployed & NOT_DEPLOYED
