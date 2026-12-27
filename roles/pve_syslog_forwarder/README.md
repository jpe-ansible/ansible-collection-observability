# pve_syslog_forwarder

Forward host logs with rsyslog. Set `pve_syslog_forwarder_target_host` to
the receiver. The role checks it before installing packages.

## Usage

```yaml
- hosts: all
  become: true
  collections:
    - jacobpevans.observability
  roles:
    - role: pve_syslog_forwarder
      pve_syslog_forwarder_target_host: "{{ log_receiver }}"
```

The `pve-health` rule sends events to port 524 and stops before the
catch-all on port 517. Set `pve_syslog_forwarder_health_port` and
`pve_syslog_forwarder_target_port` to distinct ports if you override them.
Health, ordinary logs, firewall drops and task files use separate disk-assisted
queues. Existing task files are read on first start.

See [defaults](defaults/main.yml) and [inputs](meta/argument_specs.yml).
