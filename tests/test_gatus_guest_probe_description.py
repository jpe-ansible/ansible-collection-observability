"""A guest probe with an alert_description carries that text on its alert; others stay plain."""

from pathlib import Path

import jinja2
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/status_stack"
LOOP = "{% for guest_name, probe in status_stack_guest_health_probes.items() %}"


def _alerts(guest):
    defaults = yaml.safe_load((ROLE / "defaults/main.yml").read_text(encoding="utf-8"))
    template = (ROLE / "templates/gatus-config.yaml.j2").read_text(encoding="utf-8")
    loop = template[template.index(LOOP):].split("{% endfor %}", 1)[0] + "{% endfor %}"
    env = jinja2.Environment(trim_blocks=True, undefined=jinja2.StrictUndefined)
    (endpoint,) = yaml.safe_load(env.from_string(loop).render(
        t={"name": guest, "fqdn": "guest.example.test"},
        status_stack_interval="60s",
        status_stack_guest_health_probes=defaults["status_stack_guest_health_probes"],
    ))
    return endpoint["alerts"]


def test_download_client_alert_says_downloads_are_offline():
    (alert,) = _alerts("download-vpn")
    assert alert["type"] == "ntfy"
    assert "downloads are offline" in alert["description"]


def test_probe_without_a_description_is_unchanged():
    assert _alerts("grafana") == [{"type": "ntfy"}]
