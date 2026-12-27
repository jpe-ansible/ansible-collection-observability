"""The oMLX status scrape sends its token only to configured targets."""

import json

import pytest
import yaml

from test_prometheus_stack_zai_quota_exporter import _defaults, _render_compose, _render_module_text


@pytest.mark.parametrize(
    ("token", "targets", "sent"),
    [("fixture-token", [{}], True), ("", [{}], False), ("fixture-token", [], False)],
)
def test_omlx_status_token_is_sent_only_to_configured_targets(token, targets, sent):
    defaults = _defaults()
    defaults["prometheus_stack_omlx_status_bearer_token"] = token
    defaults["prometheus_stack_omlx_status_static_configs"] = targets
    module = _render_module_text(
        defaults,
        prometheus_stack_json_exporter_credentials={},
        prometheus_stack_json_exporter_quota_enabled=False,
    )
    compose = json.dumps(_render_compose(defaults, active_executors=[]))
    secret = "/run/secrets/omlx_status_bearer"
    client = ((yaml.safe_load(module)["modules"] or {}).get("omlx_status") or {}).get("http_client_config", {})
    assert client.get("authorization") == ({"type": "Bearer", "credentials_file": secret} if sent else None)
    assert (f"/omlx_status_bearer:{secret}:ro" in compose) is sent
    assert "fixture-token" not in module + compose
