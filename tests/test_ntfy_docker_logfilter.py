"""The ntfy-to-slack unit logs each line at once, and of an address only its scheme and host name."""

import os
import select
import shlex
import shutil
import signal
import subprocess
from pathlib import Path

import jinja2

ROLE = Path(__file__).resolve().parent.parent / "roles" / "ntfy_docker"
FAILED = r'level=ERROR msg="error processing message" err="Post \"https://hooks.example.test%s\": dial tcp: no such host"'
SENT = 'level=INFO msg="sending message to Slack" title="Disk alert"'


def start(tmp_path, program):
    """Run the command of the rendered unit with `program` in place of ntfy-to-slack."""
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.filters["comment"] = str
    unit = env.from_string((ROLE / "templates/ntfy-to-slack@.service.j2").read_text(encoding="utf-8")).render(
        ansible_managed="", ntfy_docker_to_slack_env_dir="", ntfy_docker_to_slack_install_dir=tmp_path
    )
    (tmp_path / "ntfy-to-slack").write_text(f"#!/bin/bash\n{program}\n", encoding="utf-8")
    shutil.copy(ROLE / "files/ntfy-to-slack-logfilter.sh", tmp_path / "ntfy-to-slack-logfilter")
    for name in ("ntfy-to-slack", "ntfy-to-slack-logfilter"):
        (tmp_path / name).chmod(0o755)
    command = shlex.split(unit.split("\nExecStart=")[1].splitlines()[0])
    return subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True
    )


def test_a_failed_delivery_is_in_the_log_while_the_program_runs(tmp_path):
    unit = start(tmp_path, f"printf '%s\\n' '{FAILED % '/services/example-path'}' >&2; exec sleep 30")
    try:
        assert unit.stdout and select.select([unit.stdout], [], [], 10)[0], "the line is held back"
        assert unit.stdout.readline() == FAILED % "" + "\n"
    finally:
        os.killpg(unit.pid, signal.SIGKILL)
        unit.communicate()


def test_the_last_line_and_the_exit_code_arrive(tmp_path):
    unit = start(tmp_path, f"printf '%s\\n' '{SENT}' >&2; exit 3")
    assert unit.communicate(timeout=30)[0] == SENT + "\n"
    assert unit.returncode == 3
