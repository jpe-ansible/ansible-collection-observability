# ntfy_unit_failure

Installs the `ntfy-unit-failure@.service` template systemd unit and deploys
`OnFailure=` drop-in overrides for opted-in services so unit failures send an
alert to ntfy.

## Requirements

- Debian (bookworm, trixie) or Ubuntu (jammy, noble) with systemd
- `apt` package manager (`curl` is installed when services are listed)
- Environment variable `PROXMOX_SUBDOMAIN` (unless `ntfy_unit_failure_ntfy_url`
  is overridden)

## Example

```yaml
- hosts: all
  become: true
  roles:
    - role: jacobpevans.observability.ntfy_unit_failure
      vars:
        ntfy_unit_failure_services:
          - my-service
```

## Variables

See [meta/argument_specs.yml](meta/argument_specs.yml) and
[defaults/main.yml](defaults/main.yml).
