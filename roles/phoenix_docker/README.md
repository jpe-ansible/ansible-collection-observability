# phoenix_docker

Deploys Arize Phoenix, PostgreSQL and a database metrics exporter with Docker
Compose. The role installs Docker through `jacobpevans.platform.docker_engine`.

## Inputs

The caller supplies the public hostname, the four published ports, the database
password, the administrator token and initial password, and a stable session
signing key. Use the existing signing key when moving a running deployment.
The role checks the local copy before applying changes and refuses a mismatch.

For OIDC, supply a discovery URL and client secret. Without a client secret,
Phoenix uses local login by default. See [the argument spec](meta/argument_specs.yml)
for input names, types and defaults.

## Changes to a running stack

Before changing Compose on an existing database, the role starts a dump and
stops the run. Run the play again after the dump completes. The role validates
the dump, saves it in `phoenix_docker_dump_dir` and applies the change.

Setting `phoenix_docker_predump_enabled` to `false` skips the dump. The role
still renders Compose and reconciles services. Set `phoenix_docker_restart`
to `true` to request a separate restart of only the Phoenix container.

The default `phoenix_docker_retention_days` of zero keeps every trace.
A positive value allows Phoenix to delete older traces.
