"""Check-mode contracts for the cAdvisor role."""

import yaml

from health_probes_check_mode_support import _tasks_in, role_file


def test_compose_steps_skip_a_previewed_first_install():
    tasks = yaml.safe_load(role_file("roles/cadvisor/tasks/main.yml").read_text(encoding="utf-8"))
    handlers = yaml.safe_load(role_file("roles/cadvisor/handlers/main.yml").read_text(encoding="utf-8"))
    task_by_name = {task.get("name"): task for task in _tasks_in(tasks)}

    assert task_by_name["Check for the cAdvisor compose file"].get("register") == "cadvisor_compose_file"
    gate = "not ansible_check_mode or cadvisor_compose_file.stat.exists"
    assert task_by_name["Deploy cAdvisor via docker compose"].get("when") == gate
    assert handlers[0].get("when") == gate
