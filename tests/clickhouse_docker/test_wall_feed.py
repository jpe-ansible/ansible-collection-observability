"""Cover the wall feed's JSON data contract, privacy, and read-only access."""

import xml.etree.ElementTree as ET

import jinja2
import pytest
import yaml

from _wall_sql import RECENT, ROLE, WALL_TABLES, WORD_CLOUD, _branch, _defaults, _statement, _statements, _render


@pytest.mark.parametrize(("table", "expected"), [
    ("claude", ("isMeta", "isCompactSummary", "JSONExtractString(b, 'type') = 'text'", "'message', 'model'")),
    ("codex", ("'payload', 'type') = 'message'", "'input_text', 'output_text'", "'payload', 'role'")),
    ("antigravity", ("USER_EXPLICIT", "'PLANNER_RESPONSE', 'GENERIC'", "JSONType(raw, 'display') = 'String'")),
    ("gemini", ("JSONExtractArrayRaw(raw, 'parts')", "NOT JSONExtractBool(b, 'thought')")),
    ("zcode", ("JSONExtractString(raw, 'role') AS msg_role", "JSONExtractString(b, 'type') = 'text'")),
    ("opencode", ("JSONExtractString(raw, 'role') AS msg_role", "JSONExtractString(b, 'type') = 'text'")),
])
def test_both_views_extract_only_message_text_for_each_source(table, expected):
    for view in (WORD_CLOUD, RECENT):
        branch = _branch(_statement(view), table)
        assert all(fragment in branch for fragment in expected)
        assert ("'antigravity'" if table == "gemini" else f"'{table}'") in branch


def test_recent_activity_includes_only_bounded_usage_metadata():
    word_cloud = _statement(WORD_CLOUD)
    recent = _statement(RECENT)
    assert "token_count" not in word_cloud
    assert "content" not in recent.split("FROM\n(", 1)[0]
    assert "toUInt32(lengthUTF8(arrayStringConcat(msg_parts, ' '))) AS chars" in recent
    codex = _branch(recent, "codex")
    defaults = _defaults()

    for field in ("input_tokens", "output_tokens"):
        assert f"JSONExtractUInt(raw, 'message', 'usage', '{field}')" in _branch(recent, "claude")
        assert f"JSONExtractUInt(raw, 'payload', 'info', 'last_token_usage', '{field}')" in codex
        for table in ("gemini", "antigravity", "zcode", "opencode"):
            assert f"toUInt32(0) AS {field}" in _branch(recent, table)
    assert recent.count("WHERE chars > 0 OR input_tokens > 0 OR output_tokens > 0") == len(WALL_TABLES)
    assert "total_token_usage" not in codex
    assert f"REFRESH EVERY {defaults['clickhouse_docker_wall_recent_refresh']}" in recent
    assert "PREWHERE event_time > now() - INTERVAL 1 DAY" in recent
    assert "LIMIT 40" in recent


def test_stopwords_and_prompt_filter_are_rendered_into_the_word_view():
    statement = _statement(WORD_CLOUD)
    defaults = _defaults()
    stopwords = _statements(_render("llm_wall.sql.j2", clickhouse_docker_wall_mode="stopwords"))[0]

    assert "word NOT IN (SELECT word FROM llm.stopwords)" in statement
    assert "AND match(word, '^[a-z]+$')" in statement
    assert "LIMIT 200 BY source" in statement
    assert "ARRAY JOIN splitByNonAlpha(lower(body)) AS word" in statement
    assert f"REFRESH EVERY {defaults['clickhouse_docker_wall_words_refresh']}" in statement
    assert f"LIMIT {defaults['clickhouse_docker_wall_words_per_source']} BY source" in statement
    for word in defaults["clickhouse_docker_stopwords"] + defaults["clickhouse_docker_stopwords_extra"]:
        escaped = word.replace("\\", "\\\\").replace("'", "\\'")
        assert f"'{escaped}'" in stopwords
    assert statement.count("arrayFilter(part -> NOT (msg_role = 'user' AND match(part, '") == len(WALL_TABLES)
    for pattern in defaults["clickhouse_docker_wall_injected_prompt_patterns"]:
        assert pattern.replace("\\", "\\\\").replace("'", "\\'") in statement


