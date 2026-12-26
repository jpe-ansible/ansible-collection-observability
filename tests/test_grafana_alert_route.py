"""Grafana alerts reach the hub or Slack exactly once, and the hub gets only the message fields."""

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


def _functions(pipeline, cutover):
    text = (CRIBL / f"templates/pipelines/{pipeline}/conf.yml.j2").read_text(encoding="utf-8")
    return _yaml(
        text,
        cribl_stream_alerts_splunk_search_url="https://logs.example.test/search",
        cribl_stream_grafana_ntfy_cutover_verified=cutover,
    )["functions"]


def _outputs():
    text = (CRIBL / "templates/outputs.yml.j2").read_text(encoding="utf-8")
    start = text.index("{% if cribl_stream_alerts_ntfy_url")
    end = text.index("{% endif %}", text.index("  slack_grafana_alerts:")) + len("{% endif %}")
    return _yaml(
        text[start:end],
        cribl_stream_alerts_ntfy_url="https://ntfy.example.test",
        cribl_stream_alerts_ntfy_publish_url="https://ntfy.example.test/",
        cribl_stream_alerts_ntfy_topic="observability",
        cribl_stream_alerts_slack_webhook="https://hooks.example.test/alerts",
    )


def test_both_pipelines_are_installed_and_the_cutover_is_off_by_default():
    assert {"grafana_alerts_ntfy", "grafana_alerts_slack"} <= set(DEFAULTS["cribl_stream_base_pipelines"])
    assert "cribl_stream_base_pipelines" in DEFAULTS["cribl_stream_pipelines"]
    assert DEFAULTS["cribl_stream_grafana_ntfy_cutover_verified"] is False


def test_only_labelled_alerts_take_the_hub_before_the_cutover():
    hub, slack = _functions("grafana_alerts_ntfy", False), _functions("grafana_alerts_slack", False)
    # The same classifier runs in both pipelines, so an alert never takes both ways or none.
    assert hub[0] == slack[1]
    assert hub[0]["filter"] == "sourcetype === 'grafana:alert'"
    classify = hub[0]["conf"]["code"] + "\nreturn __e.github_actions_ntfy;"
    for raw, selected in (
        ('{"alerts": [{"labels": {"ntfy": "true"}}]}', True),
        ('{"alerts": [{"labels": {"severity": "warning"}}]}', False),
        ('{"alerts":[', False),
    ):
        assert _node(classify, __e={"_raw": raw}) is selected
    assert hub[1]["filter"] == (
        "sourcetype !== 'grafana:alert:canary' && !(sourcetype === 'grafana:alert' && github_actions_ntfy)")
    assert hub[2]["filter"] == (
        "sourcetype === 'grafana:alert:canary' || (sourcetype === 'grafana:alert' && github_actions_ntfy)")


@pytest.mark.parametrize(
    ("cutover", "sourcetype", "labelled", "severity", "hub_drops", "slack_drops"),
    [
        (False, "grafana:alert", True, None, False, True),
        (False, "grafana:alert", False, None, True, False),
        (True, "grafana:alert", True, None, False, True),
        (True, "grafana:alert", False, None, False, True),
        (False, "grafana:alert:canary", False, None, False, True),
        (True, "grafana:alert:canary", False, None, False, True),
        (False, "nautobot:drift", False, "critical", True, False),
        (True, "nautobot:drift", False, "critical", True, False),
        (True, "nautobot:drift", False, "warning", True, True),
        (True, "nautobot:drift", False, None, True, True),
    ],
)
def test_each_event_leaves_on_one_way(cutover, sourcetype, labelled, severity, hub_drops, slack_drops):
    event = {"sourcetype": sourcetype, "github_actions_ntfy": labelled, "nautobot_drift_event": {"severity": severity}}
    for pipeline, index, drops in (("grafana_alerts_ntfy", 1, hub_drops), ("grafana_alerts_slack", 2, slack_drops)):
        function = _functions(pipeline, cutover)[index]
        assert function["id"] == "drop"
        assert _node(f"return Boolean({function['filter']});", **event) is drops, pipeline


def test_the_cutover_sends_every_grafana_alert_to_the_hub():
    hub, slack = _functions("grafana_alerts_ntfy", True), _functions("grafana_alerts_slack", True)
    assert [function["filter"] for function in hub] == [
        "sourcetype === 'grafana:alert'",
        "sourcetype !== 'grafana:alert:canary' && sourcetype !== 'grafana:alert'",
        "sourcetype === 'grafana:alert:canary' || sourcetype === 'grafana:alert'",
    ]
    assert slack[0]["filter"] == "sourcetype === 'nautobot:drift'"
    assert "true || github_actions_ntfy" in slack[2]["filter"]


def test_the_hub_gets_only_the_message_fields():
    outputs = _outputs()
    for output in outputs.values():
        assert (output["customPayloadExpression"], output["customEventDelimiter"]) == ("`${events}`", "\n")
    hub = outputs["ntfy_grafana_alerts"]
    assert hub["url"] == "https://ntfy.example.test/"
    fields = {"message": "one alert", "title": "Alert", "priority": 4, "tags": ["warning"], "click": "https://logs.example.test"}
    send = f"return {hub['customSourceExpression']};"
    body = _node(send, **fields, _raw="the full event", other="not for the hub")
    assert json.loads(body) == {"topic": "observability", **fields}
    for wrong in ({"message": ""}, {"message": None}, {"title": None}, {"priority": "4"}, {"priority": None}):
        assert _node(send, **{**fields, **wrong}) is None, wrong


def test_the_inputs_connect_each_output_once_and_the_role_requires_the_hub():
    inputs = (CRIBL / "templates/inputs.yml.j2").read_text(encoding="utf-8")
    for output, pipeline in (("ntfy_grafana_alerts", "grafana_alerts_ntfy"), ("slack_grafana_alerts", "grafana_alerts_slack")):
        assert re.findall(rf"output: {output}\n +pipeline: (\S+)", inputs) == [pipeline]
        assert len(re.findall(rf"output: {output}\b", inputs)) == 1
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
        ["alertname", "grafana_folder"], "30s", "1h", "30m")
    routes = [
        (route["object_matchers"], route["receiver"], route.get("group_interval"), route["repeat_interval"])
        for route in policy["routes"]
    ]
    assert routes == [
        ([["repeat", "=", "5d"]], "cribl-alerts", None, "5d"),
        ([["repeat", "=", "1h"]], "homelab-status-slack", None, "1h"),
        ([["severity", "=", "warning"]], "cribl-alerts", None, "24h"),
        ([["severity", "=", "info"]], "cribl-alerts", None, "24h"),
        ([["repeat", "=", "30m"]], "critical-slack", "15m", "30m"),
        ([["repeat", "=", "24h"]], "critical-slack", "15m", "24h"),
        ([["severity", "=", "critical"]], "critical-slack", "15m", "4h"),
    ]
