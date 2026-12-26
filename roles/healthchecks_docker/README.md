# healthchecks_docker

Deploys a self-hosted Healthchecks service with Docker Compose. It keeps the
SQLite state, waits for the login page, and can create an administrator and
notification channel.

## Requirements

- The `jacobpevans.platform.docker_engine` role dependency.
- The `community.docker` collection.

## Main variables

| Variable | Purpose |
| --- | --- |
| `healthchecks_docker_data_dir` | Host directory for Compose files and persistent data. |
| `healthchecks_docker_http_port` | Host port used by the web interface. |
| `healthchecks_docker_site_root` | Base URL included in generated ping links. |
| `healthchecks_docker_email_host` | SMTP host used for alert mail. |
| `healthchecks_docker_email_host_user` | Optional SMTP account name. |
| `healthchecks_docker_email_host_password` | Optional SMTP account password. |
| `healthchecks_docker_secret_key` | Signing key; the role can generate and persist one. |
| `healthchecks_docker_admin_email` | Optional administrator email. |
| `healthchecks_docker_admin_password` | Optional administrator password. |
| `healthchecks_docker_ntfy_url` | Base URL used to bootstrap a notification channel. |
| `healthchecks_docker_ntfy_topic` | Topic used by the notification channel. |
| `healthchecks_docker_ntfy_token` | Optional notification service token. |

## Example play

```yaml
- name: Deploy Healthchecks
  hosts: healthchecks_targets
  become: true
  roles:
    - role: jacobpevans.observability.healthchecks_docker
```
