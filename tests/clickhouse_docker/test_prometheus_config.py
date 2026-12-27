"""Check the built-in ClickHouse Prometheus endpoint config and mount."""

from pathlib import Path
import xml.etree.ElementTree as ET

import jinja2
import pytest
import yaml

from _otelcol import compose


ROOT = Path(__file__).resolve().parents[2]
ROLE = ROOT / "roles/clickhouse_docker"
CONFIG = ROLE / "templates/config.d/prometheus.xml.j2"


def test_prometheus_exports_read_only_metrics_events_and_async_metrics():
    rendered = jinja2.Template(CONFIG.read_text()).render(
        clickhouse_docker_prometheus_port=9363
    )
    prometheus = ET.fromstring(rendered).find("prometheus")

    assert prometheus.findtext("port") == "9363"
    assert prometheus.findtext("endpoint") == "/metrics"
    assert prometheus.findtext("metrics") == "true"
    assert prometheus.findtext("asynchronous_metrics") == "true"
    assert prometheus.findtext("events") == "true"


@pytest.mark.parametrize("template", ["prometheus", "backups", "system-logs", "wall-handlers"])
def test_server_config_is_mounted_read_only_at_its_deployed_path(template):
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text())
    config = next(t["ansible.builtin.template"] for t in tasks
                  if t.get("ansible.builtin.template", {}).get("src") == f"config.d/{template}.xml.j2")
    path = jinja2.Template(config["dest"]).render(clickhouse_docker_config_d_dir="/opt/clickhouse/config.d")
    mount = f"{path}:/etc/clickhouse-server/config.d/{Path(path).name}:ro"
    assert mount in compose()["services"]["clickhouse"]["volumes"]
