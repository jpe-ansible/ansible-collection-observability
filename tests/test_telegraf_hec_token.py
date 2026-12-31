"""The HEC token reaches Telegraf by its environment, not by its world-readable configuration."""

import json
from pathlib import Path

import jinja2
import pytest
import yaml


ROLES = Path(__file__).resolve().parents[1] / "roles"
TOKEN = "fixture-hec-token"


def _render(role, template, token):
    env = jinja2.Environment(undefined=jinja2.ChainableUndefined, trim_blocks=True)
    env.filters.update(bool=bool, to_json=json.dumps)
    defaults = yaml.safe_load((ROLES / role / "defaults/main.yml").read_text(encoding="utf-8"))
    source = (ROLES / role / "templates" / template).read_text(encoding="utf-8")
    return env.from_string(source).render(**{**defaults, f"{role}_hec_token": token})


@pytest.mark.parametrize("role", ["netmon", "unifi_metrics"])
def test_token_is_only_in_the_environment_of_the_container(role):
    config = _render(role, "telegraf.conf.j2", TOKEN)
    assert TOKEN not in config
    assert 'Authorization = "Splunk ${HEC_TOKEN}"' in config
    services = yaml.safe_load(_render(role, "docker-compose.yml.j2", TOKEN))["services"]
    assert services["telegraf"]["environment"] == {"HEC_TOKEN": TOKEN}
    [compose] = [
        task["ansible.builtin.template"]
        for task in yaml.safe_load((ROLES / role / "tasks/main.yml").read_text(encoding="utf-8"))
        if task.get("ansible.builtin.template", {}).get("src") == "docker-compose.yml.j2"
    ]
    assert compose["mode"] == "0600"


@pytest.mark.parametrize("role", ["netmon", "unifi_metrics"])
def test_no_token_sends_no_authorization(role):
    assert "Authorization" not in _render(role, "telegraf.conf.j2", "")
    services = yaml.safe_load(_render(role, "docker-compose.yml.j2", ""))["services"]
    assert "environment" not in services["telegraf"]
