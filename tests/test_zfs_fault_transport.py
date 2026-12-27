"""Run the ZED dispatch, notification and journal poller templates using local commands."""

import os
import subprocess
from pathlib import Path

from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar, trust_as_template
import pytest
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/zfs_fault_alert"
DEFAULTS = yaml.safe_load((ROLE / "defaults/main.yml").read_text(encoding="utf-8"))
TOPIC = "https://example.invalid/topic"


@pytest.fixture
def dispatch(tmp_path):
    variables = {**DEFAULTS, "ansible_managed": "fixture", "zfs_fault_alert_ntfy_url": TOPIC, "zfs_fault_alert_pool": "tank"}
    templar = Templar(loader=DataLoader(), variables=variables)
    for template in (ROLE / "templates").glob("*.sh.j2"):
        body = templar.template(trust_as_template(template.read_text(encoding="utf-8")))
        body = body.replace("/usr/local/bin/zfs-fault-alert.sh", '"$PWD/zfs-fault-alert.sh"')
        body = body.replace("/etc/zfs-fault-alert/", "./").replace("/var/lib/zfs-fault-alert/", "./")
        assert "/zfs-fault-alert/" not in body
        path = tmp_path / template.stem
        path.write_text(body, encoding="utf-8")
        path.chmod(0o700)
    commands = {
        "logger": "exit 0",
        "hostname": "echo fixture",
        "curl": """[[ "$*" == *"-H @-"* && "$*" != *"Bearer"* ]] || exit 2
printf '%s\\n' "$@" >> calls
cat >> calls
if [[ "$*" == *"%{http_code}"* ]]; then printf %s "$HTTP_CODE"; fi
exit "$CURL_EXIT" """,
        "journalctl": """printf '%s\\n' "$@" > query
printf '%s\\n' "$JOURNAL"
exit "$JOURNAL_EXIT" """,
    }
    for name, body in commands.items():
        path = tmp_path / name
        path.write_text("#!/usr/bin/env bash\n" + body + "\n", encoding="utf-8")
        path.chmod(0o700)

    def invoke(script, *args, **settings):
        return subprocess.run(
            [str(tmp_path / f"zfs-{script}.sh"), *args], cwd=tmp_path, capture_output=True, text=True,
            env={"PATH": f"{tmp_path}:{os.environ['PATH']}", "HTTP_CODE": "200", "CURL_EXIT": "0", "JOURNAL_EXIT": "0", **settings},
            check=False, timeout=30,
        )

    return invoke


@pytest.mark.parametrize("authenticated", [False, True])
def test_publish_uses_only_the_topic_and_optional_bearer_header(dispatch, tmp_path, authenticated):
    if authenticated:
        (tmp_path / "ntfy-token").write_text("fixture", encoding="utf-8")
    result = dispatch("fault-alert", "checksum error", "pool=tank")
    assert result.returncode == 0
    calls = (tmp_path / "calls").read_text(encoding="utf-8")
    assert TOPIC in calls and "Priority: high" in calls and "Tags: zfs" in calls
    assert "api/v1/tickets" not in calls and "Token token=" not in calls
    if authenticated:
        assert "Authorization: Bearer fixture" in calls
    else:
        assert "Authorization" not in calls


@pytest.mark.parametrize("code,status", [("200", "0"), ("503", "0"), ("200", "7")])
def test_self_check_requires_healthy_response_without_publishing(dispatch, tmp_path, code, status):
    result = dispatch("fault-alert", "--self-check", HTTP_CODE=code, CURL_EXIT=status)
    calls = (tmp_path / "calls").read_text(encoding="utf-8")
    assert "https://example.invalid/v1/health" in calls
    assert "POST" not in calls and TOPIC not in calls
    assert (result.returncode == 0) == (code == "200" and status == "0")


