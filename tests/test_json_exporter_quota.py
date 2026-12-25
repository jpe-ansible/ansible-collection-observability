"""The exporter's JSONPath has no `&&` and never matches a JSON number against an integer."""

import json
import re
from pathlib import Path

import jinja2
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/prometheus_stack"


def test_quota_windows_render_paths_the_exporter_can_match():
    defaults = yaml.safe_load((ROLE / "defaults/main/10-json-exporter.yml").read_text(encoding="utf-8"))
    environment = jinja2.Environment(undefined=jinja2.StrictUndefined)
    environment.filters |= {"bool": bool, "to_json": json.dumps}
    template = environment.from_string((ROLE / "templates/json-exporter.yml.j2").read_text(encoding="utf-8"))
    rendered = yaml.safe_load(template.render(defaults, prometheus_stack_json_exporter_credentials={"zcode": "test"}))

    metrics = rendered["modules"]["zcode_quota"]["metrics"]
    windows = {metric["labels"]["window"]: metric["values"]["window_seconds"] for metric in metrics}
    assert windows == {"5h": "18000", "weekly": "604800"}
    assert all(re.fullmatch(r"\{\.data\.limits\[\?\(@\.unit == \d+\.\d+\)\]\}", metric["path"]) for metric in metrics)
