"""The argument check of a role runs in every tagged run, also before facts are gathered."""

from pathlib import Path

import jinja2
import pytest
import yaml

DEFAULTS = Path(__file__).resolve().parents[1] / "roles/node_exporter/defaults/main.yml"


@pytest.mark.parametrize(
    ("facts", "arch"),
    [({}, "amd64"), ({"architecture": "x86_64"}, "amd64"), ({"architecture": "aarch64"}, "arm64")],
)
def test_arch_follows_the_fact_and_renders_without_facts(facts, arch):
    expression = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8"))["node_exporter_arch"]
    template = jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(expression)
    assert template.render(ansible_facts=facts) == arch
