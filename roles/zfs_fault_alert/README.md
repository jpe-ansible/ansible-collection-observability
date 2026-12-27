# zfs_fault_alert

Install one ZED watcher per selected event subclass. Each matching checksum error and each delay at or
above the threshold publishes a high-priority notification for the selected pool.

The timer separately checks the ZED journal for missed events. Initial installation seeds a journal cursor.
If delivery fails the next poll retries the same window. The deployment check calls the health endpoint
without publishing. It does not verify publish permission.

Supply the pool and topic URL when enabling alerts. A blank token removes any saved token.
Disabling the role stops the timer and removes its units, dispatch scripts and token directory.
The journal cursor stays on disk.

## Usage

```yaml
- hosts: all
  roles:
    - role: zfs_fault_alert
      zfs_fault_alert_enabled: true
      zfs_fault_alert_pool: "{{ watched_pool }}"
      zfs_fault_alert_ntfy_url: "{{ notification_topic }}"
```

## Inputs

| Variable | Default | Purpose |
| --- | --- | --- |
| `zfs_fault_alert_enabled` | false | Install the watcher or disarm it when false. |
| `zfs_fault_alert_zed_subclasses` | checksum, delay | Event subclasses handled by the watcher. |
| `zfs_fault_alert_pool` | "" | Exact pool name required when enabled. |
| `zfs_fault_alert_delay_threshold_ms` | 30000 | Minimum delay that triggers a notification in milliseconds. |
| `zfs_fault_alert_missed_events_check_interval` | 2min | Systemd interval for the journal poller. |
| `zfs_fault_alert_ntfy_url` | "" | Topic URL required when enabled. |
| `zfs_fault_alert_ntfy_token` | "" | Optional bearer token for the topic. |
