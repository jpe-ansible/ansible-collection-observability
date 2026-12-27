"""Exercise the role's split and tag filters with synthetic root observations."""

from pathlib import Path

import yaml


ROLE = Path(__file__).resolve().parents[2] / "roles/langfuse_docker"


def test_trace_split_is_stable_and_excludes_unrelated_observations(tmp_path, replay):
    writes = []
    observations = [
        {"traceId": f"trace-{index}", "metadata": {"attributes": {
            "requester_metadata.dataset": "fixture" if index != 2 else "unrelated",
            "requester_metadata.run_id": "run" if index != 3 else "",
        }}}
        for index in range(4)
    ]

    def respond(method, path, body):
        if method == "GET":
            assert path.startswith("/api/public/v2/observations?")
            return 200, {"data": observations, "meta": {}}
        assert (method, path) == ("POST", "/api/public/dataset-items")
        writes.append((body["sourceTraceId"], body["datasetName"], body["id"]))
        return 200, body

    page = {"ansible.builtin.include_tasks": str(ROLE / "tasks/reconcile-stage0-trace-page.yml")}
    play = tmp_path / "traces.yml"
    play.write_text(yaml.safe_dump([{
        "hosts": "localhost", "gather_facts": False,
        "vars": {
            "ansible_facts": {"lo": {"ipv4": {"address": "127.0.0.1"}}},
            "langfuse_docker_web_port": 31847,
            "langfuse_docker_init_public_key": "fixture-public",
            "langfuse_docker_init_secret_key": "fixture-secret",
            "langfuse_docker_stage0_dataset_name": "fixture",
            "langfuse_docker_stage0_trace_cursor": "",
            "langfuse_docker_stage0_trace_to_start_time": "2026-01-01T00:00:00Z",
        },
        "tasks": [
            {"ansible.builtin.include_vars": {"dir": str(ROLE / "defaults/main")}}, page, page,
        ],
    }]))
    assert replay(play, respond) == 0
    assert writes == [
        ("trace-0", "fixture-train", "agent-trace-train-trace-0"),
        ("trace-1", "fixture-holdout", "agent-trace-holdout-trace-1"),
    ] * 2
