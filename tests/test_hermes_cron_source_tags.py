"""Main-log lines count under every tag their senders use; the journal copy does not."""

import json
import re
import subprocess
from pathlib import Path

import pytest
import yaml

TEMPLATE = Path(__file__).resolve().parents[1] / (
    "roles/cribl_stream/templates/pipelines/hermes_cron_to_metrics/conf.yml.j2"
)
LINE = (
    "<133>Dec 23 21:02:50 hermes-example {tag} 2026-12-23 21:02:50,739 INFO cron.scheduler: "
    "Job 'abcdef012345': delivered to slack:C0EXAMPLE via live adapter"
)
NODE = r"""
const p = JSON.parse(process.argv[1]);
const e = {_raw: p.raw};
for (const a of p.adds) e[a.name] = Function('_raw', 'event', `with (event) { return (${a.value}); }`)(p.raw, e);
const dropped = Function('event', `with (event) { return (${p.drop}); }`)(e);
console.log(JSON.stringify({agent: e.agent, outcome: e.outcome, dropped: Boolean(dropped)}));
"""


def _evaluate(tag):
    text = re.sub(r"\{\{.*?\}\}", "30", TEMPLATE.read_text(encoding="utf-8"))
    functions = yaml.safe_load(text)["functions"]
    payload = {
        "raw": LINE.format(tag=tag),
        "adds": [a for f in functions if f["id"] == "eval" for a in f["conf"]["add"]],
        "drop": next(f["filter"] for f in functions if f["id"] == "drop"),
    }
    done = subprocess.run(["node", "-e", NODE, json.dumps(payload)], capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


@pytest.mark.parametrize("tag", ["hermes-file", "hermes:agent", "hermes:errors"])
def test_main_log_lines_count_for_the_root_profile(tag):
    assert _evaluate(tag) == {"agent": "hermes-example/root", "outcome": "delivered", "dropped": False}


def test_the_journal_copy_does_not_count():
    assert _evaluate("hermes[190]:")["dropped"] is True
