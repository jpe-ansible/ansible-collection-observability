# ClickHouse and trace metrics

Runs ClickHouse with its application and consumer users, conversation tables,
wall-feed views, and an optional OpenTelemetry Collector.

The caller supplies the host, published HTTP, native and metrics ports, user
passwords, and the wall-reader IPv4 subnet. When the collector is enabled, the
caller also supplies its receiver port and remote-write URL. Invalid wall-reader
subnets lock that account out and stop the converge.

The pinned image, upgrade path, data directories, user names, retention policy,
and collector resource limits are role defaults. See `meta/argument_specs.yml`
for the complete variable contract.
