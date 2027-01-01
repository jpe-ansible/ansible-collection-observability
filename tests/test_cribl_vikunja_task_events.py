"""Contract tests for the task-event feed in the Cribl role (source, pipelines, cap, Slack line)."""

import json

import pytest

from health_probes_check_mode_support import role_file
from test_grafana_alert_route import _node, _yaml

CRIBL = role_file("roles/cribl_stream")
DAILY_CAP_BYTES = 20 * 1024 * 1024


def _text(*suffixes: str) -> str:
    return "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(CRIBL.rglob("*"))
        if path.is_file() and path.suffix in suffixes
    )


def test_feed_is_declared_and_off_by_default():
    defaults = _text(".yml")
    assert "cribl_stream_vikunja_task_events_enabled: false" in defaults
    assert "vikunja_task_events" in _text(".yml", ".j2")


def test_source_is_the_native_http_source_and_takes_no_literal_shared_value():
    templates = _text(".j2")
    defaults = _text(".yml")
    assert "type: http" in templates
    assert "vikunja_task_events" in templates
    # The accepted header value comes from a variable, never a literal.
    assert "cribl_stream_vikunja_task_events_header_value" in templates
    assert "cribl_stream_vikunja_task_events_header_value: >-" in defaults
    assert (
        "cribl_stream_vikunja_task_events_password: "
        "\"{{ lookup('ansible.builtin.env', 'VIKUNJA_TASK_EVENTS_PASSWORD') }}\""
    ) in defaults
    assert "~ (cribl_stream_vikunja_task_events_password\n" in defaults
    assert "default('vikunja-task-events', true)" in defaults
    assert "CRIBL_VIKUNJA_TASK_EVENTS_HEADER_VALUE" not in defaults


def test_pipeline_keeps_the_actor_and_trims_text():
    templates = _text(".j2")
    for field in ("doer", "event", "task_id", "project_id"):
        assert field in templates
    assert "slice(0, 200)" in templates


def test_daily_cap_is_one_number_and_excess_is_dropped():
    defaults = _text(".yml")
    assert f"cribl_stream_vikunja_task_events_daily_cap_bytes: {DAILY_CAP_BYTES}" in defaults
    templates = _text(".j2")
    assert "(cribl_stream_vikunja_task_events_daily_cap_bytes | int) // 24" in defaults
    assert "id: suppress" in templates
    assert "numAllowed: {{ cribl_stream_vikunja_task_events_hourly_event_cap }}" in templates
    assert "suppressPeriodSec: 3600" in templates
    assert "dropEvents: true" in templates
    assert "onBackpressure: drop" in templates
    assert "throttleRatePerSec" not in templates
    max_event_bytes = 2048
    assert f"cribl_stream_vikunja_task_events_max_event_bytes: {max_event_bytes}" in defaults
    hourly = DAILY_CAP_BYTES // 24 // max_event_bytes
    assert hourly * 24 * max_event_bytes <= DAILY_CAP_BYTES


ACTIVITY = CRIBL / "templates/pipelines/vikunja_task_activity/conf.yml.j2"
TASK = {"id": 4242, "index": 17, "identifier": "#17", "title": "Rotate the backup key", "done": False}
DONE = {"done": True, "done_at": "2027-01-01T12:00:00Z", "updated": "2027-01-01T12:00:01Z"}
ZERO = "0001-01-01T00:00:00Z"
DOER = {"id": 7, "name": "Ada Example", "username": "ada"}
LINK = "<https://tasks.example.test/tasks/4242|Rotate the backup key>"


