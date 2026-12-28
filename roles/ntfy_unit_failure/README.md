# ntfy_unit_failure

Adds an `OnFailure` systemd hook to selected units so a failed service sends an
alert through ntfy.

## Requirements

- Managed hosts must use systemd.
- The role installs `curl` when at least one service is selected.

## Main variables

| Variable | Purpose |
| --- | --- |
| `ntfy_unit_failure_services` | Systemd service names that receive the failure hook, with or without the optional `.service` suffix. |
| `ntfy_unit_failure_topic` | Topic used for failure notifications. |
| `ntfy_unit_failure_ntfy_url` | Full notification endpoint URL used by the alert unit. |
| `ntfy_unit_failure_priority` | Priority assigned to failure notifications. |
| `ntfy_unit_failure_tags` | Tags assigned to failure notifications. |

## Example play

```yaml
- name: Configure service failure notifications
  hosts: service_hosts
  become: true
  vars:
    ntfy_unit_failure_services:
      - example.service
  roles:
    - role: jacobpevans.observability.ntfy_unit_failure
```
