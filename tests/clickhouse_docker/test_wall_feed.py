"""Cover the wall feed's JSON data contract, privacy, and read-only access."""

import xml.etree.ElementTree as ET

import yaml

from _wall_sql import RECENT, ROLE, WALL_TABLES, WORD_CLOUD, _branch, _defaults, _statement, _statements, _render


def test_both_views_keep_the_shared_data_shape_and_hide_message_content():
    word_cloud = _statement(WORD_CLOUD)
    recent = _statement(RECENT)
    shapes = {
        "claude": "JSONExtractString(raw, 'message', 'model') AS msg_model",
        "codex": "JSONExtractString(raw, 'payload', 'role'), '') AS msg_role",
        "antigravity": "JSONExtractString(raw, 'source') = 'USER_EXPLICIT'",
        "gemini": "JSONExtractArrayRaw(raw, 'parts')",
        "zcode": "JSONExtractString(raw, 'role') AS msg_role",
        "opencode": "JSONExtractString(raw, 'role') AS msg_role",
    }

    assert len(WALL_TABLES) == len(shapes)
    for table, expected in shapes.items():
        assert f"FROM llm.{table} FINAL" in _branch(word_cloud, table)
        assert expected in _branch(word_cloud, table)
        assert f"FROM llm.{table} FINAL" in _branch(recent, table)

    assert "'antigravity'" in _branch(word_cloud, "gemini")
    assert "'gemini'" not in _branch(word_cloud, "gemini")
    assert "content" not in recent.split("FROM\n(", 1)[0]
    assert "toUInt32(lengthUTF8(arrayStringConcat(msg_parts, ' '))) AS chars" in recent


def test_recent_activity_includes_only_bounded_usage_metadata():
    recent = _statement(RECENT)
    codex = _branch(recent, "codex")

    for field in ("input_tokens", "output_tokens"):
        assert f"JSONExtractUInt(raw, 'message', 'usage', '{field}')" in _branch(recent, "claude")
        assert f"JSONExtractUInt(raw, 'payload', 'info', 'last_token_usage', '{field}')" in codex
        assert f"toUInt32(0) AS {field}" in _branch(recent, "gemini")
    assert "total_token_usage" not in codex
    assert "PREWHERE event_time > now() - INTERVAL 1 DAY" in recent
    assert "LIMIT 40" in recent


def test_stopwords_and_prompt_filter_are_rendered_into_the_word_view():
    statement = _statement(WORD_CLOUD)
    defaults = _defaults()

    assert "word NOT IN (SELECT word FROM llm.stopwords)" in statement
    assert "ARRAY JOIN splitByNonAlpha(lower(body)) AS word" in statement
    assert statement.count("arrayFilter(part -> NOT (msg_role = 'user' AND match(part, '") == len(WALL_TABLES)
    for pattern in defaults["clickhouse_docker_wall_injected_prompt_patterns"]:
        assert pattern.replace("\\", "\\\\").replace("'", "\\'") in statement


def test_view_replacement_validates_selects_before_dropping_and_uses_definition_fingerprint():
    rendered = _render("llm_wall.sql.j2", clickhouse_docker_wall_fingerprint="fingerprint")
    views = [s for s in _statements(rendered) if s.startswith("CREATE MATERIALIZED VIEW")]
    stopwords = _statements(_render("llm_wall.sql.j2", clickhouse_docker_wall_mode="stopwords"))
    checks = _statements(_render("llm_wall.sql.j2", clickhouse_docker_wall_mode="explain"))
    tasks = yaml.safe_load((ROLE / "tasks/wall_feed.yml").read_text())
    names = [task.get("name") for task in tasks]

    assert len(views) == 2
    assert all(view.endswith("COMMENT 'fingerprint'") for view in views)
    assert len(checks) == 2
    assert stopwords[0].startswith("CREATE OR REPLACE TABLE llm.stopwords")
    assert "splitByNonAlpha(lower(w))" in stopwords[0]
    for check, view in zip(checks, views):
        body = view.split("\nAS ", 1)[1].rsplit("\nCOMMENT ", 1)[0]
        assert check == "EXPLAIN PLAN " + body
    validate = names.index("Check the wall view SELECT bodies against the live server")
    drop = names.index("Drop the wall views when their definition changed")
    create = names.index("Create the wall refreshable views")
    assert validate < drop < create
    assert tasks[validate]["when"] == tasks[drop]["when"]
    assert tasks[validate]["when"] == "clickhouse_docker_wall_views_in_place.stdout | trim != '2'"


def test_readonly_user_gets_only_the_two_views_after_a_valid_cidr_check():
    defaults = _defaults()
    options = yaml.safe_load((ROLE / "meta/argument_specs.yml").read_text())[
        "argument_specs"
    ]["main"]["options"]
    tasks = yaml.safe_load((ROLE / "tasks/wall_feed.yml").read_text())
    grant = next(task for task in tasks if task.get("name") == "Provision the wall read-only ClickHouse user")
    check = next(task for task in tasks if task.get("name") == "Check the wall gateway subnet, or lock wall_reader out")

    assert defaults["clickhouse_docker_wall_reader_settings"]["readonly"] == 1
    assert options["clickhouse_docker_wall_reader_password"]["no_log"] is True
    assert "default" not in options["clickhouse_docker_wall_reader_password"]
    assert "default" not in options["clickhouse_docker_wall_gateway_cidr"]
    assert len([line for line in grant["ansible.builtin.command"]["cmd"].splitlines() if "GRANT SELECT ON" in line]) == 2
    assert "HOST ANY" not in grant["ansible.builtin.command"]["cmd"]
    assert check["rescue"][-1]["ansible.builtin.fail"]
    assert grant["no_log"] is True


def test_wall_routes_are_fixed_get_handlers_and_mounted_readonly():
    defaults = _defaults()
    rendered = _render(
        "config.d/wall-handlers.xml.j2",
        clickhouse_docker_wall_words_url=defaults["clickhouse_docker_wall_words_url"],
        clickhouse_docker_wall_recent_url=defaults["clickhouse_docker_wall_recent_url"],
    )
    handlers = ET.fromstring(rendered).find("http_handlers")
    rules = handlers.findall("rule")
    compose = (ROLE / "templates/docker-compose.yml.j2").read_text()

    assert [rule.findtext("url") for rule in rules] == ["/wall/words", "/wall/recent"]
    assert all(rule.findtext("methods") == "GET" for rule in rules)
    assert "{{ clickhouse_docker_config_d_dir }}/wall_handlers.xml:/etc/clickhouse-server/config.d/wall_handlers.xml:ro" in compose
