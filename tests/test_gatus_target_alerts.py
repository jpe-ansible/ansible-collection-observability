"""An HTTP target's own alerts are added to the default alert; other targets keep the default only."""

import json
from pathlib import Path

import jinja2
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/status_stack"
LOOP = "{% for t in status_stack_monitor_targets.http %}"


def test_a_targets_own_alerts_follow_the_default_alert():
    template = (ROLE / "templates/gatus-config.yaml.j2").read_text(encoding="utf-8")
    loop = template[template.index(LOOP):].split("\n\n", 1)[0]
    env = jinja2.Environment(trim_blocks=True, undefined=jinja2.StrictUndefined)
    env.filters.update(combine=lambda a, b: {**a, **b}, to_json=json.dumps)
    target = {"fqdn": "guest.example.test", "path": "/", "group": "service", "expect_status": [200]}
    own = {"failure-threshold": 60, "provider-override": {"topic": "critical", "priority": 2}}
    plain, extra = yaml.safe_load(env.from_string(loop).render(
        status_stack_interval="60s",
        status_stack_monitor_targets={
            "http": [{**target, "name": "plain"}, {**target, "name": "extra", "alerts": [own]}],
        },
    ))
    assert plain["alerts"] == [{"type": "ntfy"}]
    assert extra["alerts"] == [{"type": "ntfy"}, {"type": "ntfy", **own}]
