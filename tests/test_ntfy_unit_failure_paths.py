"""The ntfy_unit_failure drop-in path for both forms of a service name."""

import pytest
import yaml
from ansible.plugins.filter.core import regex_replace
from health_probes_check_mode_support import role_file
from jinja2 import Environment


@pytest.mark.parametrize("name", ["example", "example.service"])
def test_drop_in_path_is_the_same_for_both_name_forms(name):
    env = Environment()
    env.filters["regex_replace"] = regex_replace
    tasks = yaml.safe_load(role_file("roles/ntfy_unit_failure/tasks/main.yml").read_text())
    paths = [
        path
        for task in tasks
        for path in (task.get("ansible.builtin.file", {}).get("path"), task.get("ansible.builtin.template", {}).get("dest"))
        if path and "{{ item" in path
    ]
    assert [env.from_string(path).render(item=name) for path in paths] == [
        "/etc/systemd/system/example.service.d",
        "/etc/systemd/system/example.service.d/99-ntfy-on-failure.conf",
    ]
