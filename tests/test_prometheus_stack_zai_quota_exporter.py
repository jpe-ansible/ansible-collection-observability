"""The ZCode quota exporter uses the router pass-through and bearer credential."""

import json
import re
from pathlib import Path

import jinja2
import pytest
import yaml

from health_probes_check_mode_support import role_file


ROOT = Path(__file__).resolve().parents[1]
ROLE = role_file("roles/prometheus_stack")

CONTRACT_VALUES = {"used_percent", "window_seconds", "reset_timestamp_milliseconds"}


def _defaults():
    merged = {}
    for path in sorted((ROLE / "defaults/main").glob("*.yml")):
        merged.update(yaml.safe_load(path.read_text(encoding="utf-8")))
    return merged


def _render_module_config(defaults, **extra):
    environment = jinja2.Environment(undefined=jinja2.StrictUndefined)
    environment.filters["to_json"] = json.dumps
    environment.filters["bool"] = lambda value: value is True or str(value).lower() == "true"
    source = (ROLE / "templates/json-exporter.yml.j2").read_text(encoding="utf-8")
    context = dict(
        defaults,
        prometheus_stack_json_exporter_credentials={"zcode": "test-fixture"},
    )
    context.update(extra)
    return yaml.safe_load(environment.from_string(source).render(context))


def _render_module_text(defaults, **extra):
    environment = jinja2.Environment(undefined=jinja2.StrictUndefined)
    environment.filters["to_json"] = json.dumps
    environment.filters["bool"] = lambda value: value is True or str(value).lower() == "true"
    source = (ROLE / "templates/json-exporter.yml.j2").read_text(encoding="utf-8")
    context = dict(
        defaults,
        prometheus_stack_json_exporter_credentials={"zcode": "test-fixture"},
    )
    context.update(extra)
    return environment.from_string(source).render(context)


def _render_compose(defaults, active_executors=None, **extra):
    environment = jinja2.Environment(undefined=jinja2.StrictUndefined)
    environment.filters["bool"] = lambda value: value is True or str(value).lower() == "true"
    source = (ROLE / "templates/docker-compose.yml.j2").read_text(encoding="utf-8")
    loopback_host = defaults["prometheus_stack_blackbox_address"].split(":", maxsplit=1)[0]
    if active_executors is None:
        active_executors = defaults["prometheus_stack_json_exporter_executors"]
    context = dict(
        defaults,
        prometheus_stack_json_exporter_credentials={"zcode": "test-fixture"},
        prometheus_stack_json_exporter_active_executors=active_executors,
        prometheus_stack_port=9090,
        prometheus_stack_blackbox_port=9115,
        prometheus_stack_blackbox_address=f"{loopback_host}:9115",
        prometheus_stack_json_exporter_address=f"{loopback_host}:7979",
        prometheus_stack_rules_checkout_dir="/opt/prometheus/rules",
        prometheus_stack_json_exporter_config_host_path="/opt/prometheus/json-exporter.yml",
    )
    context.update(extra)
    return yaml.safe_load(environment.from_string(source).render(context))


def _render_prometheus(defaults, **extra):
    environment = jinja2.Environment(undefined=jinja2.Undefined)
    environment.filters.update(
        {
            "bool": lambda value: value is True or str(value).lower() == "true",
            "regex_replace": lambda value, pattern, replacement: re.sub(pattern, replacement, str(value)),
            "to_json": json.dumps,
        }
    )
    source = (ROLE / "templates/prometheus.yml.j2").read_text(encoding="utf-8")
    context = dict(
        defaults,
        groups={
            "download_vpn_group": [],
            "sonarr_group": [],
            "radarr_group": [],
            "plex_group": [],
        },
        hostvars={"localhost": {"tofu_data": {}}},
        guest_node_exporter_static_configs=[],
        prometheus_stack_agentgateway_targets=[],
        prometheus_stack_blackbox_jobs=[],
        prometheus_stack_blackbox_address="127.0.0.1:9115",
        prometheus_stack_clickhouse_targets=[],
        prometheus_stack_direct_histogram_write_enabled=False,
        prometheus_stack_extra_scrape_configs="",
        prometheus_stack_hindsight_targets=[],
        prometheus_stack_json_exporter_active_executors=[],
        prometheus_stack_json_exporter_address="127.0.0.1:7979",
        prometheus_stack_llm_router_bearer="",
        prometheus_stack_llm_router_targets=[],
        prometheus_stack_phoenix_postgres_exporter_targets=[],
        prometheus_stack_phoenix_targets=[],
        prometheus_stack_port=9090,
        prometheus_stack_remote_write_url="",
        prometheus_stack_scrape_interval="60s",
        prometheus_stack_sql_exporter_enabled=False,
        prometheus_stack_traefik_targets=[],
    )
    context.update(extra)
    return yaml.safe_load(environment.from_string(source).render(context))


