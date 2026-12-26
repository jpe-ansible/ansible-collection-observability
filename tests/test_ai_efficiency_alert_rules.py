"""The AI efficiency rules render, are deployed, and read batched series only through a range."""

from pathlib import Path

import jinja2
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/grafana_stack"


def test_every_rule_renders_with_a_limit_and_a_range_query():
    template = (ROLE / "templates/alerting/rules-ai-efficiency.yml.j2").read_text(encoding="utf-8")
    group = yaml.safe_load(jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(template).render(
        grafana_stack_alert_folder="Alerting"))["groups"][0]
    assert len({rule["uid"] for rule in group["rules"]}) == len(group["rules"]) == 10
    for rule in group["rules"]:
        query, threshold = rule["data"]
        assert query["model"]["expr"].count("[") >= 1 and "$" not in query["model"]["expr"]
        assert threshold["model"]["conditions"][0]["evaluator"]["params"][0] > 0
        assert "{{ humanize $values.A.Value }}" in rule["annotations"]["summary"]
    assert "    - rules-ai-efficiency\n" in (ROLE / "tasks/provisioning.yml").read_text(encoding="utf-8")
