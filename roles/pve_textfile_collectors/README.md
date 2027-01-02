# pve_textfile_collectors

Install six systemd timers for the node exporter textfile directory. Each collector writes to a temporary file,
then renames it into place. A failed command reports a zero success metric. Disabled timers stop.
The transaction group collector keeps the last 100 completed groups. The pool collector excludes snapshots
and limits dataset metrics to root pool datasets, pool roots, first-level children, replicas and guest disks.

## Usage

```yaml
- hosts: all
  become: true
  collections:
    - jacobpevans.observability
  roles:
    - role: pve_textfile_collectors
```

## Inputs

| Variable | Default | Purpose |
| --- | --- | --- |
| `pve_textfile_collectors_script_dir` | /usr/local/lib/pve-textfile-collectors | Directory for executable collectors. |
| `pve_textfile_collectors_textfile_dir` | exporter directory | Destination for atomic metric files. |
| `pve_node_exporter_textfile_collector_dir` | /var/lib/node_exporter/textfile_collector | Shared exporter destination. |
| `pve_textfile_collectors_timeout_seconds` | 20 | Time limit per external command. |
| `pve_textfile_collectors_txg_root` | /proc/spl/kstat/zfs | Root of transaction group statistics. |
| `pve_textfile_collectors_zpool_command` | zpool | Pool statistics command. |
| `pve_textfile_collectors_zfs_command` | zfs | Dataset statistics command. |
| `pve_textfile_collectors_awk_command` | awk | Text processing command. |
| `pve_textfile_collectors_date_command` | date | Timestamp conversion command. |
| `pve_textfile_collectors_corosync_cmapctl_command` | corosync-cmapctl | Corosync link statistics command. |
| `pve_textfile_collectors_corosync_quorumtool_command` | corosync-quorumtool | Quorum command. |
| `pve_textfile_collectors_ha_manager_command` | ha-manager | High availability status command. |
| `pve_textfile_collectors_zfs_dataset_include_regexes` | see defaults | Bounded selection of filesystems and volumes. |
| `pve_textfile_collectors_zfs_growth_threshold_gib` | 10 | Daily growth threshold in GiB for root pool datasets. |
| `pve_textfile_collectors_collectors` | six enabled | Collector names with interval_seconds and enabled. |

## Metrics

| Metric | Labels | Description |
| --- | --- | --- |
| `pve_textfile_success` | `script` | Whether every command succeeded for a collector. |
| `pve_textfile_duration_seconds` | `script` | Collector execution duration in seconds. |
| `pve_zpool_scan_state` | `pool` | Scan state: none `0`, scanning `1`, finished `2`, canceled or paused `3`. |
| `pve_zpool_scan_pct` | `pool` | Percentage of the current scan completed. |
| `pve_zpool_scan_errors` | `pool` | Errors reported by the most recent scan. |
| `pve_zpool_scan_end_time_seconds` | `pool` | Unix time when the most recent scan ended, or zero. |
| `pve_zpool_health` | `pool`, `state` | Current ZFS pool health state. |
| `pve_zpool_device_state` | `pool`, `device`, `state` | State of each device. A hot spare in use has two rows: its vdev state, and `INUSE` as a spare. |
| `pve_zpool_read_ops` | `pool` | Read operations per second. |
| `pve_zpool_write_ops` | `pool` | Write operations per second. |
| `pve_zpool_read_bytes` | `pool` | Read bytes per second. |
| `pve_zpool_write_bytes` | `pool` | Write bytes per second. |
| `pve_zpool_wait_seconds` | `pool`, `op`, `kind` | ZFS I/O wait seconds; `op` is read or write and `kind` is total, disk, syncq, or asyncq. |
| `pve_zfs_txg_sync_seconds` | `pool`, `quantile` | Transaction group sync time for quantiles `0.5`, `0.9`, `0.99`, and `max`. |
| `pve_zfs_txg_dirty_bytes` | `pool` | Dirty bytes in the latest committed transaction group. |
| `pve_zpool_size_bytes` | `pool` | Total size of a ZFS pool in bytes. |
| `pve_zpool_alloc_bytes` | `pool` | Allocated bytes in a ZFS pool. |
| `pve_zpool_free_bytes` | `pool` | Free bytes in a ZFS pool. |
| `pve_zpool_frag_percent` | `pool` | Fragmentation percentage of a ZFS pool. |
| `pve_zpool_cap_percent` | `pool` | Capacity percentage of a ZFS pool. |
| `pve_zfs_dataset_used_bytes` | `pool`, `dataset` | Bytes used by a ZFS dataset or volume. |
| `pve_zfs_dataset_used_by_dataset_bytes` | `pool`, `dataset` | Bytes used by the dataset itself. |
| `pve_zfs_dataset_used_by_snapshots_bytes` | `pool`, `dataset` | Bytes used by snapshots of the dataset. |
| `pve_zfs_dataset_used_by_refreservation_bytes` | `pool`, `dataset` | Bytes used to satisfy the dataset refreservation. |
| `pve_zfs_dataset_available_bytes` | `pool`, `dataset` | Bytes available to the dataset and its children. |
| `pve_zfs_dataset_growth_threshold_bytes` | `pool` | Configured per-dataset growth alert threshold in bytes. |
| `pve_corosync_link_connected` | `peer`, `link` | Whether a Corosync link is connected. |
| `pve_corosync_link_latency_avg_microseconds` | `peer`, `link` | Average Corosync link latency in microseconds. |
| `pve_corosync_link_latency_max_microseconds` | `peer`, `link` | Maximum Corosync link latency in microseconds. |
| `pve_corosync_quorate` | none | Whether the Corosync cluster has quorum. |
| `pve_corosync_votes` | `kind` | Corosync votes for expected, total, or quorum. |
| `pve_ha_quorum_ok` | none | Whether the HA manager reports quorum OK. |
| `pve_ha_master_active` | `node` | Whether the HA master is active. |
| `pve_ha_fencing_armed` | none | Whether HA fencing is armed. |
| `pve_ha_lrm_state` | `node`, `state` | State reported by a local resource manager. |
| `pve_ha_service_state` | `sid`, `node`, `state` | State reported by an HA service. |

The Corosync collector emits no Corosync samples and reports success when the
Corosync command tools are absent.
The HA collector emits no HA samples and reports success when the `ha-manager`
command is absent.
