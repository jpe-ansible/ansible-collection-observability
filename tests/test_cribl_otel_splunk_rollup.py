"""Splunk leg of the OTLP metrics pipeline rolls up to the configured window."""
import pytest

from test_cribl_litellm_trace_contract import enrich, render


PIPELINE = "otel_metrics_to_splunk"


def _step_ids(pipeline):
    return [step["id"] for step in pipeline["functions"]]


def test_rollup_renders_once_after_leading_drop_with_default_window():
    pipeline = render(PIPELINE)
    ids = _step_ids(pipeline)
    assert ids.count("rollup_metrics") == 1
    assert ids.index("rollup_metrics") == ids.index("drop") + 1
    assert [add["name"] for add in pipeline["functions"][-1]["conf"]["add"]] == ["index", "sourcetype"]
    rollup = pipeline["functions"][ids.index("rollup_metrics")]
    assert rollup["conf"] == {"dimensions": ["*"], "timeWindow": "300s", "gaugeRollup": "last"}


def test_zero_window_renders_no_rollup():
    pipeline = render(PIPELINE, cribl_stream_otel_splunk_rollup_window_sec=0)
    assert "rollup_metrics" not in _step_ids(pipeline)


@pytest.mark.parametrize(
    ("service", "sent", "index"),
    [
        ("claude-code", None, "llm_metrics"),
        ("RustFS", None, "netmon_metrics"),
        (None, None, "llm_metrics"),
        ("claude-code", "llm", "llm"),
        ("claude-code", "netmon_metrics", "llm_metrics"),
    ],
)
def test_index_follows_the_service_and_never_the_sender(service, sent, index):
    fields = {"service.name": service} if service else {}
    event = enrich(PIPELINE, {}, __otlp={"type": "metrics"}, index=sent, **fields)
    assert event["index"] == index


PROMETHEUS_PIPELINE = "prometheus_to_netmon"


def _downsample_drops(pipeline):
    return [step for step in pipeline["functions"]
            if "Math.floor(_time / 60) %" in step.get("filter", "")]


@pytest.mark.parametrize(
    ("minutes", "expected"),
    [
        (None, "% 5"),
        (3, "% 3"),
        (0, None),
    ],
)
def test_prometheus_downsample_follows_the_configured_minutes(minutes, expected):
    overrides = {} if minutes is None else {
        "cribl_stream_prometheus_splunk_downsample_minutes": minutes}
    drops = _downsample_drops(render(PROMETHEUS_PIPELINE, **overrides))
    if expected is None:
        assert drops == []
    else:
        assert len(drops) == 1
        assert drops[0]["filter"] == (
            "/^(pve_node_exporter|guest_node_exporter)$/.test(job) "
            f"&& Math.floor(_time / 60) {expected} !== 0"
        )
