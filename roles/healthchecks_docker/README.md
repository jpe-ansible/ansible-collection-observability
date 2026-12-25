# healthchecks_docker

Deploys self-hosted Healthchecks via Docker Compose with SQLite storage, manages
its Django signing key through OpenBao, verifies the login page responds,
optionally creates an admin superuser, and configures an ntfy notification
channel.

## Requirements

- Debian (bookworm)
- Collections and roles: `community.docker`, `jacobpevans.platform.docker_engine`,
  and `dryvist.homelab.openbao_secrets` (`seed_generated` task)
- Environment variables on the controller: `BAO_ADDR` and `BAO_TOKEN`
- Inventory variables: `hostname`, `tofu_data`, and `ingress_domain` (unless
  `healthchecks_docker_site_root`, `healthchecks_docker_email_host`, and
  `healthchecks_docker_ntfy_url` are overridden)

## Example

```yaml
- hosts: healthchecks
  become: true
  roles:
    - role: jacobpevans.observability.healthchecks_docker
```

## Variables

See [meta/argument_specs.yml](meta/argument_specs.yml) and
[defaults/main.yml](defaults/main.yml).
