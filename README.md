# ansible-collection-observability

Ansible collection for metrics, logs and status services. Galaxy name: `jacobpevans.observability`.

## Supported systems

| Role | Purpose | Systems |
| --- | --- | --- |
| [cadvisor](roles/cadvisor/README.md) | Container metrics exporter | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [cribl_stream](roles/cribl_stream/README.md) | Log stream service | not declared |
| [github_actions_exporter](roles/github_actions_exporter/README.md) | GitHub Actions exporter | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [grafana_stack](roles/grafana_stack/README.md) | Grafana and VictoriaMetrics stack | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [healthchecks_docker](roles/healthchecks_docker/README.md) | Healthchecks service | Debian 12 |
| [langfuse_docker](roles/langfuse_docker/README.md) | Langfuse service | Debian 12 |
| [netmon](roles/netmon/README.md) | Network diagnosis probe | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [network_quality](roles/network_quality/README.md) | Network quality probe | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [node_exporter](roles/node_exporter/README.md) | Prometheus node exporter service | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [ntfy_docker](roles/ntfy_docker/README.md) | ntfy push server | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [ntfy_unit_failure](roles/ntfy_unit_failure/README.md) | Systemd unit failure alert hook | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [pbs_exporter](roles/pbs_exporter/README.md) | Backup server exporter | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [phoenix_docker](roles/phoenix_docker/README.md) | Arize Phoenix with PostgreSQL | Debian 12 |
| [prometheus_pve_exporter](roles/prometheus_pve_exporter/README.md) | Proxmox metrics exporter | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [prometheus_stack](roles/prometheus_stack/README.md) | Prometheus and blackbox exporter | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [proxmox_monitoring](roles/proxmox_monitoring/README.md) | Proxmox performance and ZFS monitoring | Debian 12, Debian 13 |
| [pve_health_telemetry](roles/pve_health_telemetry/README.md) | Emit hypervisor health samples | Debian 12, Debian 13 |
| [pve_node_exporter](roles/pve_node_exporter/README.md) | Install node and ZFS exporters | Debian 12, Debian 13 |
| [pve_syslog_forwarder](roles/pve_syslog_forwarder/README.md) | Forward Proxmox logs | Debian 12, Debian 13 |
| [pve_textfile_collectors](roles/pve_textfile_collectors/README.md) | Schedule ZFS and HA collectors | Debian 12, Debian 13 |
| [service_deadman](roles/service_deadman/README.md) | Deadman watchdog alerts | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [status_stack](roles/status_stack/README.md) | Status page and uptime monitors | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [syslog_forwarder](roles/syslog_forwarder/README.md) | Forward host and service logs | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [unifi_insights_docker](roles/unifi_insights_docker/README.md) | UniFi log analytics | Debian 12, Debian 13 |
| [unifi_metrics](roles/unifi_metrics/README.md) | UniFi controller metrics | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [unpoller](roles/unpoller/README.md) | UniFi controller poller | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [wan_hop_discovery](roles/wan_hop_discovery/README.md) | Discover public WAN hops | Debian 12, Debian 13; Ubuntu 22.04, Ubuntu 24.04 |
| [zfs_fault_alert](roles/zfs_fault_alert/README.md) | Alert on ZFS faults | Debian 12, Debian 13 |
| [clickhouse_docker](roles/clickhouse_docker/README.md) | ClickHouse trace metrics service | Debian 12 |

Systems are those that the role metadata declares or a Molecule scenario runs.

The node_exporter, unpoller, and pve_node_exporter roles select amd64 or arm64 releases; ntfy_docker and cribl_stream use amd64 downloads.

## Install

```yaml
collections:
  - name: https://github.com/jpe-ansible/ansible-collection-observability.git
    type: git
    version: v0
  # Not on Galaxy, so galaxy.yml cannot list them. Install them beside this collection.
  - name: https://github.com/jpe-ansible/ansible-collection-platform.git
    type: git
    version: v0
  - name: https://github.com/jpe-ansible/homelab-contracts.git#/ansible/
    type: git
    version: v5
```

## Use

```yaml
- hosts: all
  roles:
    - role: jacobpevans.observability.node_exporter
```

## License

License: Apache-2.0. See [LICENSE](LICENSE).