def _activity(event_name, **data):
    """Run one webhook event through the activity pipeline's drop filter and code; None when dropped."""
    drop, code, repeat, *_ = _yaml(
        ACTIVITY.read_text(encoding="utf-8"),
        cribl_stream_vikunja_task_activity_base_url="https://tasks.example.test",
        cribl_stream_vikunja_task_activity_muted_commenters="^bot-",
        cribl_stream_vikunja_task_events_hourly_event_cap=426,
    )["functions"]
    assert (drop["id"], code["id"], repeat["id"]) == ("drop", "code", "suppress")
    assert (repeat["conf"]["keyExpr"], repeat["conf"]["numAllowed"]) == ("repeat_key", 1)
    event = {"event_name": event_name, "time": "2027-01-01T12:00:00Z", "data": data}
    if _node(f"return {drop['filter']};", **event):
        return None
    return _node(code["conf"]["code"] + "\nreturn __e;", __e=event)


def _slack_payload(event_name, **data):
    """Render the Slack output's request body for one webhook event."""
    event = _activity(event_name, **data)
    outputs = (CRIBL / "templates/outputs/vikunja_task_events.yml.j2").read_text(encoding="utf-8")
    start = outputs.index("{% if cribl_stream_vikunja_task_activity_slack_url")
    output = _yaml(
        outputs[start:outputs.index("{% endif %}", start)] + "{% endif %}",
        cribl_stream_vikunja_task_activity_slack_url="https://hooks.example.test/services/T/B/X",
    )["vikunja_task_activity_slack"]
    assert output["url"] == "https://hooks.example.test/services/T/B/X"
    assert (output["type"], output["maxPayloadEvents"], output["customDropWhenNull"]) == ("webhook", 1, True)
    body = _node(f"return {output['customSourceExpression']};", **{"text": None, **event})
    return None if body is None else json.loads(body)


@pytest.mark.parametrize(
    ("event_name", "data", "line"),
    [
        ("task.created", {"task": TASK}, f"🆕 {LINK} · created · Ada Example"),
        ("task.updated", {"task": {**TASK, **DONE}}, f"✅ {LINK} · done · Ada Example"),
        (
            "task.updated",
            {"task": {**TASK, **DONE, "updated": "2027-01-01T13:00:00Z"}},
            f"✏️ {LINK} · changed · Ada Example",
        ),
        (
            "task.updated",
            {"task": {**TASK, "done_at": ZERO, "priority": 3, "due_date": "2027-01-05T09:00:00Z",
                      "percent_done": 0.5, "labels": [{"title": "a"}, {"title": "b"}]}},
            f"✏️ {LINK} · changed, now priority 3, due 2027-01-05, 50%, labels a, b · Ada Example",
        ),
        (
            "task.updated",
            {"task": {**TASK, "done_at": ZERO, "due_date": ZERO, "priority": 0, "labels": None}},
            f"✏️ {LINK} · changed · Ada Example",
        ),
        (
            "task.relation.created",
            {"task": TASK, "relation": {"task_id": 4242, "other_task_id": 99, "relation_kind": "blocked"}},
            f"✏️ {LINK} · relation created: blocked 99 · Ada Example",
        ),
        (
            "task.attachment.created",
            {"task": TASK, "attachment": {"id": 3, "file": {"name": "plan.pdf"}}},
            f"✏️ {LINK} · attachment created: plan.pdf · Ada Example",
        ),
        ("task.deleted", {"task": TASK}, f"⛔ {LINK} · deleted · Ada Example"),
        (
            "task.comment.created",
            {"task": TASK, "comment": {"id": 9, "comment": "<p>Ready &amp; <b>waiting</b> for a &lt;key&gt;</p>"}},
            f"✏️ {LINK} · comment created: Ready &amp; waiting for a &lt;key&gt; · Ada Example",
        ),
        (
            "task.assignee.created",
            {"task": TASK, "assignee": {"name": "", "username": "grace"}},
            f"✏️ {LINK} · assignee created: grace · Ada Example",
        ),
        (
            "task.created",
            {"task": {**TASK, "title": "R&D <draft> | \"quoted\" 'single' " + "x" * 60}},
            "🆕 <https://tasks.example.test/tasks/4242|R&amp;D &lt;draft&gt; | \"quoted\" 'single' "
            + "x" * 27 + "…> · created · Ada Example",
        ),
    ],
    ids=["created", "done", "changed-after-done", "changed-values", "changed-no-values", "relation", "attachment",
         "deleted", "comment", "assignee", "special-characters"],
)
def test_each_task_event_becomes_one_slack_line(event_name, data, line):
    assert _slack_payload(event_name, doer=DOER, **data) == {"text": line}


