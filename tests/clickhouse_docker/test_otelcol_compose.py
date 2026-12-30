"""Cover the Collector service boundary and its configured inputs."""

import yaml

from _otelcol import ROLE, compose, environment


def test_collector_is_non_root_with_a_readonly_config_and_configured_ports():
    services = compose()["services"]
    collector = services["otel_collector"]

    assert set(services) == {"clickhouse", "otel_collector"}
    assert collector["user"] == "10001:10001"
    assert collector["mem_limit"] == "512m"
    assert collector["volumes"] == [
        "/opt/clickhouse/otelcol-config.yml:/etc/otelcol-contrib/config.yaml:ro"
    ]
    assert collector["ports"] == ["14318:4318"]
    assert collector["environment"]["OTEL_HTTP_LISTEN"] == "0.0.0.0:4318"
    assert collector["environment"]["VM_REMOTE_WRITE_URL"] == (
        "http://metrics:18428/api/v1/write"
    )


def test_disabling_collector_leaves_clickhouse_service_unchanged():
    enabled, disabled = compose(), compose(False)
    tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text())
    reconcile = next(task for task in tasks if task.get("register") == "clickhouse_docker_compose_result")

    assert set(disabled["services"]) == {"clickhouse"}
    assert enabled["services"]["clickhouse"] == disabled["services"]["clickhouse"]
    assert disabled["services"]["clickhouse"]["environment"]["CLICKHOUSE_PASSWORD"] == "fixture-not-a-secret"
    assert enabled["services"]["clickhouse"]["ports"] == [
        "18123:8123", "19000:9000", "19363:19363"
    ]
    assert reconcile["community.docker.docker_compose_v2"]["remove_orphans"] is True
    module, env, omit = reconcile["community.docker.docker_compose_v2"], environment(), "__omitted__"
    env.globals.update(omit=omit, clickhouse_docker_otelcol_service="otel_collector")
    for tags, enabled, expected in (
        (("all",), True, {}),
        (("otel_collector",), True, {"services": ["otel_collector"], "dependencies": False}),
        (("otel_collector",), False, {"recreate": "never"}),
    ):
        env.globals.update(ansible_run_tags=tags, clickhouse_docker_otelcol_enabled=enabled)
        values = {key: yaml.safe_load(value) for key in ("services", "dependencies", "recreate")
                  if (value := env.from_string(module[key]).render()) != omit}
        assert values == expected
    scoped = [task for task in tasks if task.get("tags") == "otel_collector"]
    guard, collector, render, deploy = scoped
    assert "clickhouse_docker_app_password is defined" in guard["ansible.builtin.assert"]["that"]
    assert collector["ansible.builtin.import_tasks"] == "otelcol.yml"
    assert render["ansible.builtin.template"]["mode"] == "0600"
    assert render["no_log"] and guard["no_log"] and deploy == reconcile


def test_required_collector_inputs_have_no_default_and_are_checked_when_enabled():
    options = yaml.safe_load((ROLE / "meta/argument_specs.yml").read_text())[
        "argument_specs"
    ]["main"]["options"]
    required = (
        "clickhouse_docker_otelcol_http_port",
        "clickhouse_docker_otelcol_remote_write_url",
    )
    for name in required:
        assert name in options
        assert "default" not in options[name]

    check = yaml.safe_load((ROLE / "tasks/otelcol.yml").read_text())[0]
    assert all(f"{name} is defined" in check["ansible.builtin.assert"]["that"] for name in required)
    assert check["when"] == "clickhouse_docker_otelcol_enabled | bool"


def test_collector_config_changes_restart_only_the_collector():
    tasks = yaml.safe_load((ROLE / "tasks/otelcol.yml").read_text())
    render = next(task for task in tasks if "ansible.builtin.template" in task)
    handler = next(
        task for task in yaml.safe_load((ROLE / "handlers/main.yml").read_text())
        if task["name"] == render["notify"]
    )

    assert handler["community.docker.docker_compose_v2"]["services"] == [
        "{{ clickhouse_docker_otelcol_service }}"
    ]
    assert handler["community.docker.docker_compose_v2"]["dependencies"] is False
