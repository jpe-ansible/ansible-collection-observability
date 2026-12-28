"""Replay the production reconciler against local API response fixtures."""

import copy
import json
from pathlib import Path

import pytest
import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]
ROLE = REPO_ROOT / "roles/langfuse_docker"
CAPTURE = Path(__file__).parent / "fixtures/api-response-shapes.json"


@pytest.mark.parametrize(
    "scenario",
    [
        "disabled", "absent", "unchanged", "source-drift", "item-drift",
        "duplicate-evaluator", "evaluator-drift",
        "dataset-error", "items-error", "evaluators-error",
    ],
)
def test_stage0_reconciliation(tmp_path, scenario, replay):
    defaults: dict = {}
    for path in sorted((ROLE / "defaults/main").glob("*.yml")):
        defaults.update(yaml.safe_load(path.read_text()))
    bundle = json.loads((ROLE / "files/datasets/typed-decisions-stage0.json").read_text())
    source = (ROLE / "files/evaluators/typed-decisions.ts").read_text().rstrip()
    captured = json.loads(CAPTURE.read_text())
    name = "fixture-stage0"
    dataset = {"name": name, "metadata": {
        "source_revision": bundle["revision"], "source_config": bundle["config"],
        "source_split": bundle["split"], "source_length": bundle["length"],
        "source_data_sha256": defaults["langfuse_docker_stage0_dataset_sha256"],
    }}
    items = [{
        "id": "typed-decisions-stage0-" + item["row"]["id"],
        "input": {"state": json.loads(item["row"]["state"]),
                  "questions": json.loads(item["row"]["questions"])},
        "expectedOutput": json.loads(item["row"]["gold"]),
    } for item in bundle["rows"]]
    evaluator = {"id": "fixture-evaluator", "name": defaults["langfuse_docker_stage0_evaluator_name"],
                 "sourceCode": source}
    if scenario == "source-drift":
        dataset["metadata"]["source_revision"] = "fixture-different-revision"
    if scenario == "item-drift":
        items[0]["expectedOutput"] = {"fixture": "different-answer"}
    if scenario == "evaluator-drift":
        evaluator["sourceCode"] = "fixture-previous-source"
    requests = []

    def respond(method, path, body):
        requests.append((method, path, body))
        if method == "GET":
            if path.startswith("/api/public/v2/datasets/"):
                key, body = "dataset", dataset
            elif path.startswith("/api/public/dataset-items?"):
                key, body = "dataset_items", {"data": [] if scenario == "absent" else items}
            elif path.startswith("/api/public/v2/evaluators?"):
                rows = [] if scenario == "absent" else [evaluator]
                if scenario == "duplicate-evaluator":
                    rows = rows + [copy.deepcopy(evaluator)]
                key, body = "evaluators", {"data": rows}
            else:
                return (404, {"message": "fixture-unexpected-path"})
            failure = {"dataset-error": "dataset", "items-error": "dataset_items",
                       "evaluators-error": "evaluators"}.get(scenario)
            if key == failure:
                return (captured[key]["status"], captured[key]["body"])
            elif key == "dataset" and scenario == "absent":
                return (404, {"message": "fixture-dataset-absent"})
            else:
                return (200, body)

        return (201 if path == "/api/public/v2/evaluators" else 200, body)

    variables = {
        "role_path": str(ROLE), "langfuse_docker_web_port": 31847,
        "langfuse_docker_stage0_dataset_name": "fixture-stage0",
        "langfuse_docker_init_public_key": "fixture-public",
        "langfuse_docker_init_secret_key": "fixture-secret",
    }
    if scenario != "disabled":
        variables["langfuse_docker_stage0_eval_reconcile_enabled"] = True
    reconcile = next(task for task in yaml.safe_load((ROLE / "tasks/main.yml").read_text())
                     if task.get("ansible.builtin.include_tasks") == "reconcile-stage0-evaluation.yml")
    reconcile["ansible.builtin.include_tasks"] = str(ROLE / "tasks/reconcile-stage0-evaluation.yml")
    playbook = tmp_path / "reconcile.yml"
    playbook.write_text(yaml.safe_dump([{
        "name": "Replay Stage 0 reconciliation", "hosts": "localhost", "gather_facts": False,
        "vars": variables,
        "tasks": [
            {"name": "Load production defaults", "ansible.builtin.include_vars": {
                "dir": str(ROLE / "defaults/main")}},
            {"name": "Select the local fixture endpoint", "ansible.builtin.set_fact": {
                key: value for key, value in variables.items() if key != "role_path"}},
            reconcile,
        ],
    }], sort_keys=False))
    result = replay(playbook, respond)
    fails = scenario in {"source-drift", "item-drift", "duplicate-evaluator",
                         "dataset-error", "items-error", "evaluators-error"}
    assert (result != 0) == fails
    writes = [(method, path, body) for method, path, body in requests if method != "GET"]
    if scenario == "absent":
        # One dataset create, one item create per bundle row, one evaluator create.
        assert len(writes) == len(items) + 2
        assert writes[0][1:] == ("/api/public/v2/datasets", {
            **dataset, "description": "Pinned 20-row typed decisions evaluation subset.",
            "metadata": {**dataset["metadata"], "source": "LocalLLaMA/typed-decisions"},
        })
        assert [body["id"] for dummy_method, path, body in writes if path == "/api/public/dataset-items"] == [
            item["id"] for item in items
        ]
        for (dummy_method, dummy_path, body), item in zip(writes[1:-1], items, strict=True):
            assert body["datasetName"] == name
            assert body["input"] == item["input"]
            assert body["expectedOutput"] == item["expectedOutput"]
        assert writes[-1][2]["sourceCode"] == source
    elif scenario == "evaluator-drift":
        assert writes == [("PATCH", "/api/public/v2/evaluators/fixture-evaluator", {
            "type": "code", "sourceCodeLanguage": "TYPESCRIPT", "sourceCode": source,
        })]
    else:
        assert writes == []
    if scenario == "disabled":
        assert requests == []
