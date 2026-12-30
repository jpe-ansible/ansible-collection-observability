"""The AI efficiency rules render, are deployed, and read batched series only through a range."""

from pathlib import Path

import jinja2
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/grafana_stack"


def test_every_rule_renders_with_a_limit_and_a_range_query():
    template = (ROLE / "templates/alerting/rules-ai-efficiency.yml.j2").read_text(encoding="utf-8")
    group = yaml.safe_load(jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(template).render(
        grafana_stack_alert_folder="Alerting", grafana_stack_ai_account_names={}))["groups"][0]
    assert len({rule["uid"] for rule in group["rules"]}) == len(group["rules"]) == 13
    for rule in group["rules"]:
        query, threshold = rule["data"]
        assert query["model"]["expr"].count("[") >= 1 and "$" not in query["model"]["expr"]
        assert threshold["model"]["conditions"][0]["evaluator"]["params"][0] > 0
        summary = rule["annotations"]["summary"]
        helper = "humanizeTimestamp" if rule["uid"] == "codex-limit-reset" else "humanize"
        assert "{{ " + helper + " $values.A.Value }}" in summary
    assert "    - rules-ai-efficiency\n" in (ROLE / "tasks/provisioning.yml").read_text(encoding="utf-8")
    holds = {rule["uid"]: rule["for"] for rule in group["rules"]}
    assert holds["codex-limit-reset"] == holds["agent-week-reset"] == "0m"
    assert {uid for uid, hold in holds.items() if hold == "12h"} == {
        "agent-launch-success-low", "agent-lane-failing",
    }
    assert all(hold == "30m" for uid, hold in holds.items() if uid not in {
        "codex-limit-reset", "agent-week-reset", "agent-launch-success-low", "agent-lane-failing",
    })


def test_codex_reset_alert_keeps_sparse_jumps_and_shows_the_next_reset():
    template = (ROLE / "templates/alerting/rules-ai-efficiency.yml.j2").read_text(encoding="utf-8")
    group = yaml.safe_load(jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(template).render(
        grafana_stack_alert_folder="Alerting", grafana_stack_ai_account_names={}))["groups"][0]
    (rule,) = [rule for rule in group["rules"] if rule["uid"] == "codex-limit-reset"]
    query, threshold = rule["data"]
    expression = " ".join(query["model"]["expr"].split())

    assert query["datasourceUid"] == "victoriametrics"
    assert 'agent_quota_reset_timestamp_seconds{executor="codex",window="primary"}[8d]' in expression
    assert '[8d] offset 5m' in expression and '[1h:1m]' in expression and '> 3600' in expression
    assert threshold["model"]["conditions"][0]["evaluator"] == {"type": "gt", "params": [1]}
    assert rule["labels"] == {"severity": "info", "repeat": "5d"}
    assert rule["annotations"]["summary"] == (
        "Codex limit was reset; its next reset is {{ humanizeTimestamp $values.A.Value }}.")


def test_agent_week_reset_counts_only_a_fall_to_nearly_zero():
    template = (ROLE / "templates/alerting/rules-ai-efficiency.yml.j2").read_text(encoding="utf-8")
    group = yaml.safe_load(jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(template).render(
        grafana_stack_alert_folder="Alerting", grafana_stack_ai_account_names={}))["groups"][0]
    (rule,) = [rule for rule in group["rules"] if rule["uid"] == "agent-week-reset"]
    series = 'last_over_time(agent_quota_used_percent{window=~".*weekly|seven_day"}'

    assert " ".join(rule["data"][0]["model"]["expr"].split()) == (
        f"max by (executor, window, user_account_uuid) ({series}[2d] offset 1h) > {series}[1h]) + 5 and {series}[1h]) < 10)")


def test_usage_alerts_name_the_account():
    template = (ROLE / "templates/alerting/rules-ai-efficiency.yml.j2").read_text(encoding="utf-8")
    group = yaml.safe_load(jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(template).render(
        grafana_stack_alert_folder="Alerting", grafana_stack_ai_account_names={"id-a": "first"}))["groups"][0]
    (rule,) = [rule for rule in group["rules"] if rule["uid"] == "agent-quota-high"]
    assert rule["annotations"]["summary"].startswith(
        '{{ $labels.executor }}{{ if eq $labels.user_account_uuid "id-a" }} (first){{ end }} has used ')