def test_role_declares_the_executor_url_module_and_window_mapping_once():
    defaults = _defaults()
    assert defaults["prometheus_stack_json_exporter_quota_enabled"] is True
    executors = defaults["prometheus_stack_json_exporter_executors"]
    assert executors == [
        {
            "name": "zcode",
            "module": "zcode_quota",
            "url": "{{ ('http://' ~ (prometheus_stack_llm_router_targets | first) ~ '/v1/usage/zcode/quota-limit') if prometheus_stack_llm_router_targets | length > 0 else '' }}",
            "credential_name": "zcode",
            "credential_path_suffix": "llm_router_bearer",
            "credentials_file": "/run/secrets/llm_router_bearer",
            "used_percent_path": "{.percentage}",
            "reset_milliseconds_path": "{.nextResetTime}",
            "windows": [
                {"name": "5h", "seconds": 18000, "path": "{.data.limits[?(@.unit == 3.0)]}"},
                {"name": "weekly", "seconds": 604800, "path": "{.data.limits[?(@.unit == 6.0)]}"},
            ],
        }
    ]
    assert len({executor["credentials_file"] for executor in executors}) == len(executors)
    assert len({executor["credential_path_suffix"] for executor in executors}) == len(executors)


def test_executor_url_resolves_from_the_existing_router_target():
    defaults = _defaults()
    executor = defaults["prometheus_stack_json_exporter_executors"][0]
    environment = jinja2.Environment(undefined=jinja2.StrictUndefined)

    rendered_url = environment.from_string(executor["url"]).render(
        prometheus_stack_llm_router_targets=["router.example.test:4000"]
    )

    assert rendered_url == "http://router.example.test:4000/v1/usage/zcode/quota-limit"
    assert environment.from_string(executor["url"]).render(prometheus_stack_llm_router_targets=[]) == ""


def test_module_renders_bearer_auth_and_the_contract_series_for_both_windows():
    defaults = _defaults()
    executor = defaults["prometheus_stack_json_exporter_executors"][0]
    module_name = executor["module"]
    module = _render_module_config(defaults, prometheus_stack_json_exporter_quota_enabled=True)["modules"][module_name]

    assert module["fail_on_error"] is True
    assert module["http_client_config"]["authorization"] == {
        "type": "Bearer",
        "credentials_file": executor["credentials_file"],
    }
    assert module["http_client_config"]["follow_redirects"] is False

    metrics = module["metrics"]
    assert [metric["labels"]["window"] for metric in metrics] == ["5h", "weekly"]
    for metric, window in zip(metrics, executor["windows"], strict=True):
        assert metric["name"] == "agent_quota"
        assert metric["type"] == "object"
        assert metric["labels"] == {"executor": executor["name"], "window": window["name"]}
        assert metric["path"] == window["path"]
        assert set(metric["values"]) == CONTRACT_VALUES
        assert metric["values"]["used_percent"] == executor["used_percent_path"]
        assert metric["values"]["window_seconds"] == str(window["seconds"])
        assert metric["values"]["reset_timestamp_milliseconds"] == executor["reset_milliseconds_path"]


def test_disabled_flag_renders_the_files_without_the_feature():
    defaults = _defaults()
    defaults["prometheus_stack_json_exporter_quota_enabled"] = False

    # With the flag off the exporter config is byte for byte the render the
    # role produces without the feature: no module, no credential reference.
    assert _render_module_text(defaults, prometheus_stack_json_exporter_quota_enabled=False) == "modules:\n"
    assert _render_module_text(defaults, prometheus_stack_json_exporter_quota_enabled=False) == _render_module_text(
        defaults, prometheus_stack_json_exporter_credentials={}
    )

    # The compose file renders without the exporter service or its mounts.
    compose = _render_compose(defaults, active_executors=[])
    assert "json-exporter" not in compose["services"]


