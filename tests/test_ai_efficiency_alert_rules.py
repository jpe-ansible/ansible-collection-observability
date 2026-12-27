"""The AI efficiency rules render, are deployed, and read batched series only through a range."""

from pathlib import Path

import jinja2
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/grafana_stack"


def test_every_rule_renders_with_a_limit_and_a_range_query():
    template = (ROLE / "templates/alerting/rules-ai-efficiency.yml.j2").read_text(encoding="utf-8")
    group = yaml.safe_load(jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(template).render(
        grafana_stack_alert_folder="Alerting"))["groups"][0]
    assert len({rule["uid"] for rule in group["rules"]}) == len(group["rules"]) == 11
    for rule in group["rules"]:
        query, threshold = rule["data"]
        assert query["model"]["expr"].count("[") >= 1 and "$" not in query["model"]["expr"]
        assert threshold["model"]["conditions"][0]["evaluator"]["params"][0] > 0
        summary = rule["annotations"]["summary"]
        helper = "humanizeTimestamp" if rule["uid"] == "codex-limit-reset" else "humanize"
        assert "{{ " + helper + " $values.A.Value }}" in summary
    assert "    - rules-ai-efficiency\n" in (ROLE / "tasks/provisioning.yml").read_text(encoding="utf-8")


def test_codex_reset_alert_keeps_sparse_jumps_and_shows_the_next_reset():
    template = (ROLE / "templates/alerting/rules-ai-efficiency.yml.j2").read_text(encoding="utf-8")
    group = yaml.safe_load(jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(template).render(
        grafana_stack_alert_folder="Alerting"))["groups"][0]
    (rule,) = [rule for rule in group["rules"] if rule["uid"] == "codex-limit-reset"]
    query, threshold = rule["data"]
    expression = " ".join(query["model"]["expr"].split())

    assert query["datasourceUid"] == "victoriametrics"
    assert 'agent_quota_reset_timestamp_seconds{executor="codex",window="primary"}[8d]' in expression
    assert '[8d] offset 5m' in expression and '[1h:1m]' in expression and '> 3600' in expression
    assert threshold["model"]["conditions"][0]["evaluator"] == {"type": "gt", "params": [1]}
    assert rule["labels"] == {"severity": "warning", "repeat": "5d"}
    assert rule["annotations"]["summary"] == (
        "Codex limit was reset; its next reset is {{ humanizeTimestamp $values.A.Value }}.")
