"""The log filter of the Splunk output keeps declared attributes and removes every other one."""

import json
import subprocess
from pathlib import Path

import jinja2
import yaml

PIPELINE = Path(__file__).resolve().parents[1] / "roles/cribl_stream/templates/pipelines/secret_redaction/conf.yml.j2"
RUN = """const [code, event] = JSON.parse(require('fs').readFileSync(0));
new Function('__e', code)(event);
console.log(JSON.stringify(event));"""


def test_log_filter_keeps_declared_and_removes_other_attributes():
    template = jinja2.Environment(trim_blocks=True).from_string(PIPELINE.read_text(encoding="utf-8"))
    functions = yaml.safe_load(template.render(
        cribl_stream_otel_agent_tag_defaults={},
        cribl_stream_otel_splunk_safe_attributes=[],
        cribl_stream_otel_run_tags=["run.tag"],
        cribl_stream_otel_splunk_safe_log_attributes=["status"],
        cribl_stream_secret_redaction_rules=[],
    ))["functions"]
    code = next(f for f in functions if "otel:log" in f["filter"])["conf"]["code"]
    # Cribl refuses to load a Code function that contains this word.
    assert "prototype" not in code

    event = {"attributes": {"run.tag": "a", "status": "b", "body": "c", "constructor": "d"}}
    result = subprocess.run(["node", "-e", RUN], input=json.dumps([code, event]), capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == {"attributes": {"run.tag": "a", "status": "b"}}