@pytest.mark.parametrize("pool,event,delay,notify", [
    ("", "checksum", "", False),
    ("other", "checksum", "", False),
    ("tank", "checksum", "", True),
    ("tank", "other", "", False),
    ("tank", "delay", "invalid", False),
    ("tank", "delay", "29999999999", False),
    ("tank", "delay", "30000000000", True),
])
def test_watcher_filters_events_before_delivery(dispatch, tmp_path, pool, event, delay, notify):
    result = dispatch("fault-watch", ZEVENT_POOL=pool, ZEVENT_SUBCLASS=event, ZEVENT_ZIO_DELAY=delay)
    assert result.returncode == 0
    assert (tmp_path / "calls").exists() == notify


def test_failed_publish_retries_the_same_journal_window(dispatch, tmp_path):
    cursor = tmp_path / "missed-events.cursor"
    cursor.write_text("start\n", encoding="utf-8")
    journal = "Missed events\nMissed events\n-- cursor: end"
    assert dispatch("fault-alert", "checksum error", CURL_EXIT="7").returncode != 0
    for status in ["7", "0"]:
        result = dispatch("missed-events-check", JOURNAL=journal, CURL_EXIT=status)
        assert (result.returncode == 0) == (status == "0")
        assert "--after-cursor=start" in (tmp_path / "query").read_text(encoding="utf-8")
        assert cursor.read_text(encoding="utf-8").strip() == ("start" if status == "7" else "end")
    assert (tmp_path / "calls").read_text(encoding="utf-8").count("count=2") == 2


@pytest.mark.parametrize("journal,status,success", [("-- cursor: end", "0", True), ("", "0", False), ("-- cursor: end", "1", False)])
def test_poll_only_advances_after_a_complete_read(dispatch, tmp_path, journal, status, success):
    cursor = tmp_path / "missed-events.cursor"
    cursor.write_text("start\n", encoding="utf-8")
    result = dispatch("missed-events-check", JOURNAL=journal, JOURNAL_EXIT=status)
    assert (result.returncode == 0) == success
    assert cursor.read_text(encoding="utf-8").strip() == ("end" if success else "start")
    assert not (tmp_path / "calls").exists()


def test_token_is_private_and_removed_on_opt_out():
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text(encoding="utf-8"))
    install, disarm = [task["block"] for task in tasks if "block" in task]
    token = next(task for task in install if "ansible.builtin.copy" in task)
    dest = token["ansible.builtin.copy"]
    assert dest["mode"] == "0600" and dest["owner"] == dest["group"] == "root"
    assert token["no_log"] and not token["diff"]
    files = [task["ansible.builtin.file"] for task in install if "ansible.builtin.file" in task]
    directory = next(item for item in files if item["path"] == str(Path(dest["dest"]).parent))
    assert directory["mode"] == "0700" and directory["owner"] == "root"
    assert any(item["path"] == dest["dest"] and item["state"] == "absent" for item in files)
    assert directory["path"] in disarm[0]["loop"] and disarm[0]["ansible.builtin.file"]["state"] == "absent"


@pytest.mark.parametrize("output,success", [("-- cursor: current", True), ("", False)])
def test_initial_seed_requires_a_cursor_without_replaying_history(tmp_path, output, success):
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text(encoding="utf-8"))
    seed = next(task["ansible.builtin.shell"] for block in tasks for task in block.get("block", []) if "ansible.builtin.shell" in task)
    cursor = tmp_path / "missed-events.cursor"
    assert seed["creates"] == "/var/lib/zfs-fault-alert/missed-events.cursor"
    cmd = seed["cmd"].replace(seed["creates"], '"$PWD/missed-events.cursor"')
    assert "/var/lib/" not in cmd
    journal = tmp_path / "journalctl"
    journal.write_text('#!/usr/bin/env bash\n[[ "$*" == "-u zfs-zed -n0 --show-cursor" ]] || exit 1\necho "$RESULT"\n', encoding="utf-8")
    journal.chmod(0o700)
    result = subprocess.run(
        ["bash", "-c", cmd], cwd=tmp_path, check=False, timeout=30,
        env={"PATH": f"{tmp_path}:{os.environ['PATH']}", "RESULT": output},
    )
    assert (result.returncode == 0) == success
    assert cursor.exists() == success
    if success:
        assert cursor.read_text(encoding="utf-8").strip() == "current"