def test_view_replacement_validates_selects_before_dropping_and_uses_definition_fingerprint():
    rendered = _render("llm_wall.sql.j2", clickhouse_docker_wall_fingerprint="fingerprint")
    views = [s for s in _statements(rendered) if s.startswith("CREATE MATERIALIZED VIEW")]
    stopwords = _statements(_render("llm_wall.sql.j2", clickhouse_docker_wall_mode="stopwords"))
    checks = _statements(_render("llm_wall.sql.j2", clickhouse_docker_wall_mode="explain"))
    tasks = yaml.safe_load((ROLE / "tasks/wall_feed.yml").read_text())

    assert len(views) == 2
    assert all(view.endswith("COMMENT 'fingerprint'") for view in views)
    assert len(checks) == 2
    assert stopwords[0].startswith("CREATE OR REPLACE TABLE llm.stopwords")
    assert "splitByNonAlpha(lower(w))" in stopwords[0]
    assert "'doesn\\'t'" in stopwords[0]
    assert all(f"'{word}'" in stopwords[0] for word in ("yes", "no", "on", "off"))
    for check, view in zip(checks, views):
        body = view.split("\nAS ", 1)[1].rsplit("\nCOMMENT ", 1)[0]
        assert check == "EXPLAIN PLAN " + body
    validate = next(i for i, t in enumerate(tasks) if t.get("vars", {}).get("clickhouse_docker_wall_mode") == "explain")
    drop = next(i for i, t in enumerate(tasks) if "DROP VIEW" in t.get("ansible.builtin.command", {}).get("argv", [""])[-1])
    create = next(i for i, t in enumerate(tasks) if "ansible.builtin.command" in t and
                  t.get("vars", {}).get("clickhouse_docker_wall_mode") == "views")
    assert validate < drop < create
    assert all(t["no_log"] for t in tasks if "ansible.builtin.command" in t)
    assert tasks[validate]["when"] == tasks[drop]["when"]
    assert tasks[validate]["when"] == "clickhouse_docker_wall_views_in_place.stdout | trim != '2'"


def test_readonly_user_gets_only_the_two_views_after_a_valid_cidr_check():
    defaults = _defaults()
    options = yaml.safe_load((ROLE / "meta/argument_specs.yml").read_text())[
        "argument_specs"
    ]["main"]["options"]
    tasks = yaml.safe_load((ROLE / "tasks/wall_feed.yml").read_text())
    check, grant = tasks[-2:]

    assert defaults["clickhouse_docker_wall_reader_settings"]["readonly"] == 1
    assert options["clickhouse_docker_wall_reader_password"]["no_log"] is True
    assert "default" not in options["clickhouse_docker_wall_reader_password"]
    assert "default" not in options["clickhouse_docker_wall_gateway_cidr"]
    sql = jinja2.Template(grant["ansible.builtin.command"]["stdin"]).render(
        defaults, clickhouse_docker_wall_gateway_cidr="192.0.2.0/24"
    )
    sql = " ".join(sql.split())
    assert sql.count("HOST IP '192.0.2.0/24'") == 2 and "HOST ANY" not in sql
    assert "SETTINGS readonly = 1, max_result_rows = 5000, max_execution_time = 5, max_memory_usage = 268435456" in sql
    assert sql.count("GRANT ") == 2
    assert "GRANT SELECT ON llm.word_cloud TO wall_reader WITH REPLACE OPTION;" in sql
    assert "GRANT SELECT ON llm.recent_activity TO wall_reader;" in sql
    assert check["rescue"][0]["no_log"]
    assert "HOST NONE" in check["rescue"][0]["ansible.builtin.command"]["argv"][-1]
    subnet = check["block"][0]["ansible.builtin.assert"]["that"]
    assert "clickhouse_docker_wall_gateway_cidr is ansible.utils.ipv4" in subnet
    assert any("split('/')[1] | int) >= 16" in condition for condition in subnet)
    assert any("split('/')[1] | int) <= 30" in condition for condition in subnet)
    assert check["rescue"][-1]["ansible.builtin.fail"]
    assert grant["no_log"] is True


def test_wall_routes_keep_builtin_handlers_and_return_only_public_fields():
    defaults = _defaults()
    rendered = _render(
        "config.d/wall-handlers.xml.j2",
        clickhouse_docker_wall_words_url=defaults["clickhouse_docker_wall_words_url"],
        clickhouse_docker_wall_recent_url=defaults["clickhouse_docker_wall_recent_url"],
    )
    handlers = ET.fromstring(rendered).find("http_handlers")
    rules = handlers.findall("rule")
    assert handlers.find("defaults") is not None

    assert [rule.findtext("url") for rule in rules] == ["/wall/words", "/wall/recent"]
    assert all(rule.findtext("methods") == "GET" for rule in rules)
    assert all(rule.findtext("handler/type") == "predefined_query_handler" for rule in rules)
    assert rules[0].findtext("handler/query").startswith("SELECT source, word, n FROM llm.word_cloud ")
    assert rules[1].findtext("handler/query") == (
        "SELECT ts, source, model, role, chars, input_tokens, output_tokens FROM llm.recent_activity "
        "ORDER BY ts DESC LIMIT 40 FORMAT JSON"
    )
