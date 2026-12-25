"""A job that its time limit ended is sent once, with the limit; a job that a newer run replaced is not."""

import itertools
import json
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jinja2
import pytest
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/cribl_stream"
RUN = """const [codes, event] = JSON.parse(require('fs').readFileSync(0));
new Function('__e', codes[0])(event);
const rows = [];
for (const part of event.__ghaParts) {
  const one = { github_payload: part };
  new Function('__e', codes[1])(one);
  rows.push(...one.__ghaRows);
}
console.log(JSON.stringify(rows));"""


def render(name, **values):
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(ROLE / "templates" / name.rsplit("/", 1)[0]),
        trim_blocks=True, keep_trailing_newline=True, undefined=jinja2.StrictUndefined)
    env.filters |= {"product": itertools.product, "to_json": json.dumps,
                    "regex_replace": lambda text, old, new: re.sub(old, new, text)}
    defaults = yaml.safe_load((ROLE / "defaults/main/56-github-actions.yml").read_text(encoding="utf-8"))
    plain = {key: value for key, value in defaults.items() if "{{" not in str(value)}
    return yaml.safe_load(env.get_template(name.rsplit("/", 1)[1]).render(**plain | values))


def test_only_a_job_that_its_limit_ended_is_sent():
    functions = render("pipelines/github_actions/conf.yml.j2")["functions"]
    codes = [f["conf"]["code"] for f in functions if f["id"] == "code"][:2]

    def job(number, message, hours):
        ended = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        return {"databaseId": number, "name": f"job {number}", "completedAt": ended,
                "annotations": {"nodes": [{"message": message}, {"message": "An old action version"}]}}

    limit = "The job has exceeded the maximum execution time of 10m0s"
    commit = {"checkSuites": {"nodes": [
        {"workflowRun": None, "checkRuns": {"nodes": []}},
        {"workflowRun": {"databaseId": 4, "workflow": {"name": "CI"}}, "checkRuns": {"nodes": [
            job(4, limit, 1) | {"annotations": None}]}},
        {"workflowRun": {"databaseId": 5, "workflow": {"name": "CI"}}, "checkRuns": {"nodes": [
            job(1, limit, 1), job(2, "Canceling since a higher priority waiting request exists", 1), job(3, limit, 9)]}},
    ]}}
    payload = {"data": {"cut": {
        "name": "demo", "owner": {"login": "example"}, "developRef": None,
        "defaultBranchRef": {"target": {"history": {"nodes": [commit]}}},
        "pullRequests": {"nodes": [{"commits": {"nodes": [{"commit": commit}]}}]},
    }}}
    result = subprocess.run(["node", "-e", RUN], input=json.dumps([codes, {"github_payload": payload}]),
                            capture_output=True, text=True, check=True)
    rows = json.loads(result.stdout)
    assert [(row["sourcetype"], row["fields"]["job_id"], row["fields"]["limit"]) for row in rows] == [
        ("github:actions:cut", 1, "10m0s")]


@pytest.mark.parametrize("alias", ["repository", "cut"])
def test_an_entry_that_github_leaves_empty_does_not_stop_the_rest(alias):
    functions = render("pipelines/github_actions/conf.yml.j2")["functions"]
    codes = [f["conf"]["code"] for f in functions if f["id"] == "code"][:2]
    unreadable = {"nodes": [None, {"number": 7, "commits": {"nodes": [None]}}]}
    payload = {"data": {alias: {
        "name": "demo", "owner": {"login": "example"}, "developRef": None, "defaultBranchRef": {"target": None},
        "pullRequests": unreadable, "activePullRequests": unreadable,
    }}}
    result = subprocess.run(["node", "-e", RUN], input=json.dumps([codes, {"github_payload": payload}]),
                            capture_output=True, text=True, check=True)
    numbers = [row["fields"]["number"] for row in json.loads(result.stdout)]
    assert numbers == ([7] if alias == "repository" else [])


def test_a_failed_scheduled_run_of_a_private_repository_becomes_one_sample():
    functions = render("pipelines/github_actions_metrics/conf.yml.j2")["functions"]
    codes = [f["conf"]["code"] for f in functions if f["id"] == "code"][:2]
    published = {f["conf"]["fields"][0]["outFieldExpr"] for f in functions if f["id"] == "publish_metrics"}

    def run(number, minutes):
        ended = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        return {"id": number, "run_attempt": 1, "name": "CI", "event": "schedule", "status": "completed",
                "conclusion": "failure", "run_started_at": (ended - timedelta(minutes=2)).isoformat(),
                "updated_at": ended.isoformat(), "repository": {"name": "demo", "owner": {"login": "example"}}}

    payload = {"total_count": 2, "workflow_runs": [run(1, 5), run(2, 600)]}
    result = subprocess.run(["node", "-e", RUN], input=json.dumps([codes, {"github_payload": payload}]),
                            capture_output=True, text=True, check=True)
    rows = json.loads(result.stdout)
    assert [(row["metric"], row["run_id"], row["event"], row["conclusion"], row["value"]) for row in rows] == [
        ("github_actions_run_duration_seconds", 1, "schedule", "failure", 120)]
    assert "'github_actions_run_duration_seconds'" in published


def test_the_runs_of_private_repositories_are_read_from_the_list_of_runs():
    conf = render("jobs/github_actions.yml.j2", cribl_stream_github_actions_owners=["An-Org"],
                  cribl_stream_github_actions_graphql_url="https://api.example.invalid/graphql",
                  cribl_stream_github_actions_agent_proxy_url="http://proxy.example.invalid",
                  )["github_actions_private_an_org"]["collector"]["conf"]
    assert "repo.private" in conf["discovery"]["formatResultCode"]
    assert conf["collectUrl"].endswith(
        "/repos/An-Org/${name}/actions/runs?event=schedule&status=completed&per_page=20`")
    assert conf["collectMethod"] == "get" and "collectBody" not in conf


def test_the_reason_has_its_own_schedule_and_goes_to_the_log_only():
    jobs = render("jobs/github_actions.yml.j2", cribl_stream_github_actions_owners=["An-Org"],
                  cribl_stream_github_actions_graphql_url="https://api.example.invalid/graphql",
                  cribl_stream_github_actions_agent_proxy_url="http://proxy.example.invalid")
    cut = jobs["github_actions_cut_an_org"]
    body = json.loads(cut["collector"]["conf"]["collectBody"][1:-1].replace("\\\\", "\\"))
    assert "annotations" in body["query"]
    assert "annotations" not in jobs["github_actions_an_org"]["collector"]["conf"]["collectBody"]
    assert cut["schedule"]["cronSchedule"] != jobs["github_actions_an_org"]["schedule"]["cronSchedule"]
    assert [output["output"] for output in cut["input"]["connections"]] == ["splunk_hec_github_actions"]
