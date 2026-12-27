# proxmox_monitoring

Keep performance history with sysstat and atop, cap persistent journal storage and log replication status.
The role removes the legacy crash monitor and its schedule.

Supply each optional URL to enable its job. Explicitly enabling a job without its URL stops the role.
Disabling a job skips configuration and leaves an existing cron entry in place.

The monitor checks every pool and each filesystem with a quota. It records a band change after successful delivery.
Breaches use `/fail`. A clean pass sends a heartbeat. Unreadable sensors trip the check and return a failure.
A pool can exhaust usable space before reaching 100 percent. The top default pool band is 94 percent.

## Usage

```yaml
- hosts: all
  roles:
    - role: proxmox_monitoring
      proxmox_monitoring_healthchecks_ping_url: "{{ uptime_endpoint }}"
      proxmox_monitoring_zfs_capacity_deadman_url: "{{ capacity_endpoint }}"
```

## Inputs

| Variable | Default | Purpose |
| --- | --- | --- |
| `proxmox_monitoring_enable_sysstat` | true | Enable sysstat and both collection timers. |
| `proxmox_monitoring_enable_atop` | true | Enable atop and its restart policy. |
| `proxmox_monitoring_atop_loggenerations` | 7 | Number of atop log generations to retain. |
| `proxmox_monitoring_journald_system_max_use` | 500M | Maximum persistent journal size. |
| `proxmox_monitoring_log_retention_days` | 90 | Legacy input retained for callers. The removed crash job no longer uses it. |
| `proxmox_monitoring_enable_healthchecks` | `true` | Enable the uptime ping. Requires its URL. |
| `proxmox_monitoring_healthchecks_ping_url` | "" | Caller-provided ping endpoint. |
| `proxmox_monitoring_healthchecks_interval` | 1 | Minutes between pings. |
| `proxmox_monitoring_enable_pvesr_telemetry` | true | Log replication status without sending alerts. |
| `proxmox_monitoring_pvesr_telemetry_interval` | 5 | Minutes between replication samples. |
| `proxmox_monitoring_pvesr_telemetry_minute` | from interval | Optional cron minute expression for replication. |
| `proxmox_monitoring_enable_zfs_capacity` | `true` | Enable capacity monitoring. Requires its URL. |
| `proxmox_monitoring_zfs_capacity_deadman_url` | "" | Caller-provided capacity heartbeat endpoint. |
| `proxmox_monitoring_zfs_capacity_interval` | 15 | Minutes between capacity samples. |
| `proxmox_monitoring_zfs_capacity_minute` | from interval | Optional cron minute expression for capacity. |
| `proxmox_monitoring_zfs_capacity_thresholds` | 50, 75, 85, 90, 94 | Ascending pool usage bands in percent. |
| `proxmox_monitoring_zfs_dataset_capacity_thresholds` | 85, 90, 95 | Ascending quota usage bands in percent. |
| `proxmox_monitoring_zfs_capacity_hysteresis_points` | 2 | Recovery clearance in percentage points. |
