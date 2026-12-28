"""Run native reconciliation against stateful public API fixtures."""

import base64
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[2]
ROLE = ROOT / "roles/langfuse_docker"


@pytest.mark.parametrize("scenario", [
    "create", "changed", "chat", "pagination", "duplicate", "missing-prompt", "defaults", "transient",
    "api-error", "write-error", "invalid-sampling", "invalid-price", "unknown-variable", "disabled",
])
def test_native_reconciliation(tmp_path, scenario, replay):
    model = "fixture-model"
    resources = {"datasets": {}, "models": [], "evaluators": [], "evaluation-rules": []}
    requests = []
    prompt = "Fixture {{input}} {{output}}"
    if scenario == "unknown-variable":
        prompt = "Fixture {{unsupported}}"
    cursor = base64.urlsafe_b64encode(json.dumps({
        "v": 1, "lastCreatedAt": "2026-01-01T00:00:00Z", "lastId": "fixture-page",
    }).encode()).decode().rstrip("=")

    def respond(method, path, body):
        requests.append((method, path, body))
        if method == "GET":
            query = parse_qs(urlsplit(path).query, keep_blank_values=True)
            path = urlsplit(path).path
            if scenario == "transient" and len(requests) == 1:
                return (503, {"message": "fixture-starting"})
            elif scenario == "api-error":
                return (500, {"message": "fixture-error"})
            elif "/v2/prompts/" in path:
                assert path.endswith("/judge-fixture")
                assert query["label"] == ["production"]
                return (404 if scenario == "missing-prompt" else 200, {
                    "type": "chat" if scenario == "chat" else "text",
                    "prompt": [{"role": "user", "content": prompt}] if scenario == "chat" else prompt,
                    "version": 1,
                })
            elif "/v2/datasets/" in path:
                name = path.rsplit("/", 1)[-1]
                return (
                    200 if name in resources["datasets"] else 404,
                    resources["datasets"].get(name, {}),
                )
            else:
                key = path.rsplit("/", 1)[-1]
                rows = resources[key]
                if key == "evaluators" and scenario == "duplicate" and rows:
                    rows = rows + rows
                if key == "models":
                    page = int(query["page"][0])
                    return (
                        200,
                        {
                            "data": rows if page == 2 or scenario != "pagination" else [],
                            "meta": {"totalPages": 2 if scenario == "pagination" else 1},
                        },
                    )
                else:
                    if "cursor" in query and query["cursor"] != [cursor]:
                        return (400, {"message": "Invalid cursor format"})
                    more = scenario == "pagination" and "cursor" not in query
                    return (
                        200,
                        {"data": [] if more else rows, "meta": {"cursor": cursor} if more else {}},
                    )

        if scenario == "write-error":
            return (500, {"message": "fixture-write-error"})
        key = path.rsplit("/", 1)[-1] if method == "POST" else path.split("/")[-2]
        if key == "evaluators" and any(
            "jsonPath" in mapping and not isinstance(mapping["jsonPath"], str)
            for mapping in body["variableMapping"]
        ):
            return (400, {"message": "jsonPath must be omitted or a string"})
        if key == "datasets":
            resources[key][body["name"]] = body
            return (200, body)
        row = {**body, "id": f"fixture-{key}"}
        if key == "models":
            row.update(isLangfuseManaged=False, createdAt=body["startDate"])
        if method == "PATCH":
            resources[key][:] = [row]
        else:
            resources[key].append(row)
        return (201 if key == "evaluators" and method == "POST" else 200, row)

    variables = {
        "role_path": str(ROLE),
        "langfuse_docker_public_api_url": "http://127.0.0.1:31847/api/public",
        "langfuse_docker_init_public_key": "fixture-public",
        "langfuse_docker_init_secret_key": "fixture-secret",
        "langfuse_docker_native_evaluation_enabled": scenario != "disabled",
        "langfuse_docker_stage0_dataset_name": "fixture-stage0",
        "langfuse_docker_model_registry": [
            {"client_model_id": name, "tier": "local"} for name in [model, "fixture-second"]
        ],
        "langfuse_docker_local_tiers": ["local"],
        "langfuse_docker_datasets": [{"name": "fixture-dataset"}],
        "langfuse_docker_model_prices": [{
            "model_pattern": "^fixture-local$",
            "unit": "TOKENS",
            "input_price": -1 if scenario == "invalid-price" else 0,
            "output_price": 0,
        }],
        "langfuse_docker_evaluators": [{
            "name": "fixture-judge",
            "prompt_name": "judge-fixture",
            "model": model,
            "target": {"agent": "fixture", "tier": 2},
        }],
    }
    if scenario == "invalid-sampling":
        variables["langfuse_docker_evaluators"][0]["sampling_rate"] = 2
    if scenario == "defaults":
        del variables["langfuse_docker_datasets"]
        del variables["langfuse_docker_model_prices"]
        del variables["langfuse_docker_evaluators"]
        variables["langfuse_docker_local_unit_price"] = 0.25
    entry = next(task for task in yaml.safe_load((ROLE / "tasks/main.yml").read_text())
                 if task.get("ansible.builtin.include_tasks") == "reconcile-native-evaluation.yml")
    entry["ansible.builtin.include_tasks"] = str(ROLE / "tasks/reconcile-native-evaluation.yml")
    playbook = tmp_path / "native.yml"
    playbook.write_text(yaml.safe_dump([{
        "name": "Replay native public APIs", "hosts": "localhost", "gather_facts": False,
        "vars": variables,
        "tasks": [{"name": "Load production defaults", "ansible.builtin.include_vars": {
            "dir": str(ROLE / "defaults/main")}},
            {"name": "Select fixture inputs", "ansible.builtin.set_fact": variables}, entry],
    }], sort_keys=False))

    result = replay(playbook, respond)
    errors = {"api-error", "write-error", "invalid-price", "invalid-sampling",
              "unknown-variable", "missing-prompt"}
    assert (result != 0) == (scenario in errors)
    if scenario in errors:
        assert resources["evaluators"] == []
        return
    if scenario == "disabled":
        assert requests == []
        return
    writes = [(method, path, body) for method, path, body in requests if method != "GET"]
    if scenario == "defaults":
        assert len(resources["models"]) > 1
        assert all(row["inputPrice"] == row["outputPrice"] == 0.25 for row in resources["models"])
        assert resources["evaluators"] == []
        stage0 = yaml.safe_load(
            (ROLE / "tasks/reconcile-stage0-trace-datasets.yml").read_text()
        )
        second = yaml.safe_load(playbook.read_text())
        second[0]["vars"].update({
            "ansible_facts": {"lo": {"ipv4": {"address": "127.0.0.1"}}},
            "langfuse_docker_web_port": 31847,
        })
        second[0]["tasks"].extend(stage0[:-1])
        playbook.write_text(yaml.safe_dump(second, sort_keys=False))
        requests.clear()
        result = replay(playbook, respond)
        assert result == 0
        assert all(method == "GET" for method, dummy_path, dummy_body in requests)
        return
    assert len(writes) == 4
    judge = resources["evaluators"][0]
    assert judge["type"] == "llm_as_judge"
    assert judge["prompt"] == [{"role": "user", "content": prompt}]
    assert judge["modelConfig"] == {"provider": "litellm-router", "model": model}
    assert judge["outputDefinition"] == {"dataType": "NUMERIC", "minValue": 0, "maxValue": 1}
    assert judge["variableMapping"] == [
        {"variable": name, "source": name} for name in ("input", "output")]
    rule = resources["evaluation-rules"][0]
    assert rule["sampling"] == 0.1
    assert rule["enabled"] is True
    assert rule["filter"] == [{"type": "arrayOptions", "column": "tags",
                               "operator": "all of", "value": ["agent:fixture", "tier:2"]}]
    assert rule["evaluatorAssignments"] == [{"evaluatorId": judge["id"], "variableMapping": None}]
    requests.clear()
    if scenario == "changed":
        resources["models"][0]["inputPrice"] = 1
        resources["evaluators"][0]["modelConfig"]["model"] = "fixture-old"
        resources["evaluation-rules"][0]["sampling"] = 1
    result = replay(playbook, respond)
    assert (result != 0) == (scenario == "duplicate")
    writes = [(method, path) for method, path, dummy_body in requests if method != "GET"]
    assert writes == ([
        ("POST", "/api/public/models"),
        ("PATCH", "/api/public/v2/evaluators/fixture-evaluators"),
        ("PATCH", "/api/public/v2/evaluation-rules/fixture-evaluation-rules"),
    ] if scenario == "changed" else [])
    if scenario == "changed":
        requests.clear()
        result = replay(playbook, respond)
        assert result == 0
        assert all(method == "GET" for method, dummy_path, dummy_body in requests)
