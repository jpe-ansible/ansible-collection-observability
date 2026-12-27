"""The grafana_alert_status tag is opt-in, read-only and keeps the password out of logs."""

import unittest

import yaml

from health_probes_check_mode_support import role_file



class GrafanaAlertStatusTag(unittest.TestCase):
    def test_tasks_only_read_and_hide_the_password(self):
        tasks = yaml.safe_load((role_file("roles/grafana_stack/tasks/alert_status.yml")).read_text())
        uri_tasks = [task for task in tasks if task.get("ansible.builtin.uri")]
        self.assertTrue(uri_tasks, "alert_status.yml must query the Grafana API")
        password_tasks = [task for task in uri_tasks if "password" in task["ansible.builtin.uri"]]
        self.assertTrue(password_tasks, "the Grafana queries must authenticate")
        for task in uri_tasks:
            self.assertNotIn("method", task["ansible.builtin.uri"])
        for task in password_tasks:
            self.assertIs(task.get("no_log"), True)
        self.assertTrue(tasks[0].get("no_log"))


if __name__ == "__main__":
    unittest.main()
