"""UniFi pipelines use expressions and Lookup fields Cribl Stream loads.

Cribl's Lookup reads `inFields` and `outFields`. Both pipelines include the
Lookup function only when `cribl_stream_unifi_networks` is non-empty; with an
empty list, vlan falls back to raw `vlan_id` and metrics still flow.

The Eval expressions resolve the documented sample lines to the expected
vlan, action, and direction.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar, trust_as_template

from health_probes_check_mode_support import role_file


PIPELINE_DIR = role_file("roles/cribl_stream/templates/pipelines")
LOOKUP_CSV_TEMPLATE = role_file("roles/cribl_stream/templates/lookups/unifi_vlan_map.csv.j2")

# Real sanitized raw samples from the ticket (interfaces are always brN).
SAMPLE_EGRESS_ACCEPT = (
    "<13>Sep 25 23:18:25 gw gw [LOCAL_CUSTOM1-A-1] DESCR=\"x\" "
    "IN= OUT=br8 MAC= SRC=192.0.2.1 DST=192.0.2.2 PROTO=UDP"
)
SAMPLE_INGRESS_ACCEPT = (
    "<13>Sep 25 23:18:07 gw gw [LAN_CUSTOM1-A-10000] DESCR=\"x\" "
    "IN=br100 OUT=br5 MAC=DOCUMENTATION-EXAMPLE SRC=192.0.2.10 DST=192.0.2.9 "
    "PROTO=TCP SYN"
)
SAMPLE_INGRESS_DENY = (
    "<13>Sep 25 23:18:11 gw gw [LAN_LOCAL-D-1] DESCR=\"x\" "
    "IN=br50 OUT= MAC= SRC=192.0.2.3 DST=192.0.2.4 PROTO=UDP DPT=53"
)


def _render(template_path: Path, cribl_stream_unifi_networks: list) -> str:
    templar = Templar(loader=DataLoader())
    templar.available_variables = {
        "cribl_stream_unifi_networks": cribl_stream_unifi_networks,
    }
    return templar.template(trust_as_template(template_path.read_text(encoding="utf-8")))


# --- 1. Every pipeline uses Eval and Lookup shapes Cribl loads ---


def test_every_pipeline_uses_cribl_eval_and_lookup_shapes():
    paths = sorted(PIPELINE_DIR.glob("*/conf.yml.j2"))
    assert {
        "ipfix_to_metrics",
        "langfuse_experiments_to_metrics",
        "pve_metrics_normalize",
        "unifi_syslog_to_metrics",
    } <= {path.parent.name for path in paths}, "required pipeline templates are missing"
    for path in paths:
        for block in re.split(r"(?m)(?=^  - id: )", path.read_text(encoding="utf-8"))[1:]:
            function_id = re.match(r"  - id: (\S+)", block).group(1)
            if function_id == "lookup":
                assert not re.search(r"(?m)^ {6}(?:matchFields|outputFields):", block), (
                    f"{path.parent.name}: Lookup uses an unsupported field name"
                )
                assert all(
                    re.search(rf"(?m)^ {{6}}{field}:", block)
                    for field in ("inFields", "outFields")
                ), f"{path.parent.name}: Lookup lacks inFields or outFields"
            if function_id == "eval":
                values = re.findall(r"(?ms)^ {10}value:[ \t]*(.*?)(?=^ {0,10}\S|\Z)", block)
                assert all(
                    "=>" not in value and not re.search(r"\bfunction\b", value)
                    for value in values
                ), f"{path.parent.name}: Eval value contains a function"


# --- 2. Lookup + CSV render only when the network list is non-empty ---


def test_unifi_syslog_to_metrics_skips_lookup_when_networks_undefined():
    # Regression: a caller that renders pipelines.yml directly (e.g. the
    # status_stack AutoKuma bulk-render molecule scenario) never loads the
    # cribl_stream role's own defaults, so cribl_stream_unifi_networks is
    # not merely an empty list here -- it is completely undefined. The
    # template's `| default([])` guard must not require the variable to
    # exist at all.
    templar = Templar(loader=DataLoader())
    templar.available_variables = {}
    rendered = templar.template(
        trust_as_template(
            (PIPELINE_DIR / "unifi_syslog_to_metrics" / "conf.yml.j2").read_text(
                encoding="utf-8"
            )
        )
    )
    fn_ids = [fn["id"] for fn in yaml.safe_load(rendered)["functions"]]
    assert "lookup" not in fn_ids


NETWORKS = [{"key": "vlan_siem", "name": "siem", "vlan": 40}]

# pipeline name: (functions without a network list, functions with one)
LOOKUP_STEPS = {
    "unifi_syslog_to_metrics": (
        ["drop", "eval", "eval", "aggregation", "publish_metrics", "eval"],
        ["drop", "eval", "lookup", "eval", "aggregation", "publish_metrics", "eval"],
    ),
    "ipfix_to_metrics": (
        ["eval", "eval", "aggregation", "publish_metrics", "publish_metrics", "eval"],
        ["eval", "lookup", "eval", "aggregation", "publish_metrics", "publish_metrics", "eval"],
    ),
}


def _vlan_add(pipeline: dict) -> dict:
    return next(
        add
        for fn in pipeline["functions"]
        if fn["id"] == "eval"
        for add in fn.get("conf", {}).get("add", [])
        if add["name"] == "vlan"
    )


@pytest.mark.parametrize(
    ("pipeline_name", "empty_ids", "present_ids"),
    [(name, *steps) for name, steps in LOOKUP_STEPS.items()],
)
def test_the_vlan_lookup_renders_only_with_a_network_list(pipeline_name, empty_ids, present_ids):
    template = PIPELINE_DIR / pipeline_name / "conf.yml.j2"

    # The function is left out when no network list is configured, so vlan
    # still flows from the raw vlan_id.
    empty = yaml.safe_load(_render(template, []))
    assert [fn["id"] for fn in empty["functions"]] == empty_ids
    assert _vlan_add(empty)["value"] == "vlan_id"

    present = yaml.safe_load(_render(template, NETWORKS))
    assert [fn["id"] for fn in present["functions"]] == present_ids
    assert _vlan_add(present)["value"] == "vlan || vlan_id"
    lookup_fn = next(fn for fn in present["functions"] if fn["id"] == "lookup")
    assert lookup_fn["conf"]["file"] == "unifi_vlan_map.csv"


def test_lookup_tables_go_where_cribl_reads_them():
    tasks = yaml.safe_load(role_file("roles/cribl_stream/tasks/main.yml").read_text(encoding="utf-8"))
    tables = [t["ansible.builtin.template"] for t in tasks
              if str(t.get("ansible.builtin.template", {}).get("src", "")).startswith("lookups/")]
    assert len(tables) == 2
    for table in tables:
        name = Path(table["src"]).name.removesuffix(".j2")
        assert table["dest"] == "{{ cribl_stream_install_dir }}/data/lookups/" + name


def test_csv_lookup_is_header_only_when_networks_empty():
    # The CSV contains only its headers when the network list is empty.
    rendered = _render(LOOKUP_CSV_TEMPLATE, [])
    lines = [line for line in rendered.splitlines() if line.strip()]
    assert lines == ["vlan_id,network_name"]


# --- 3. Rewritten vlan_id/action/direction expressions still resolve the
#        documented sample lines correctly (structural, no JS runtime
#        required in CI; run with node when available for a real check of
#        the exact expressions Cribl evaluates). ---


def _vlan_id(raw: str) -> str:
    m = re.search(r"\bbr(\d+)\b", raw)
    return m.group(1) if m else "wan"


def _action(raw: str) -> str:
    if re.search(r"-A-", raw):
        return "accept"
    if re.search(r"-D-", raw):
        return "deny"
    return "unknown"


def _direction(raw: str) -> str:
    m_in = re.search(r"\bIN=(\S*)", raw)
    if m_in and m_in.group(1):
        return "ingress"
    m_out = re.search(r"\bOUT=(\S*)", raw)
    if m_out and m_out.group(1):
        return "egress"
    return "unknown"


def test_sample_lines_resolve_expected_vlan_action_direction():
    assert _vlan_id(SAMPLE_EGRESS_ACCEPT) == "8"
    assert _action(SAMPLE_EGRESS_ACCEPT) == "accept"
    assert _direction(SAMPLE_EGRESS_ACCEPT) == "egress"  # IN= is empty

    assert _vlan_id(SAMPLE_INGRESS_ACCEPT) == "100"  # first brN token (IN=)
    assert _action(SAMPLE_INGRESS_ACCEPT) == "accept"
    assert _direction(SAMPLE_INGRESS_ACCEPT) == "ingress"  # IN= populated

    assert _vlan_id(SAMPLE_INGRESS_DENY) == "50"
    assert _action(SAMPLE_INGRESS_DENY) == "deny"
    assert _direction(SAMPLE_INGRESS_DENY) == "ingress"


def test_rewritten_eval_expression_text_matches_the_pipeline_render():
    # Guards the Python port above against silently drifting from what's
    # actually deployed: the exact regex substrings the pipeline evaluates
    # must appear verbatim in the rendered conf.yml.
    rendered = _render(
        PIPELINE_DIR / "unifi_syslog_to_metrics" / "conf.yml.j2",
        [{"key": "vlan_siem", "name": "siem", "vlan": 40}],
    )
    assert r"\bbr(\d+)\b" in rendered
    assert r"IN=(\S*)" in rendered
    assert r"OUT=(\S*)" in rendered
    assert "-A-" in rendered
    assert "-D-" in rendered


def test_node_agrees_with_the_python_port_when_node_is_available():
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        # CI's pytest-suite job (ubuntu-latest, .github/workflows/_data-contract.yml)
        # installs pytest/pyyaml/ansible-core only, no node -- the structural
        # + Python-side checks above are what actually gate merges there.
        import pytest

        pytest.skip("node not available in this environment")

    pipeline = yaml.safe_load(
        _render(
            PIPELINE_DIR / "unifi_syslog_to_metrics" / "conf.yml.j2",
            [{"key": "vlan_siem", "name": "siem", "vlan": 40}],
        )
    )
    eval_fn = pipeline["functions"][1]
    exprs = {add["name"]: add["value"] for add in eval_fn["conf"]["add"]}

    for raw, expected in (
        (SAMPLE_EGRESS_ACCEPT, ("8", "accept", "egress")),
        (SAMPLE_INGRESS_ACCEPT, ("100", "accept", "ingress")),
        (SAMPLE_INGRESS_DENY, ("50", "deny", "ingress")),
    ):
        script = (
            f"const _raw = {raw!r};"
            f"console.log(JSON.stringify(["
            f"{exprs['vlan_id']}, {exprs['action']}, {exprs['direction']}"
            f"]));"
        )
        result = subprocess.run(
            [node, "-e", script], capture_output=True, text=True, check=True
        )
        vlan_id, action, direction = __import__("json").loads(result.stdout)
        assert (vlan_id, action, direction) == expected, raw
