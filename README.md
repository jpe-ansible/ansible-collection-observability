# ansible-collection-observability

Ansible collection for metrics, logs and status services. Galaxy name: `jacobpevans.observability`.

## Roles

| Role | Purpose |
| --- | --- |
| `jacobpevans.observability.cadvisor` | cAdvisor container-metrics exporter on Docker-in-LXC/VM guests |
| `jacobpevans.observability.cribl_stream` | cribl stream |
| `jacobpevans.observability.github_actions_exporter` | Deploy the pinned GitHub Actions Prometheus exporter beside the metrics store, with... |
| `jacobpevans.observability.grafana_stack` | Grafana OSS + VictoriaMetrics single-node as a single Docker-in-LXC compose stack (one... |
| `jacobpevans.observability.healthchecks_docker` | Self-hosted Healthchecks on an LXC container via Docker Compose |
| `jacobpevans.observability.langfuse_docker` | Langfuse with configurable ingestion, storage and evaluation |
| `jacobpevans.observability.netmon` | Per-WAN network-diagnosis prober |
| `jacobpevans.observability.network_quality` | Network-quality probing via smokeping_prober (ICMP latency-distribution histograms,... |
| `jacobpevans.observability.node_exporter` | Install prometheus node_exporter as a pinned-version systemd service on every guest |
| `jacobpevans.observability.ntfy_docker` | ntfy push server with its bridges to chat and to the ticket system |
| `jacobpevans.observability.ntfy_unit_failure` | Reusable OnFailure=ntfy-unit-failure@%n.service alert hook for any systemd unit |
| `jacobpevans.observability.phoenix_docker` | Arize Phoenix (LLM traces, evaluations, datasets, prompts) with its PostgreSQL, one Docker Compose stack |
| `jacobpevans.observability.prometheus_pve_exporter` | prometheus-pve-exporter (Docker-in-LXC), co-located with prometheus_stack |
| `jacobpevans.observability.prometheus_stack` | Prometheus + blackbox_exporter as a single Docker-in-LXC compose stack (one project,... |
| `jacobpevans.observability.proxmox_monitoring` | Configure performance history, replication telemetry and ZFS capacity alerts |
| `jacobpevans.observability.pve_health_telemetry` | Emit structured hypervisor health and backup identity samples |
| `jacobpevans.observability.pve_node_exporter` | Install pinned node_exporter and zfs_exporter services and hardware collectors |
| `jacobpevans.observability.pve_syslog_forwarder` | Forward host, health, firewall and task logs with separate rsyslog queues |
| `jacobpevans.observability.pve_textfile_collectors` | Schedule ZFS, Corosync and HA textfile collectors |
| `jacobpevans.observability.service_deadman` | Timer-driven deadman watchdog alerting (ntfy + healthchecks) on keystone SPOF service... |
| `jacobpevans.observability.status_stack` | Status page (Gatus) and uptime monitors (Uptime Kuma), built from the service catalog |
| `jacobpevans.observability.syslog_forwarder` | Forward host + service logs to the central syslog pipeline (HAProxy VIP -> Cribl Edge... |
| `jacobpevans.observability.unifi_insights_docker` | UniFi Insights: one Docker container (UniFi-Insights-Plus) for UniFi log analytics,... |
| `jacobpevans.observability.unifi_metrics` | Full UniFi controller telemetry into Splunk |
| `jacobpevans.observability.unpoller` | Install unpoller (UniFi controller poller) as a pinned-version systemd service |
| `jacobpevans.observability.wan_hop_discovery` | Dynamically discover the current first-N echo-reachable public WAN hops (the ISP path)... |
| `jacobpevans.observability.zfs_fault_alert` | Alert on ZFS checksums, excessive I/O delay and missed events |
| `jacobpevans.observability.clickhouse_docker` | Dedicated ClickHouse server with read-only users, conversation tables and a trace metrics collector |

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

## Licence

Apache-2.0. See [LICENSE](LICENSE).