def test_enabled_flag_never_exposes_the_key_value_and_mounts_paths_only():
    defaults = _defaults()
    executor = defaults["prometheus_stack_json_exporter_executors"][0]
    key_value = "secret-fixture-key-value"

    module_environment = jinja2.Environment(undefined=jinja2.StrictUndefined)
    module_environment.filters["to_json"] = json.dumps
    module_environment.filters["bool"] = lambda value: value is True or str(value).lower() == "true"
    module_source = (ROLE / "templates/json-exporter.yml.j2").read_text(encoding="utf-8")
    module_render = module_environment.from_string(module_source).render(
        dict(
            defaults,
            prometheus_stack_json_exporter_credentials={"zcode": key_value},
            prometheus_stack_json_exporter_quota_enabled=True,
        )
    )
    compose_environment = jinja2.Environment(undefined=jinja2.StrictUndefined)
    compose_environment.filters["bool"] = lambda value: value is True or str(value).lower() == "true"
    compose_source = (ROLE / "templates/docker-compose.yml.j2").read_text(encoding="utf-8")
    loopback_host = defaults["prometheus_stack_blackbox_address"].split(":", maxsplit=1)[0]
    compose_render = compose_environment.from_string(compose_source).render(
        dict(
            defaults,
            prometheus_stack_json_exporter_credentials={"zcode": key_value},
            prometheus_stack_json_exporter_active_executors=defaults["prometheus_stack_json_exporter_executors"],
            prometheus_stack_port=9090,
            prometheus_stack_blackbox_port=9115,
            prometheus_stack_blackbox_address=f"{loopback_host}:9115",
            prometheus_stack_json_exporter_address=f"{loopback_host}:7979",
            prometheus_stack_rules_checkout_dir="/opt/prometheus/rules",
            prometheus_stack_json_exporter_config_host_path="/opt/prometheus/json-exporter.yml",
        )
    )
    for rendered_text in (module_render, compose_render):
        assert key_value not in rendered_text

    module_config = yaml.safe_load(module_render)
    authorization = module_config["modules"][executor["module"]]["http_client_config"]["authorization"]
    assert authorization["credentials_file"] == executor["credentials_file"]
    assert executor["credentials_file"] in module_render

    compose = yaml.safe_load(compose_render)
    volumes = compose["services"]["json-exporter"]["volumes"]
    host_credential_path = f"{defaults['prometheus_stack_data_dir']}/{executor['credential_path_suffix']}"
    assert f"{host_credential_path}:{executor['credentials_file']}:ro" in volumes
    # The exporter config knows only the in-container key path, never the
    # host path where the key material is written.
    assert host_credential_path not in module_render


def test_router_bearer_reaches_prometheus_and_is_written_for_the_exporter_only():
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text(encoding="utf-8"))
    credential = next(
        task
        for task in tasks
        if task.get("name") == "Install quota credentials for configured json_exporter executors"
    )
    assert credential["ansible.builtin.copy"] == {
        "content": "{{ prometheus_stack_json_exporter_credentials[item.credential_name] }}",
        "dest": "{{ prometheus_stack_data_dir }}/{{ item.credential_path_suffix }}",
        "owner": "{{ prometheus_stack_json_exporter_uid }}",
        "group": "{{ prometheus_stack_json_exporter_gid }}",
        "mode": "0400",
    }
    assert credential["loop"] == "{{ prometheus_stack_json_exporter_executors }}"
    assert credential["when"] == (
        "prometheus_stack_json_exporter_quota_enabled | bool "
        "and prometheus_stack_json_exporter_credentials.get(item.credential_name, '') | trim | length > 0"
    )
    assert credential["no_log"] is True

    removal = next(
        task
        for task in tasks
        if task.get("name") == "Remove quota credentials for disabled executors or without provisioned keys"
    )
    assert removal["ansible.builtin.file"]["state"] == "absent"
    assert removal["when"] == (
        "not (prometheus_stack_json_exporter_quota_enabled | bool) "
        "or prometheus_stack_json_exporter_credentials.get(item.credential_name, '') | trim | length == 0"
    )
    assert removal["no_log"] is True


def test_exporter_runs_as_the_credential_owner_and_mounts_both_files_read_only():
    defaults = _defaults()
    executor = defaults["prometheus_stack_json_exporter_executors"][0]
    assert executor["credentials_file"] == "/run/secrets/llm_router_bearer"
    assert "v0.7.0" in defaults["prometheus_stack_json_exporter_image"]

    service = _render_compose(defaults)["services"]["json-exporter"]
    assert service["user"] == f"{defaults['prometheus_stack_json_exporter_uid']}:{defaults['prometheus_stack_json_exporter_gid']}"
    assert service["read_only"] is True
    assert f"--web.listen-address={defaults['prometheus_stack_blackbox_address'].split(':', maxsplit=1)[0]}:7979" in service["command"]
    assert (
        "/opt/prometheus/json-exporter.yml:/etc/json_exporter/config.yml:ro"
        in service["volumes"]
    )
    assert (
        f"{defaults['prometheus_stack_data_dir']}/{executor['credential_path_suffix']}"
        f":{executor['credentials_file']}:ro"
        in service["volumes"]
    )


