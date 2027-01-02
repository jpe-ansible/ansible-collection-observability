"""Contracts of the backup server exporter role."""

import os
import re
import subprocess

from jinja2 import Environment, StrictUndefined
import pytest
import yaml

from health_probes_check_mode_support import role_file

ROLE = "roles/pbs_exporter/"


def test_image_is_pinned_by_tag_and_digest():
    defaults = yaml.safe_load(role_file(ROLE + "defaults/main.yml").read_text(encoding="utf-8"))
    assert re.fullmatch(r"\S+:v[\d.]+@sha256:[0-9a-f]{64}", defaults["pbs_exporter_image"].strip())


def test_environment_fixes_the_endpoint_and_splits_the_token_identity():
    template = role_file(ROLE + "templates/exporter.env.j2").read_text(encoding="utf-8")
    env = Environment(undefined=StrictUndefined, trim_blocks=True).from_string(template).render(
        pbs_exporter_endpoint="https://backup.example.com:8007",
        pbs_exporter_token_id="audit@pbs!metrics",
        pbs_exporter_token_secret="s3cret",
        pbs_exporter_verify_ssl=True,
        pbs_exporter_fingerprint="ab:cd",
        pbs_exporter_port=10019,
    )
    assert env.splitlines() == [
        "PBS_ENDPOINT=https://backup.example.com:8007",
        "PBS_USERNAME=audit@pbs",
        "PBS_API_TOKEN_NAME=metrics",
        "PBS_API_TOKEN=s3cret",
        "PBS_INSECURE=false",
        "SSL_CERT_FILE=/server.pem",
        "PBS_LISTEN_ADDRESS=:10019",
    ]


def test_nothing_deploys_without_a_token_and_an_endpoint():
    tasks = yaml.safe_load(role_file(ROLE + "tasks/main.yml").read_text(encoding="utf-8"))
    deploy = next(task for task in tasks if "block" in task)
    assert deploy["when"] == "pbs_exporter_token_present"
    assert deploy["block"][0]["ansible.builtin.assert"]["that"] == [
        "pbs_exporter_endpoint | default('', true) | trim | length > 0"]


@pytest.mark.parametrize(("published", "trusted"), [("ab:cd", True), ("ab:ce", False)])
def test_only_the_certificate_with_the_published_fingerprint_is_trusted(tmp_path, published, trusted):
    tasks = yaml.safe_load(role_file(ROLE + "tasks/main.yml").read_text(encoding="utf-8"))
    deploy = next(task for task in tasks if "block" in task)
    trust = next(task for task in deploy["block"] if "block" in task)
    store = trust["block"][-1]
    for key in ("owner", "group"):
        del store["ansible.builtin.copy"][key]
    del store["notify"]
    openssl = tmp_path / "openssl"
    openssl.write_text(
        "#!/bin/sh\ncat >/dev/null\nprintf 'sha256 Fingerprint=AB:CD\\nserved certificate\\n'\n", encoding="utf-8")
    openssl.chmod(0o755)
    playbook = tmp_path / "playbook.yml"
    playbook.write_text(yaml.safe_dump([{
        "hosts": "localhost", "connection": "local", "gather_facts": False, "tasks": [trust],
        "environment": {"PATH": f"{tmp_path}:{os.environ['PATH']}"},
        "vars": {"pbs_exporter_endpoint": "https://backup.example.com:8007",
                 "pbs_exporter_data_dir": str(tmp_path), "pbs_exporter_fingerprint": published},
    }]), encoding="utf-8")
    result = subprocess.run(["ansible-playbook", "-i", "localhost,", str(playbook)],
                            capture_output=True, text=True, check=False, timeout=60)
    assert (result.returncode == 0) == trusted, result.stdout
    assert ("does not match pbs_exporter_fingerprint" in result.stdout + result.stderr) != trusted
    certificate = tmp_path / "server.pem"
    assert (certificate.read_text(encoding="utf-8") if certificate.exists() else None) == (
        "served certificate\n" if trusted else None)
