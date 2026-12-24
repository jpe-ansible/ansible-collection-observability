"""Quiet hours mute only the alerts they name; without them the policy tree has no mute."""

import json
from pathlib import Path

import jinja2
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/grafana_stack"
QUIET = {
    "name": "nightly-sleep",
    "matchers": [["alertname", "=", "Example"], ["line", "=", "B"]],
    "time_intervals": [
        {"times": [{"start_time": "21:00", "end_time": "24:00"}], "location": "America/New_York"},
    ],
}


def _render(**values):
    defaults = yaml.safe_load((ROLE / "defaults/main/00-core.yml").read_text(encoding="utf-8"))
    env = jinja2.Environment(trim_blocks=True, undefined=jinja2.StrictUndefined)
    env.filters["to_json"] = json.dumps
    template = (ROLE / "templates/alerting/notification-policies.yml.j2").read_text(encoding="utf-8")
    return yaml.safe_load(env.from_string(template).render({**defaults, **values}))


def test_no_quiet_hours_is_the_default():
    document = _render()
    assert "muteTimes" not in document
    assert "mute_time_intervals" not in json.dumps(document)


def test_quiet_hours_mute_only_the_alerts_they_name():
    document = _render(grafana_stack_alert_quiet_hours=[QUIET])
    (policy,) = document["policies"]
    critical = policy["routes"][-1]
    assert critical["object_matchers"] == [["severity", "=", "critical"]]
    assert "mute_time_intervals" not in critical
    assert critical["routes"] == [
        {"object_matchers": QUIET["matchers"], "mute_time_intervals": ["nightly-sleep"]}
    ]
    assert document["muteTimes"] == [
        {"orgId": 1, "name": "nightly-sleep", "time_intervals": QUIET["time_intervals"]}
    ]