def test_omlx_status_empty_default_keeps_the_exporter_disabled():
    defaults = _defaults()

    assert defaults["prometheus_stack_omlx_status_static_configs"] == []
    assert defaults["prometheus_stack_omlx_status_tls_config"] == {"insecure_skip_verify": False}
    assert _render_module_text(
        defaults,
        prometheus_stack_json_exporter_credentials={},
    ) == "modules:\n"
    assert all(job["job_name"] != "omlx_status" for job in _render_prometheus(defaults)["scrape_configs"])
    assert "json-exporter" not in _render_compose(defaults, active_executors=[])["services"]


def test_omlx_status_target_renders_metrics_job_labels_and_no_credentials():
    defaults = _defaults()
    target = {
        "url": "https://omlx-primary.example.test/api/status",
        "labels": {"accelerator": "mac-primary"},
    }

    module_config = _render_module_config(
        defaults,
        prometheus_stack_json_exporter_credentials={},
        prometheus_stack_json_exporter_quota_enabled=False,
        prometheus_stack_omlx_status_static_configs=[target],
    )
    module = module_config["modules"]["omlx_status"]
    metrics = {metric["name"]: metric for metric in module["metrics"]}
    assert set(metrics) == {
        "omlx_active_requests",
        "omlx_waiting_requests",
        "omlx_requests_total",
    }
    assert metrics["omlx_active_requests"]["path"] == "{.active_requests}"
    assert metrics["omlx_waiting_requests"]["path"] == "{.waiting_requests}"
    assert metrics["omlx_requests_total"]["path"] == "{.total_requests}"
    assert metrics["omlx_active_requests"]["value_type"] == "gauge"
    assert metrics["omlx_waiting_requests"]["value_type"] == "gauge"
    assert metrics["omlx_requests_total"]["value_type"] == "counter"
    assert module["http_client_config"]["tls_config"] == {"insecure_skip_verify": False}
    assert "authorization" not in module["http_client_config"]

    prometheus = _render_prometheus(defaults, prometheus_stack_omlx_status_static_configs=[target])
    job = next(job for job in prometheus["scrape_configs"] if job["job_name"] == "omlx_status")
    assert job["scrape_interval"] == "30s"
    assert job["static_configs"] == [{"targets": [target["url"]], "labels": target["labels"]}]
    assert job["relabel_configs"] == [
        {"source_labels": ["__address__"], "target_label": "__param_target"},
        {"source_labels": ["__param_target"], "target_label": "instance"},
        {"target_label": "__address__", "replacement": "127.0.0.1:7979"},
    ]

    compose = _render_compose(
        defaults,
        active_executors=[],
        prometheus_stack_omlx_status_static_configs=[target],
    )
    volumes = compose["services"]["json-exporter"]["volumes"]
    assert volumes == [
        "/opt/prometheus/json-exporter.yml:/etc/json_exporter/config.yml:ro",
    ]


@pytest.mark.parametrize(
    ("token", "static_configs"),
    [
        ("fixture-token", [{}]),
        ("", [{}]),
        ("fixture-token", []),
    ],
)
def test_omlx_status_bearer_token_renders_only_for_configured_targets(token, static_configs):
    defaults = _defaults()
    defaults["prometheus_stack_omlx_status_bearer_token"] = token
    defaults["prometheus_stack_omlx_status_static_configs"] = static_configs
    module_text = _render_module_text(
        defaults,
        prometheus_stack_json_exporter_credentials={},
        prometheus_stack_json_exporter_quota_enabled=False,
    )
    module_config = yaml.safe_load(module_text)
    module = (module_config.get("modules") or {}).get("omlx_status")
    compose = _render_compose(
        defaults,
        active_executors=[],
    )
    volumes = compose.get("services", {}).get("json-exporter", {}).get("volumes", [])
    credentials_file = "/run/secrets/omlx_status_bearer"
    credentials_mount = (
        f"{defaults['prometheus_stack_data_dir']}/omlx_status_bearer:{credentials_file}:ro"
    )
    should_authorize = bool(token.strip()) and bool(static_configs)

    if should_authorize:
        assert module["http_client_config"]["authorization"] == {
            "type": "Bearer",
            "credentials_file": credentials_file,
        }
        assert credentials_mount in volumes
        assert token not in module_text
        assert token not in json.dumps(compose)
    else:
        assert module is None or "authorization" not in module["http_client_config"]
        assert credentials_mount not in volumes
