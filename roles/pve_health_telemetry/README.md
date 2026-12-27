# pve_health_telemetry

Run after `pve_syslog_forwarder`. The role installs a hardened oneshot service and timer, starts a sample
and checks the journal fields outside check mode. Set the same tag for the sampler and the forwarding rule.

Supply guest records as dictionaries under `containers`, `vms`, `docker_vms` and `splunk_vm`, each record with a `vmid`.
Only IDs and types enter the map. An empty inventory leaves an existing map untouched. Without a map,
the mismatch field is unknown (-1). A guest ID with archives of both types still raises a critical sample.
These checks identify what was backed up. They do not verify restoration.

## Usage

```yaml
- hosts: all
  become: true
  collections:
    - jacobpevans.observability
  roles:
    - role: pve_syslog_forwarder
      pve_syslog_forwarder_target_host: "{{ log_receiver }}"
    - role: pve_health_telemetry
      pve_health_telemetry_inventory: "{{ guest_records }}"
```

## Inputs

| Variable | Default | Purpose |
| --- | --- | --- |
| `pve_health_telemetry_manage` | true | Compatibility setting for callers that select the role. |
| `pve_health_telemetry_tag` | pve-health | Journal tag for samples. |
| `pve_syslog_forwarder_health_tag` | pve-health | Matching health route tag. |
| `pve_health_telemetry_script_path` | /usr/local/bin/pve-health.sh | Installed sampler. |
| `pve_health_telemetry_interval` | 60s | Time between samples. |
| `pve_health_telemetry_dstate_settle_seconds` | 5 | Seconds between blocked task samples. |
| `pve_health_telemetry_dstate_alert_threshold` | 2 | Persistent blocked tasks for critical severity. |
| `pve_health_telemetry_expected_clocksource` | tsc | Expected kernel clock source. |
| `pve_health_telemetry_temp_critical_ambient_c` | 40 | Critical ambient temperature in Celsius. |
| `pve_health_telemetry_temp_critical_die_c` | 90 | Critical die temperature in Celsius. |
| `pve_health_telemetry_fan_count_expected` | 0 | Expected reporting fans. Zero disables the count check. |
| `pve_health_telemetry_backup_check` | true | Check archive type changes and identity mismatches. |
| `pve_health_telemetry_backup_dirs` | /var/lib/vz/dump | Directories containing vzdump archives. |
| `pve_health_telemetry_identity_map_path` | /etc/pve-health/guest-identity.map | Guest ID and type map. |
| `pve_health_telemetry_inventory` | {} | Published guest records indexed by family and name. |
