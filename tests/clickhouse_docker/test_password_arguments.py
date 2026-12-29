"""Every ClickHouse client call gets its passwords by environment or input, not by argument."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
ROLE = REPO / "roles/clickhouse_docker"
ADMIN = "admin-password-marker"
USERS = {
    "clickhouse_docker_cribl_password": "cribl-password-marker",
    "clickhouse_docker_agent_reader_password": "agent-password-marker",
    "clickhouse_docker_wall_reader_password": "wall-password-marker",
}
DOCKER = """#!{python}
import json, os, sys
stdin = "" if "--query" in sys.argv else sys.stdin.read()
with open(os.environ["CALLS"], "a") as calls:
    calls.write(json.dumps([sys.argv, os.environ.get("CLICKHOUSE_PASSWORD"), stdin]) + "\\n")
print(0)
"""


def _calls_client(task):
    return "clickhouse-client" in str(task.get("ansible.builtin.command")) or "wall_feed" in str(task)


def test_client_calls_carry_no_password_argument(tmp_path):
    role = tmp_path / "roles/clickhouse_docker"
    shutil.copytree(ROLE, role, ignore=shutil.ignore_patterns("meta"))
    main = role / "tasks/main.yml"
    tasks = [task for task in yaml.safe_load(main.read_text()) if _calls_client(task)]
    assert len(tasks) == 4
    main.write_text(yaml.safe_dump(tasks))

    # ansible.utils is not installed where these tests run; test_wall_feed.py covers this check.
    wall = role / "tasks/wall_feed.yml"
    wall.write_text(wall.read_text().replace("clickhouse_docker_wall_gateway_cidr is ansible.utils.ipv4", "true"))

    docker = tmp_path / "bin/docker"
    docker.parent.mkdir()
    docker.write_text(DOCKER.format(python=sys.executable))
    docker.chmod(0o755)
    calls = tmp_path / "calls"
    playbook = tmp_path / "playbook.yml"
    playbook.write_text(yaml.safe_dump([{
        "hosts": "localhost",
        "connection": "local",
        "gather_facts": False,
        "environment": {"PATH": f"{docker.parent}{os.pathsep}{os.environ['PATH']}", "CALLS": str(calls)},
        "vars": {
            "ansible_python_interpreter": sys.executable,
            "clickhouse_docker_app_password": ADMIN,
            "clickhouse_docker_readonly_credentials": {"reader": "reader-password-marker"},
            "clickhouse_docker_agent_reader_cidr": "192.0.2.0/24",
            "clickhouse_docker_wall_gateway_cidr": "192.0.2.0/24",
            **USERS,
        },
        "roles": ["clickhouse_docker"],
    }]))
    result = subprocess.run(
        ["ansible-playbook", "-i", "localhost,", str(playbook)],
        cwd=tmp_path, capture_output=True, text=True, check=False, timeout=60,
        env={**os.environ, "ANSIBLE_ROLES_PATH": str(tmp_path / "roles")},
    )
    assert result.returncode == 0, result.stdout + result.stderr

    seen = [json.loads(line) for line in calls.read_text().splitlines()]
    arguments, passwords, inputs = zip(*seen, strict=True)
    assert "password-marker" not in str(arguments)
    assert set(passwords) == {ADMIN}
    statements = " ".join(inputs)
    for password in ("reader-password-marker", *USERS.values()):
        assert statements.count(f"BY '{password}'") == 2
