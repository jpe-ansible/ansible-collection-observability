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
RUN_METRICS = """const [codes, polls] = JSON.parse(require('fs').readFileSync(0));
const now = Date.now;
const rows = [];
for (const poll of polls) {
  Date.now = () => poll.time;
  const event = {_time: poll.time / 1000, github_payload: poll.payload};
  new Function('__e', codes[0])(event);
  for (const part of event.__ghaParts) {
    const one = {_time: event._time, github_payload: part};
    new Function('__e', codes[1])(one);
    for (const metric of one.__ghaRows) {
      const output = {_time: event._time, __ghaMetric: metric};
      new Function('__e', codes[2])(output);
      rows.push(output);
    }
  }
}
Date.now = now;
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


def test_jobs_of_main_and_of_earlier_commits_and_closed_pull_requests_are_counted():
    jobs = render("jobs/github_actions.yml.j2", cribl_stream_github_actions_owners=["An-Org"],
                  cribl_stream_github_actions_graphql_url="https://api.example.invalid/graphql",
                  cribl_stream_github_actions_agent_proxy_url="http://proxy.example.invalid")
    for kind, open_lists in (("", 1), ("cut_", 0)):
        query = jobs[f"github_actions_{kind}an_org"]["collector"]["conf"]["collectBody"]
        assert query.count("states:OPEN") == open_lists and "refs/heads/main" in query and "commits(last:2)" in query

    ended = datetime.now(timezone.utc) - timedelta(minutes=5)

    def commit(number):
        job = {"databaseId": number, "name": "job", "status": "COMPLETED", "conclusion": "SUCCESS",
               "startedAt": (ended - timedelta(minutes=1)).isoformat(), "completedAt": ended.isoformat()}
        return {"oid": f"c{number}", "checkSuites": {"nodes": [{
            "databaseId": number, "status": "COMPLETED", "conclusion": "SUCCESS", "checkRuns": {"nodes": [job]},
            "workflowRun": {"databaseId": number, "runAttempt": 1, "event": "push", "createdAt": ended.isoformat(),
                            "updatedAt": ended.isoformat(), "workflow": {"name": "CI"}}}]}}

    payload = {"data": {"repository": {
        "name": "demo", "owner": {"login": "example"}, "pullRequests": {"nodes": []}, "developRef": None,
        "defaultBranchRef": {"name": "develop", "target": {"history": {"nodes": [commit(1)]}}},
        "mainRef": {"name": "main", "target": {"history": {"nodes": [commit(2)]}}},
        "activePullRequests": {"nodes": [{"commits": {"nodes": [{"commit": commit(3)}, {"commit": commit(4)}]}}]},
    }}}
    functions = render("pipelines/github_actions_metrics/conf.yml.j2")["functions"]
    codes = [f["conf"]["code"] for f in functions if f["id"] == "code"][:2]
    result = subprocess.run(["node", "-e", RUN], input=json.dumps([codes, {"github_payload": payload}]),
                            capture_output=True, text=True, check=True)
    assert sorted(row["job_id"] for row in json.loads(result.stdout)
                  if row["metric"] == "github_actions_job_duration_seconds") == ["1", "2", "3", "4"]


def test_repeated_completed_job_polls_keep_one_completion_sample():
    lookback = 10800
    functions = render("pipelines/github_actions_metrics/conf.yml.j2",
                       cribl_stream_github_actions_lookback_seconds=lookback)["functions"]
    codes = [f["conf"]["code"] for f in functions if f["id"] == "code"]
    duration = next(f for f in functions if f.get("filter") ==
                    "__e.metric === 'github_actions_job_duration_seconds'")
    dimensions = duration["conf"]["dimensions"]
    now = datetime.now(timezone.utc).replace(microsecond=0)
    completed = now - timedelta(minutes=179)
    started = completed - timedelta(seconds=615)
    job = {
        "databaseId": 61501, "name": "cancelled job", "startedAt": started.isoformat(),
        "completedAt": completed.isoformat(), "status": "COMPLETED", "conclusion": "CANCELLED",
    }
    suite = {
        "databaseId": 61502, "status": "COMPLETED", "conclusion": "CANCELLED",
        "createdAt": started.isoformat(),
        "workflowRun": {"databaseId": 61503, "runAttempt": 1, "updatedAt": completed.isoformat(),
                        "workflow": {"name": "CI"}, "event": "pull_request"},
        "checkRuns": {"nodes": [job]},
    }
    payload = {"data": {"repository": {
        "name": "demo", "owner": {"login": "example"}, "pullRequests": {"nodes": []},
        "defaultBranchRef": {"name": "main", "target": {"history": {"nodes": [
            {"oid": "fixture", "checkSuites": {"nodes": [suite]}}
        ]}}},
    }}}
    polls = [{"time": int((now - timedelta(minutes=10 * (17 - index))).timestamp() * 1000),
              "payload": payload} for index in range(18)]
    result = subprocess.run(["node", "-e", RUN_METRICS],
                            input=json.dumps([codes, polls]), capture_output=True, text=True, check=True)
    rows = [row for row in json.loads(result.stdout)
            if row.get("metric") == "github_actions_job_duration_seconds"]
    sample_keys = {
        (tuple((name, row.get(name)) for name in dimensions), row["_time"], row["value"])
        for row in rows
    }
    assert len(rows) == 18
    assert len(sample_keys) == 1
    assert dimensions == ["org", "repo", "workflow", "runner_class", "event", "conclusion", "run_id", "job_id", "job"]
    assert rows[0]["run_id"] == "61503"
    assert rows[0]["job"] == job["name"]
    assert rows[0]["value"] == 615
    assert rows[0]["completed_at"] == completed.isoformat()
    assert rows[0]["_time"] == pytest.approx(completed.timestamp())


def test_completed_jobs_that_never_ran_get_no_duration_sample():
    functions = render("pipelines/github_actions_metrics/conf.yml.j2")["functions"]
    codes = [f["conf"]["code"] for f in functions if f["id"] == "code"]
    completed = datetime.now(timezone.utc).replace(microsecond=0)
    suite = {
        "databaseId": 62, "status": "COMPLETED", "createdAt": completed.isoformat(),
        "workflowRun": {"databaseId": 63, "updatedAt": completed.isoformat(),
                        "workflow": {"name": "CI"}, "event": "pull_request"},
        "checkRuns": {"nodes": [
            {"databaseId": 61, "name": "skipped", "startedAt": None,
             "completedAt": completed.isoformat(), "status": "COMPLETED", "conclusion": "SKIPPED"},
            {"databaseId": 64, "name": "negative elapsed",
             "startedAt": (completed + timedelta(seconds=1)).isoformat(),
             "completedAt": completed.isoformat(), "status": "COMPLETED", "conclusion": "CANCELLED"},
        ]},
    }
    payload = {"data": {"repository": {
        "name": "demo", "owner": {"login": "example"}, "pullRequests": {"nodes": []},
        "defaultBranchRef": {"name": "main", "target": {"history": {"nodes": [
            {"oid": "fixture", "checkSuites": {"nodes": [suite]}}
        ]}}},
    }}}
    poll = {"time": int(completed.timestamp() * 1000), "payload": payload}
    result = subprocess.run(["node", "-e", RUN_METRICS],
                            input=json.dumps([codes, [poll]]), capture_output=True, text=True, check=True)
    rows = [row for row in json.loads(result.stdout)
            if row.get("metric") == "github_actions_job_duration_seconds"]
    assert rows == []
