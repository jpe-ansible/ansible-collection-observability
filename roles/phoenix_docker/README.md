# phoenix_docker

Runs [Arize Phoenix](https://github.com/Arize-ai/phoenix) with Postgres and a Postgres exporter in Docker Compose.

- Dumps the database before a change.
- Creates the signing secret in the secret store on the first run; a stored value is never replaced.
- Offers single sign-on only when `phoenix_docker_oidc_client_secret` is set.

The variables are in `meta/argument_specs.yml` and `defaults/main.yml`.

```yaml
- hosts: phoenix_group
  become: true
  roles:
    - role: jacobpevans.observability.phoenix_docker
```
