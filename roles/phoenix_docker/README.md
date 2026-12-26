# phoenix_docker

Deploys Arize Phoenix with Docker Compose: the Phoenix server, its PostgreSQL
database and a PostgreSQL exporter. Phoenix receives OTLP traces and shows
traces, evaluations, datasets and prompts.

## Usage

```yaml
- name: Configure Arize Phoenix
  hosts: phoenix_group
  become: true
  gather_facts: true
  roles:
    - role: jacobpevans.observability.phoenix_docker
```

The role installs Docker through `jacobpevans.platform.docker_engine`.

## Inputs

| Variable | Purpose |
| --- | --- |
| `ai_subdomain` | Zone of the public name `phoenix.<zone>` and of the login server |
| `phoenix_docker_postgres_password` | Database password |
| `phoenix_docker_admin_secret` | Bearer token of the system user; the role reads and sets the retention policy with it |
| `phoenix_docker_default_admin_initial_password` | Password of the first administrator, read by Phoenix on first boot only |
| `phoenix_docker_oidc_client_secret` | Client secret of the single sign-on login; empty leaves that login out |
| `openbao_secrets_kv_mount`, `openbao_secrets_converge_writer_token` | Where and with which token the role stores the session signing key |
| `phoenix_docker_retention_days` | Days a trace is kept; `0` keeps every trace |

The ports come from `tofu_data.constants.service_ports`: `phoenix_web`,
`phoenix_grpc`, `phoenix_metrics` and `phoenix_postgres_exporter`.

## Changes to a running stack

When the Compose file changes, the role first takes a database dump. That run
starts the dump and stops with a message. Run the play again after the dump is
complete: the role checks the dump, keeps it in `phoenix_docker_dump_dir` and
applies the change.

`-e phoenix_docker_restart=true` restarts only the Phoenix container.
