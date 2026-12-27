# Langfuse

Runs Langfuse web and worker services with Postgres, Redis, S3 blob storage, and
embedded or external ClickHouse. The role also reconciles its configured native
evaluation resources and persists its three application secrets in protected
local files.

The caller selects embedded or external ClickHouse, names the source dataset,
and supplies the published web port, public hostname, S3 endpoint and
credentials, database and Redis credentials, initial project credentials,
router URL and key, and stable application secrets. Embedded ClickHouse needs its
password. External ClickHouse needs
its HTTP URL, native URL and password. OIDC needs an issuer URL and client
secret when enabled.

See `meta/argument_specs.yml` for the complete variable contract.
