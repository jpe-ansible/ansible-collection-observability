"""Replay real reconciliation tasks against in-memory responses, without a listener."""

import json
import multiprocessing
from multiprocessing.connection import wait
from unittest.mock import patch
from urllib.parse import urlsplit

import pytest


def _execute(playbook, worker):
    from ansible.cli.playbook import PlaybookCLI
    from ansible.plugins.action import ActionBase

    def request(action, module_name, module_args, **kwargs):
        assert module_name.rsplit(".", 1)[-1] == "uri"
        worker.send((json.loads(json.dumps(module_args)), bool(action._task.no_log)))
        status, body = worker.recv()
        accepted = action._task.args.get("status_code", 200)
        return {"status": status, "json": body,
                "failed": status not in (accepted if isinstance(accepted, list) else [accepted])}

    with patch.object(ActionBase, "_execute_module", request):
        cli = PlaybookCLI(["ansible-playbook", str(playbook), "-i", "localhost,", "-c", "local"])
        raise SystemExit(cli.run())


@pytest.fixture
def replay():
    def run(playbook, respond):
        # Ansible forks a worker for each task. Keep the API state in pytest.
        context = multiprocessing.get_context("spawn")
        parent, worker = context.Pipe()
        process = context.Process(target=_execute, args=(playbook, worker))
        process.start()
        try:
            while True:
                ready = wait([parent, process.sentinel], timeout=90)
                assert ready, "reconciliation timed out"
                if process.sentinel in ready:
                    process.join()
                    return process.exitcode
                args, protected = parent.recv()
                assert protected and args["force_basic_auth"]
                assert (args["url_username"], args["url_password"]) == ("fixture-public", "fixture-secret")
                url = urlsplit(args["url"])
                assert url.netloc == "127.0.0.1:31847"
                path = url.path + ("?" + url.query if url.query else "")
                parent.send(respond(args.get("method", "GET"), path, args.get("body")))
        finally:
            if process.is_alive():
                process.terminate()
                process.join()
            parent.close()
            worker.close()

    return run
