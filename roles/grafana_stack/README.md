# grafana_stack

Grafana OSS + VictoriaMetrics single-node as a single Docker-in-LXC compose
stack (one project, two services, both host networking). The AI coding-agent
observability backend — contract in terraform-proxmox
`docs/AI_OBSERVABILITY.md`.

- **VictoriaMetrics** receives Prometheus `remote_write` from the stream
  pipeline and is the default Grafana datasource (provisioned, uid
  `victoriametrics`). Retention defaults to 2y;
  `-opentelemetry.usePrometheusNaming` keeps OTLP-originated metric names in
  the Prometheus form the dashboards query.
  Cribl's `agent_launch_events` window deltas are summed into one-minute
  samples with their metric name and labels retained, alongside the span metrics.
- LiteLLM prices is a non-default Infinity datasource (uid litellm-prices) for
  the public model price JSON. It is enabled by default and limits requests to
  [raw.githubusercontent.com](https://raw.githubusercontent.com).
- **ClickHouse** is opt-in through `grafana_stack_clickhouse_enabled` (default
  `false`). It provisions uid `clickhouse` for Langfuse scores and the
  per-harness conversation tables through the official ClickHouse plugin.
  The endpoint uses the inventory's `clickhouse` tag and `clickhouse_http`
  service port. The existing read-only `grafana` user password comes from the
  OpenBao ClickHouse domain, read only when enabled for an in-scope Grafana
  consumer. Grafana-only runs read only the reader's KV document and retain
  only `GRAFANA_PASSWORD`; missing inputs stop enabled provisioning. The
  datasource file is readable only by the Grafana container user, and its
  password is stored in `secureJsonData`. Disabling removes the datasource
  and its stored credentials through `deleteDatasources`. The deletion entry
  is also emitted before first enablement, when it is harmless.
- **Grafana** is Traefik-fronted (Authelia-gated vhost); dashboards and the
  datasources are file-provisioned read-only, so the UI carries no hand-built
  state and rebuilds clean. The admin password is generated on first converge
  and persisted (homarr-style decide/persist pattern).
- The `grafana-llm-app` plugin is file-provisioned for alert and
  panel explanations. Its Base and Large mappings use the router's `small` and
  `medium` models; `grafana_llm_router_key` reaches Grafana through the
  protected `grafana_stack_llm_router_env_file`.

Plugins in `grafana_stack_plugin_ids` install from the object-storage mirror
at `grafana_stack_plugin_mirror_base_url`, using the versions pinned in its
`manifest.json`. They install before Grafana starts through
[`preinstall_sync`](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/#preinstall_sync),
then Grafana loads their file provisioning. Automatic plugin updates are off
through `GF_PLUGINS_PREINSTALL_AUTO_UPDATE: "false"`. Plugins absent from the
manifest are skipped and reported; an unavailable manifest skips all plugins.

Ports come from the tofu `service_ports` constants
(`grafana_web`/`victoriametrics`) with upstream defaults as fallback. Docker
and its shared `daemon.json` renderer come from the `docker_engine` meta
dependency; this role does not write the file.

Dashboards come from
[`jpe-siem-observability/grafana-dashboards`](https://github.com/jpe-siem-observability/grafana-dashboards)
at the release tag in `grafana_stack_dashboards_version` (Renovate bumps it).
The role extracts that release's `dashboards/*.json` into the provisioned
dashboard directory; add or change a dashboard in that repository, not here.

Skipped: grafana.com dashboard 24641 ("OpenAI Codex (VictoriaStack)") — every
panel in it queries a logs or traces datasource (VictoriaLogs / Jaeger); none
of its panels query Prometheus-compatible metrics, so remapping it to
`victoriametrics` would ship a dashboard where 100% of panels error rather
than populate.

## AI alert rules and delivery

`templates/alerting/rules-ai.yml.j2` provisions four Grafana-managed rules in
the `ai-observability` group. Grafana sends notifications to the Cribl Stream
HEC input, where JSON Unroll emits one Splunk event per `alerts` item while
retaining the webhook's top-level fields. Splunk can extract each nested
alert's `status`, `labels.alertname`, `startsAt`, `endsAt`, and `fingerprint`
from the JSON. Before
the verified cutover flag is set, Grafana alerts use the direct webhook; after
it is set, Cribl routes them through the ntfy push relay to the hub while
retaining the unrolled alert events in Splunk. Notification groups use
`grafana_folder`, `alertname`, and `severity`; every repeat is 24h; a new
group still notifies after the 30s group wait.

- `llm-router-down`: Prometheus `up{job="llm_router"}` is zero or missing.
- `llm-judge-failing`: the MacBook Cribl Edge judge Process Set has not
  reported `judge_process_start_time_seconds` to VictoriaMetrics for six
  minutes.
- `hermes-llm-failures`: Hermes virtual keys in VictoriaMetrics returned
  server errors over 15 minutes.
- `zdr-key-non-zdr-model`: a key in `grafana_stack_alert_zdr_only_keys`
  requested a model in `grafana_stack_alert_zdr_false_models`.

`templates/alerting/rules-ai-efficiency.yml.j2` provisions ten info rules and three
alert rules in the `ai-efficiency` group. They read the Claude session, Claude and
Codex usage and agent launch series: context per message, startup context by
repository, tool output, main-session tokens per finished delegate, launch success,
refusals, background share, Codex input per turn, a lane that keeps failing, and
subscription use. Each limit and severity sits beside its rule in the template.
The Codex limit reset and agent week reset rules evaluate every 10 minutes
without a hold. Set `grafana_stack_ai_news_slack_channel` to a Slack channel ID
to send only those two alerts to the `ai-news-slack` contact point; it defaults
to empty, which leaves them on the existing general alert route.

`templates/alerting/rules-phoenix.yml.j2` provisions one alert and one info rule in
the `phoenix-database` group: `phoenix-postgres-exporter-down` checks the
`phoenix_postgres` scrape and `pg_up`; `phoenix-postgres-long-transaction`
checks the oldest transaction age against
`grafana_stack_alert_phoenix_postgres_max_transaction_seconds` (600 seconds by
default).

`templates/alerting/rules-git-mirror.yml.j2` provisions one alert and one info rule
in the `git-mirror-sync` group: `git-mirror-sync-stale` checks the last successful
sync age against 12 hours, and `git-mirror-sync-failed` checks the sync status.
The group is rendered only when inventory contains a host in
`git_mirror_group`; both rules keep `noDataState: Alerting` so a deployed mirror
that goes silent still alerts.
Both require the condition to hold for 15 minutes.

A receiver API request sends a sample alert with its rule title. It checks
the notification path without stopping a target or evaluating the metric
expression.

```sh
GRAFANA_URL="$GRAFANA_URL" GRAFANA_API_TOKEN="$GRAFANA_API_TOKEN" \
GRAFANA_ALERT_CRIBL_HEC_URL="$GRAFANA_ALERT_CRIBL_HEC_URL" \
SPLUNK_HEC_TOKEN="$SPLUNK_HEC_TOKEN" \
  tests/alerts/fire-ai-alert.sh router-down

GRAFANA_URL="$GRAFANA_URL" GRAFANA_API_TOKEN="$GRAFANA_API_TOKEN" \
GRAFANA_ALERT_CRIBL_HEC_URL="$GRAFANA_ALERT_CRIBL_HEC_URL" \
SPLUNK_HEC_TOKEN="$SPLUNK_HEC_TOKEN" \
  tests/alerts/fire-ai-alert.sh judge-down

GRAFANA_URL="$GRAFANA_URL" GRAFANA_API_TOKEN="$GRAFANA_API_TOKEN" \
GRAFANA_ALERT_CRIBL_HEC_URL="$GRAFANA_ALERT_CRIBL_HEC_URL" \
SPLUNK_HEC_TOKEN="$SPLUNK_HEC_TOKEN" \
  tests/alerts/fire-ai-alert.sh hermes-failure
```

## Installation

Included via `requirements.yml`/`meta/main.yml` like any other role in this
collection; not installed standalone. Add it to a play's `roles:` list.

## Usage

```yaml
- hosts: grafana_group
  roles:
    - jacobpevans.observability.grafana_stack
```

## Data on a separate disk

`grafana_stack_vm_data` (metrics) and `grafana_stack_grafana_data` (Grafana) each take a volume name or the absolute
path of a mounted disk. The role stops when such a path is not a mount point. Move one store at a time, metrics first:

1. Mount the disk at the target path, for example `/mnt/vm-data`.
2. Find the volume with `docker volume ls`; its name ends in `vm-data`. The disk needs more free space than the volume
   uses.
3. In the stack directory, run `docker compose stop victoriametrics`. Until step 5 is done, nothing may converge this
   role, because that starts the container again. Samples sent meanwhile depend on the sender's own buffer.
4. Copy the data:

   ```sh
   rsync -aHAX --numeric-ids "$(docker volume inspect -f '{{ .Mountpoint }}' NAME)/" /mnt/vm-data/
   ```

5. Set `grafana_stack_vm_data: /mnt/vm-data` and converge.
6. Query a metric over a range before the move with `GET /api/v1/query_range`, then check that new samples arrive.

For Grafana, use the service `grafana`, the volume that ends in `grafana-data` and `grafana_stack_grafana_data`.

Way back: remove the variable and converge. The old volume is unchanged and lacks only what arrived since the move.
Remove it only after the new disk has worked for several days.

## Dashboard metric sources

The provisioned dashboards read two families of metrics:

- `claude_code_*` — emitted by the coding agent's own metrics exporter.
- `claude_jsonl_*` — emitted by a collector that runs on workstations, not on
  the host this role configures. It reads local session logs for the
  fields the exporter does not report: the ephemeral cache TTL split, thinking
  tokens, subagent attribution, and injected-context volume by kind.

The collector is installed by the workstation configuration, so it lives there
rather than here — a file this repository ships but cannot install would be a
trap for whoever tries to deploy it. Renaming a `claude_jsonl_*` metric
therefore touches two repositories; the panel descriptions name every metric
they depend on so the contract is greppable from this side.

A dashboard whose panels read `No data` for `claude_jsonl_*` series means the
collector is not running or not reaching the store; the `claude_code_*` panels
are unaffected and still populate.
