"""The GitHub Actions alert rules read metrics that the collector sends as gauges, one sample per job."""

from pathlib import Path

import jinja2
import yaml

TEMPLATE = Path(__file__).resolve().parents[1] / "roles/grafana_stack/templates/alerting/rules-github-actions.yml.j2"


def test_the_rules_read_the_job_metric_and_reach_the_right_channel():
    groups = yaml.safe_load(jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(
        TEMPLATE.read_text(encoding="utf-8")).render(
        grafana_stack_alert_folder="Alerting",
        grafana_stack_alert_eval_interval="1m",
        grafana_stack_github_actions_open_pr_count_threshold=40,
    ))["groups"]
    rules = {rule["uid"]: rule for group in groups for rule in group["rules"]}
    for uid, metric in {
        "github-actions-pr-failure-ratio": "github_actions_job_duration_seconds",
        "github-actions-scheduled-ci-failure": "github_actions_(job|run)_duration_seconds",
    }.items():
        expression = rules[uid]["data"][0]["model"]["expr"]
        assert "count_over_time" in expression
        assert metric in expression
    # Each run counts once, however often a sample of it arrives.
    assert rules["github-actions-pr-failure-ratio"]["data"][0]["model"]["expr"].count("by (org, repo, run_id)") == 3
    assert {uid for uid, rule in rules.items() if rule["labels"].get("ntfy") == "true"} == {
        "github-actions-pr-failure-ratio", "github-actions-open-pr-count-high"}
    assert {uid: rule["labels"]["severity"] for uid, rule in rules.items()} == {
        "github-actions-queue-p95": "info",
        "github-actions-pr-failure-ratio": "alert",
        "github-actions-stalled-pr": "info",
        "github-actions-open-pr-count-high": "info",
        "github-actions-scheduled-ci-failure": "info",
    }
    assert {rule["data"][0]["datasourceUid"] for rule in rules.values()} == {"victoriametrics"}
