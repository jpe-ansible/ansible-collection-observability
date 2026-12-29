"""Grafana alerts and critical Nautobot drift use the notification hub."""

import json
import re
import subprocess
from pathlib import Path

import jinja2
import pytest
import yaml

ROLES = Path(__file__).resolve().parents[1] / "roles"
CRIBL = ROLES / "cribl_stream"
PIPELINES = sorted((CRIBL / "templates/pipelines").glob("*/conf.yml.j2"))
DEFAULTS = yaml.safe_load((CRIBL / "defaults/main/00-install.yml").read_text(encoding="utf-8"))
RUN = """const [body, event] = JSON.parse(require('fs').readFileSync(0));
console.log(JSON.stringify(new Function(...Object.keys(event), body)(...Object.values(event))));"""


def _node(body, **event):
    done = subprocess.run(["node", "-e", RUN], input=json.dumps([body, event]), capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def _yaml(text, **values):
    env = jinja2.Environment(trim_blocks=True, undefined=jinja2.StrictUndefined)
    env.filters.update(bool=lambda value: value is True, to_json=json.dumps)
    return yaml.safe_load(env.from_string(text).render(values))


def _functions():
    text = (CRIBL / "templates/pipelines/grafana_alerts_ntfy/conf.yml.j2").read_text(encoding="utf-8")
    return _yaml(text, cribl_stream_alerts_splunk_search_url="https://logs.example.test/search")["functions"]


def _outputs():
    text = (CRIBL / "templates/outputs.yml.j2").read_text(encoding="utf-8")
    start = text.index("{% if cribl_stream_alerts_ntfy_url")
    end = text.index("{% endif %}", start) + len("{% endif %}")
    return _yaml(
        text[start:end],
        cribl_stream_alerts_ntfy_url="https://ntfy.example.test",
        cribl_stream_alerts_ntfy_publish_url="https://ntfy.example.test/",
    )


def _grafana(*severities, status="firing", **more):
    alerts = []
    for severity in severities:
        labels = {"alertname": "Alert", **more}
        if severity is not None:
            labels["severity"] = severity
        alerts.append({"status": status, "labels": labels})
    return json.dumps({"status": status, "alerts": alerts})


def _run_pipeline(sourcetype, raw):
    event = {"sourcetype": sourcetype, "_raw": raw}
    for function in _functions():
        if "filter" in function and not _node(f"return Boolean({function['filter']});", **event):
            continue
        if function["id"] == "drop":
            return None
        event = _node(function["conf"]["code"] + "\nreturn __e;", __e=event, **event)
    return event


@pytest.mark.parametrize(
    ("sourcetype", "raw", "expected_topic"),
    [
        ("grafana:alert", _grafana("critical"), "critical"),
        ("grafana:alert", _grafana("alert"), "alert"),
        ("grafana:alert", _grafana("info"), "info"),
        ("grafana:alert", _grafana("warning"), "info"),
        ("grafana:alert", _grafana("warning", ntfy="true"), "alert"),
        ("grafana:alert", _grafana("alert", status="resolved"), "info"),
        ("grafana:alert", _grafana("critical", status="resolved"), "critical"),
        ("grafana:alert", _grafana("unknown"), "alert"),
        ("grafana:alert", _grafana(None), "alert"),
        ("grafana:alert", _grafana("info", "critical"), "critical"),
        ("grafana:alert", "not json", "alert"),
        (
            "nautobot:drift",
            json.dumps({
                "severity": "critical",
                "missing_in_nautobot": ["m1", "m2", "m3", "m4", "m5", "m6"],
                "extra_in_nautobot": ["e1", "e2", "e3", "e4", "e5", "e6"],
                "tag_drift": ["t1", "t2"],
            }),
            "observability",
        ),
        ("nautobot:drift", json.dumps({"severity": "warning"}), None),
        ("nautobot:drift", "not json", None),
    ],
    ids=["critical", "alert", "info", "warning", "warning-with-ticket", "recovered", "recovered-critical", "unknown",
         "missing", "mixed", "unreadable", "critical-drift", "noncritical-drift", "unreadable-drift"],
)
def test_alert_topic_comes_from_event_severity(sourcetype, raw, expected_topic):
    event = _run_pipeline(sourcetype, raw)
    if expected_topic is None:
        assert event is None
        return

    assert event["topic"] == expected_topic
    if sourcetype == "nautobot:drift":
        assert event["title"] == "Nautobot drift"
        assert event["message"] == (
            "Nautobot drift (critical): missing=6 [m1, m2, m3, m4, m5, ...] "
            "extra=6 [e1, e2, e3, e4, e5, ...] tag_drift=2"
        )
        assert (event["priority"], event["tags"], event["click"]) == (
            4, ["warning", "observability"], "https://logs.example.test/search",
        )


@pytest.mark.parametrize(
    ("severity", "hub_label", "ticket"),
    [("warning", None, False), ("warning", "true", True), ("alert", None, True), ("critical", None, True), (None, None, True)],
)
def test_only_an_unlabelled_warning_opens_no_ticket(severity, hub_label, ticket):
    labels = {key: value for key, value in (("severity", severity), ("ntfy", hub_label)) if value}
    for status in ("firing", "resolved"):
        raw = json.dumps({"status": status, "alerts": [{"status": status, "labels": labels}]})
        tags = _run_pipeline("grafana:alert", raw)["tags"]
        assert tags[1] == "observability"
        assert ("no-zammad" not in tags) is ticket


def test_the_hub_output_uses_event_topic_and_only_message_fields():
    output = _outputs()["ntfy_grafana_alerts"]
    assert output["url"] == "https://ntfy.example.test/"
    fields = {
        "topic": "alert", "message": "one alert", "title": "Alert", "priority": 4,
        "tags": ["warning"], "click": "https://logs.example.test",
    }
    send = f"return {output['customSourceExpression']};"
    body = _node(send, **fields, _raw="the full event", other="not for the hub")
    assert json.loads(body) == fields
    for wrong in ({"message": ""}, {"message": None}, {"title": None}, {"priority": "4"}, {"priority": None},
                  {"topic": "unknown"}, {"topic": None}):
        assert _node(send, **{**fields, **wrong}) is None, wrong
    assert _node(send, **{key: value for key, value in fields.items() if key != "topic"}) is None


def test_the_input_connects_the_hub_and_the_role_requires_its_destination():
    inputs = (CRIBL / "templates/inputs.yml.j2").read_text(encoding="utf-8")
    assert "grafana_alerts_ntfy" in DEFAULTS["cribl_stream_base_pipelines"]
    assert re.findall(r"output: ntfy_grafana_alerts\n +pipeline: (\S+)", inputs) == ["grafana_alerts_ntfy"]
    assert len(re.findall(r"output: ntfy_grafana_alerts\b", inputs)) == 1
    tasks = yaml.safe_load((CRIBL / "tasks/main.yml").read_text(encoding="utf-8"))
    (guard,) = [task for task in tasks if task["name"] == "Require the ntfy destination for Grafana alert delivery"]
    conditions = " ".join(guard["ansible.builtin.assert"]["that"])
    assert "cribl_stream_alerts_ntfy_url " in conditions
    assert "cribl_stream_alerts_ntfy_publish_url " in conditions


def test_pipeline_functions_use_their_own_field_names():
    assert PIPELINES
    for path in PIPELINES:
        for block in re.split(r"^  - id: ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
            name, body = block.split("\n", 1)
            keys = set(re.findall(r"^      (srcExpr|srcField|dstField|destField): ", body, flags=re.M))
            assert name != "parser", f"{path}: the parser function has the id serde"
            if name == "unroll":
                assert keys == {"srcExpr", "dstField"}, path
            if name == "serde":
                assert {"srcField", "dstField"} <= keys and "destField" not in keys, path


def test_the_policy_groups_per_rule_and_limits_repeats():
    grafana = ROLES / "grafana_stack"
    defaults = yaml.safe_load((grafana / "defaults/main/00-core.yml").read_text(encoding="utf-8"))
    template = (grafana / "templates/alerting/notification-policies.yml.j2").read_text(encoding="utf-8")
    (policy,) = _yaml(template, **{**defaults, "grafana_stack_alert_repeat_interval": "30m"})["policies"]
    assert (policy["group_by"], policy["group_wait"], policy["group_interval"], policy["repeat_interval"]) == (
        ["alertname", "grafana_folder"], "15m", "12h", "30m")
    routes = [
        (route["object_matchers"], route["receiver"], route.get("group_wait"), route.get("group_interval"),
         route["repeat_interval"])
        for route in policy["routes"]
    ]
    assert routes == [
        ([["repeat", "=", "5d"]], "cribl-alerts", None, None, "5d"),
        ([["repeat", "=", "1h"]], "homelab-status-slack", "30s", "1h", "1h"),
        ([["severity", "=", "alert"]], "cribl-alerts", None, None, "24h"),
        ([["severity", "=", "info"]], "cribl-alerts", None, None, "24h"),
        ([["repeat", "=", "30m"]], "critical-slack", "30s", "15m", "30m"),
        ([["repeat", "=", "24h"]], "critical-slack", "30s", "15m", "24h"),
        ([["severity", "=", "critical"]], "critical-slack", "30s", "15m", "4h"),
    ]


@pytest.mark.parametrize("channel", ["example-channel-id", ""], ids=["enabled", "disabled"])
def test_ai_reset_alerts_use_the_opt_in_slack_route_only(channel):
    grafana = ROLES / "grafana_stack"
    defaults = yaml.safe_load((grafana / "defaults/main/00-core.yml").read_text(encoding="utf-8"))
    values = {**defaults, "grafana_stack_ai_news_slack_channel": channel}
    contactpoints = _yaml(
        (grafana / "templates/alerting/contactpoints.yml.j2").read_text(encoding="utf-8"), **values
    )["contactPoints"]
    (policy,) = _yaml(
        (grafana / "templates/alerting/notification-policies.yml.j2").read_text(encoding="utf-8"), **values
    )["policies"]
    rules = _yaml(
        (grafana / "templates/alerting/rules-ai-efficiency.yml.j2").read_text(encoding="utf-8"),
        grafana_stack_alert_folder="Alerting",
    )["groups"][0]["rules"]
    ai_contactpoints = [point for point in contactpoints if point["name"] == "ai-news-slack"]
    ai_routes = [route for route in policy["routes"] if route["receiver"] == "ai-news-slack"]

    if not channel:
        assert ai_contactpoints == ai_routes == []
        assert all(rule["labels"]["repeat"] == "5d" for rule in rules if rule["uid"] in {
            "codex-limit-reset", "agent-week-reset",
        })
        assert policy["routes"][0]["receiver"] == "cribl-alerts"
        return

    (contactpoint,) = ai_contactpoints
    (route,) = ai_routes
    assert contactpoint["receivers"][0]["type"] == "slack"
    assert contactpoint["receivers"][0]["disableResolveMessage"] is True
    assert contactpoint["receivers"][0]["settings"]["recipient"] == channel
    assert contactpoint["receivers"][0]["settings"]["token"] == "${GRAFANA_ALERT_SLACK_BOT_TOKEN}"
    assert route == {
        "receiver": "ai-news-slack",
        "object_matchers": [["alertname", "=~", "^(Our Codex limit was reset|Agent week was reset)$"]],
        "repeat_interval": "5d",
    }
    assert policy["routes"][0] == route
    matcher = route["object_matchers"][0]
    matched = [rule["title"] for rule in rules if re.fullmatch(matcher[2], rule["title"])]
    assert matched == ["Our Codex limit was reset", "Agent week was reset"]
