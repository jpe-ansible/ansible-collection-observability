"""Grafana alerts: one notification becomes one readable ntfy hub message."""

import subprocess
import tempfile
from pathlib import Path

import jinja2
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "roles/cribl_stream/templates/pipelines/grafana_alerts_ntfy/conf.yml.j2"
CASES = ROOT / "tests/grafana_alert_message_cases.js"


def _bool(value):
    """The `bool` filter of Ansible: a real boolean or one of its true words."""
    return value is True or str(value).lower() in ("yes", "on", "1", "true")


def _render(cutover_verified):
    env = jinja2.Environment(trim_blocks=True, undefined=jinja2.StrictUndefined)
    env.filters["bool"] = _bool
    text = TEMPLATE.read_text(encoding="utf-8")
    return yaml.safe_load(env.from_string(text).render(
        cribl_stream_alerts_splunk_search_url="https://logs.example.test/search",
        cribl_stream_grafana_ntfy_cutover_verified=cutover_verified,
    ))["functions"]


@pytest.mark.parametrize("cutover_verified", [False, True])
def test_one_readable_message_per_notification(cutover_verified):
    functions = _render(cutover_verified)
    # One message per notification needs one formatter and no unroll step after it.
    assert [function["id"] for function in functions] == ["code", "drop", "code"]
    with tempfile.TemporaryDirectory() as folder:
        formatter = Path(folder) / "formatter.js"
        formatter.write_text(functions[2]["conf"]["code"], encoding="utf-8")
        # node is a requirement here as it is for the other pipeline tests, so a missing node fails.
        done = subprocess.run(
            ["node", str(CASES), str(formatter)], capture_output=True, text=True, check=False,
        )
    assert done.returncode == 0, done.stderr
    assert "all cases pass" in done.stdout
