"""The argument check of a role runs in every tagged run, also before facts are gathered."""

import shutil
import subprocess
from pathlib import Path

import jinja2
import pytest
import yaml

ROLES = Path(__file__).resolve().parents[1] / "roles"


@pytest.mark.parametrize("role", ["node_exporter", "unpoller"])
@pytest.mark.parametrize(
    ("facts", "arch"),
    [({}, "amd64"), ({"architecture": "x86_64"}, "amd64"), ({"architecture": "aarch64"}, "arm64")],
)
def test_arch_follows_the_fact_and_renders_without_facts(role, facts, arch):
    defaults = yaml.safe_load((ROLES / role / "defaults/main.yml").read_text(encoding="utf-8"))
    template = jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(defaults[f"{role}_arch"])
    assert template.render(ansible_facts=facts) == arch


@pytest.mark.parametrize(
    ("tag", "has_address", "passes"),
    [("other", False, True), ("node_exporter", True, True), ("node_exporter", False, False)],
)
def test_node_exporter_checks_the_listen_address_only_when_it_runs(tmp_path, tag, has_address, passes):
    tasks = yaml.safe_load((ROLES / "node_exporter/tasks/main.yml").read_text(encoding="utf-8"))
    role = tmp_path / "roles/node_exporter"
    for name in ("defaults", "meta"):
        shutil.copytree(ROLES / "node_exporter" / name, role / name)
    (role / "tasks").mkdir()
    (role / "tasks/main.yml").write_text(yaml.safe_dump(tasks[:1]), encoding="utf-8")
    facts = {"architecture": "x86_64"}
    if has_address:
        facts["default_ipv4"] = {"address": "192.0.2.1"}
    play = {
        "hosts": "localhost",
        "gather_facts": False,
        "vars": {
            "node_exporter_version": "1.0.0",
            "node_exporter_listen_address": "{{ (ansible_facts.default_ipv4 | default({})).address | mandatory('no address') }}",
        },
        "pre_tasks": [{"ansible.builtin.set_fact": {"ansible_facts": facts}, "tags": "node_exporter"}],
        "roles": ["node_exporter"],
    }
    (tmp_path / "play.yml").write_text(yaml.safe_dump([play]), encoding="utf-8")
    run = subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-c", "local", "--tags", tag, "play.yml"],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert (run.returncode == 0) is passes, run.stdout + run.stderr
    assert passes or "no address" in run.stdout + run.stderr