def test_an_event_without_a_task_sends_nothing():
    assert _slack_payload("task.created", doer=DOER) is None


def test_repeated_updates_share_a_key_and_distinct_news_does_not():
    def key(event_name, **data):
        return _activity(event_name, doer=DOER, **{"task": TASK, **data})["repeat_key"]

    assert key("task.updated") == key("task.updated", task={**TASK, "priority": 5})
    assert key("task.updated") != key("task.updated", task={**TASK, **DONE})
    assert key("task.updated") != key("task.updated", task={**TASK, "id": 4243})
    comments = [key("task.comment.created", comment={"comment": text}) for text in ("one", "two")]
    assert comments[0] != comments[1]


def test_only_comments_of_muted_accounts_are_dropped():
    bot = {"username": "bot-example"}
    comment = {"comment": "Still checking"}
    assert _activity("task.comment.created", doer=bot, task=TASK, comment=comment) is None
    assert _activity("task.comment.created", doer=DOER, task=TASK, comment=comment) is not None
    assert _activity("task.updated", doer=bot, task=TASK) is not None


def test_the_silent_feed_alert_is_provisioned_and_reads_the_source():
    grafana = role_file("roles/grafana_stack")
    assert "    - rules-task-feed\n" in (grafana / "tasks/provisioning.yml").read_text(encoding="utf-8")
    (group,) = _yaml(
        (grafana / "templates/alerting/rules-task-feed.yml.j2").read_text(encoding="utf-8"),
        grafana_stack_alert_folder="Example",
        grafana_stack_alert_eval_interval="1m",
    )["groups"]
    (rule,) = group["rules"]
    metric = 'sum(sum_over_time(cribl_logstream_total_in_events{input=~"(http:)?vikunja_task_events"}[%s])) > 0'
    assert rule["data"][0]["model"]["expr"] == f"{metric % '30d'} unless {metric % '24h'}"


@pytest.mark.parametrize("slack_url", ["https://hooks.example.test/services/T/B/X", ""], ids=["on", "off"])
def test_the_source_connects_slack_only_with_a_webhook_url(slack_url):
    source = _yaml(
        (CRIBL / "templates/inputs/vikunja_task_events.yml.j2").read_text(encoding="utf-8"),
        cribl_stream_vikunja_task_events_enabled=True,
        cribl_stream_vikunja_task_events_port=10080,
        cribl_stream_vikunja_task_events_header_value="Basic example",
        cribl_stream_vikunja_task_activity_slack_url=slack_url,
        cribl_stream_pq_enabled="true",
        undef=lambda **_: "",
    )["http:vikunja_task_events"]
    slack = [{"output": "vikunja_task_activity_slack", "pipeline": "vikunja_task_activity"}]
    assert source["connections"] == [
        {"output": "vikunja_task_events_splunk", "pipeline": "vikunja_task_events"},
        *(slack if slack_url else []),
    ]


def test_the_activity_pipeline_and_both_outputs_reach_the_worker():
    install = (CRIBL / "defaults/main/00-install.yml").read_text(encoding="utf-8")
    assert "['vikunja_task_activity']" in install
    assert 'cribl_stream_vikunja_task_activity_slack_url: ""' in _text(".yml")
    reconcile = (CRIBL / "tasks/outputs.yml").read_text(encoding="utf-8")
    assert "'vikunja_task_events_splunk' in cribl_stream_outputs_live_ids" in reconcile
    assert "cribl_stream_vikunja_task_activity_live.get('url', '')" in reconcile
