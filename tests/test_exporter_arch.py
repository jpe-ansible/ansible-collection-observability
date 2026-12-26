"""The argument check of a role runs in every tagged run, also before facts are gathered."""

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
