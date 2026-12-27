# pve_node_exporter

Install pinned node_exporter and zfs_exporter services on Debian. Both bind to
the default IPv4 address. The role requires gathered architecture and default
IPv4 facts, even when you override the bind address.

## Usage

```yaml
- hosts: all
  become: true
  collections:
    - jacobpevans.observability
  roles:
    - role: pve_node_exporter
      pve_node_exporter_zfs_exporter_snapshot_collector: true
      pve_node_exporter_zfs_exporter_snapshot_excludes: ['@temporary$']
```

The defaults enable both textfile directories, packaged hardware timers and
ZFS dataset metrics. Snapshot metrics are opt-in. Each snapshot exclusion
must contain `@` so it cannot match a live dataset.

Both downloads use the release SHA256 manifest by default. An empty
`pve_node_exporter_checksum` omits the node_exporter check. The enabled
ZFS exporter always requires a checksum. See [defaults](defaults/main.yml)
and [inputs](meta/argument_specs.yml).
