# pbs_exporter

Deploy [pbs-exporter](https://github.com/natrontech/pbs-exporter) beside `prometheus_stack` as a Docker container
pinned by tag and digest. It reports datastore usage and, per guest, the count, the time and the verify state of
its backups.

## Credentials

The role reads `pbs_exporter_token_id` (`user@realm!tokenname`) and `pbs_exporter_token_secret` from the
`bao_apps_secrets` map. The token needs read-only audit rights on the backup server and nothing else. The role stores the
rendered environment file as root-only (`0600`) and skips deployment while the token is absent.

## Endpoint

`pbs_exporter_endpoint` comes from inventory and is required. The exporter sends GET requests to that address
only. Without a configured endpoint it would take the address from a request parameter, so the role refuses to
deploy without one.

For a server with a self-signed certificate, set `pbs_exporter_fingerprint` to its SHA-256 fingerprint. The role
compares it with the certificate the server presents, stops when they differ, and otherwise lets the exporter trust
that certificate. TLS verification stays on.

## Usage

```yaml
- hosts: prometheus_group
  roles:
    - role: jacobpevans.observability.pbs_exporter
      vars:
        pbs_exporter_endpoint: "https://backup.example.com:8007"
```

Scrape the exporter with a job in `prometheus_stack_extra_scrape_configs`.

## Copy age per guest

The age in seconds of the newest copy of a guest, from the time of its last backup and of its last replication:

```promql
time() - max by (vmid) (
  label_replace(pbs_snapshot_vm_last_timestamp, "vmid", "$1", "vm_id", "(.+)")
  or
  label_replace(
    pve_replication_last_sync_timestamp_seconds * on (id) group_left (guest) pve_replication_info,
    "vmid", "$1", "guest", ".+/(.+)")
)
```

## Variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `pbs_exporter_image` | `ghcr.io/natrontech/pbs-exporter:v0.11.0@sha256:…` | Upstream image, pinned by tag and digest. |
| `pbs_exporter_container_name` | `pbs-exporter` | Container name. |
| `pbs_exporter_port` | `10019` | Container and host metrics port. |
| `pbs_exporter_data_dir` | `/opt/pbs-exporter` | Compose project and protected environment file. |
| `pbs_exporter_endpoint` | Inventory supplied | Address of the backup server API. |
| `pbs_exporter_verify_ssl` | `true` | Verify the backup server's TLS certificate. |
| `pbs_exporter_fingerprint` | OpenBao field | SHA-256 fingerprint of a self-signed server certificate. |
| `pbs_exporter_token_id` | OpenBao field | Identity of the read-only API token. |
| `pbs_exporter_token_secret` | OpenBao field | Secret of the read-only API token. |
