"""Pin the ClickHouse config.d override that the langfuse_docker role renders."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import jinja2
import yaml

ROLE_DIR = Path(__file__).resolve().parents[2] / "roles/langfuse_docker"
DEFAULTS_DIR = ROLE_DIR / "defaults/main"
OVERRIDE_TEMPLATE = ROLE_DIR / "templates/clickhouse-system-logs.xml.j2"


def test_embedded_clickhouse_retains_two_system_logs_and_removes_the_rest():
    defaults: dict = {}
    for path in sorted(DEFAULTS_DIR.glob("*.yml")):
        defaults.update(yaml.safe_load(path.read_text(encoding="utf-8")))
    rendered = jinja2.Template(
        OVERRIDE_TEMPLATE.read_text(encoding="utf-8")
    ).render(**defaults)
    root = ET.fromstring(rendered)
    assert root.findtext("logger/level") == "information"
    tags = [child.tag for child in root]
    assert len(tags) == len(set(tags)), tags
    for table in ("query_log", "part_log"):
        assert root.findtext(f"{table}/ttl") == (
            "event_date + INTERVAL 14 DAY DELETE"
        ), table
    for table in (
        "trace_log", "metric_log", "asynchronous_metric_log", "processors_profile_log",
        "text_log", "opentelemetry_span_log",
    ):
        element = root.find(table)
        assert element is not None
        assert element.get("remove") == "1"
        assert len(list(element)) == 0
