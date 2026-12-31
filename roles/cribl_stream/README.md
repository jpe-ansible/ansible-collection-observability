# cribl_stream

Cribl Stream processes Edge events and forwards them to configured outputs.

## Requirements

Use Debian with Edge connectivity, sufficient CPU and memory, and a 100GB queue disk at `/opt/cribl/data`.

## Role Variables

### Key Variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `cribl_stream_service_state` | started | Service state |
| `cribl_stream_service_enabled` | true | Enable on boot |
| `cribl_stream_mode` | worker | Role in cluster |

### GitHub event delivery

Set `cribl_stream_github_events_enabled: true` for Grafana and the consumer. Each worker process groups
events for itself; the receiving workflow runs one job per repository at a time.

Keep `cribl_stream_github_actions_enabled` on. Supply `cribl_stream_github_events_queue_url` and
`cribl_stream_github_events_dispatch_repository` (owner/repository). The agent uses
`OPENBAO_APPROLE_CRIBL_GITHUB_EVENTS_ROLE_ID` and `OPENBAO_APPROLE_CRIBL_GITHUB_EVENTS_SECRET_ID`.
Set `cribl_stream_github_events_dlq_metric` to the VictoriaMetrics selector for
the dead-letter queue's `ApproximateNumberOfMessagesVisible`.

## Usage

### Basic Deployment

```yaml
- name: Deploy Cribl Stream
  hosts: cribl_stream_group
  roles:
    - jacobpevans.observability.cribl_stream
```

### Focused converges

Run a focused component against the Stream group and localhost:

```sh
ansible-playbook -i inventory/hosts.yml playbooks/site.yml \
  --tags <entry> --limit cribl_stream_group,localhost
```

| Entry tag | Work selected |
| --- | --- |
| `cribl_stream_install` | Packages, service user, tarball install or upgrade, and systemd setup |
| `cribl_stream_settings` | Worker sizing and system settings |
| `cribl_stream_inputs` | Inputs and OTLP listener proof |
| `cribl_stream_outputs` | Outputs configuration |
| `cribl_stream_pipelines` | Pipeline configuration and lookup tables |
| `cribl_stream_bmc_collector` | BMC collector, with pipeline configuration as a prerequisite |
| `cribl_stream_litellm_prices` | LiteLLM price collector, with outputs and pipelines as prerequisites |
| `cribl_stream_langfuse_experiments` | Langfuse evaluation results collector, with outputs and pipelines as prerequisites |
| `cribl_stream_github_actions` | GitHub Actions collectors, with outputs and pipelines as prerequisites |
| `cribl_stream_probe` | Read-only admin login probe; add `--extra-vars cribl_stream_admin_probe_only=true` |
| `cribl_stream_admin` | Admin credential rotation and verification |

Use `cribl_stream` for the full role. Run `cribl_stream_install` first on new guests.
Entry tags include shared checks and service convergence. Select `unpoller` and `cribl_packs` separately.

## Post-Installation Configuration

Configure Edge inputs and outputs in the Stream UI. Select the installed
`cc-stream-apple-mlx-metrics` and `cc-stream-cribl-internal-telemetry` packs with `pack:<pack-id>`.
Log inputs use `ansi_csi_strip` and Splunk HEC outputs use `secret_redaction`.

### Raw trace archive

With `cribl_stream_trace_archive_enabled: true` every span and every coding-tool
session event also goes to one S3-compatible bucket, before any leg drops, trims
or samples. The complete macOS log (sourcetype `macos:unified_log:all`) is stored
the same way as `kind=log` and never reaches Splunk. Credentials are masked;
nothing else changes. Finished files wait on
disk until the store takes them, and a full disk blocks instead of dropping.

`templates/outputs/s3_archive_path.yml.j2` is the only place that writes a path,
for this and every later object-storage destination. A path always has six
folders, then the machine that made the event and the Cribl machine:

```text
year=YYYY/month=MM/kind=<kind>/source=<tool>/instance=<instance>/day=DD/<host>-<cribl machine>-<id>.json.gz
```

A pipeline sets `__archive_kind`, `__archive_source`, `__archive_instance`
and `__archive_host`; `__archive_time` holds event time when it differs from
`_time`. Missing source or host becomes `unknown`; an event without an instance
identity uses `all`. Times are UTC.

To replay stored spans, collect the files with the `Cribl` event breaker, set
`__otlp` to `({type: 'traces', version: '1.3.1', extracted: true})` and send them
to any OTLP destination.

Set `cribl_stream_trace_archive_cold_enabled: true` to add an encrypted copy
through a local rclone S3 relay. It uses the same paths and pipelines and writes
to an existing bucket in `DEEP_ARCHIVE`. The relay listens only on loopback, runs
under its own system user and reads short-lived AWS credentials through its own
OpenBao login, which needs only the AWS role path. Set every
`cribl_stream_trace_archive_cold_*` value without a default; the relay key ID has
20 characters, its secret 40, and crypt password and salt are rclone-obscured.

Exactly one archive blocks. While the first archive is on, the cold copy drops
events when more than 100 finished files of one worker process wait or its disk
is full; with the first archive off, the cold copy blocks. A dropping or failing
cold copy raises the Grafana alert `trace-archive-cold-failing`. Its staging
folder, `state/outputs/staging-cold`, must be a mount of its own and holds a
whole day of files in normal use. Disabling the copy removes the relay, its
login and the output, and keeps files that were not uploaded.

### LLM span metrics (beta)

An optional Collector leg forwards original spans over OTLP/HTTP before the
trace-storage legs apply their transformations. Set
`cribl_stream_otel_collector_enabled: true` after receiver and export validation;
it defaults to false. Inventory derives `cribl_stream_otel_collector_url` from
the `clickhouse_group` application address and published `otel_traces_http`
port. The trace-only pipeline preserves IDs, timestamps, and resources.
Its bounded error queue drops on overflow so the trace-storage legs can
continue during a Collector outage. Disabling the flag removes its connection
and destination on converge. The pipeline registry excludes it when disabled;
an already deployed pipeline directory remains inert until explicit cleanup.
Collector-derived span and service-graph metrics still need live acceptance.

The OpenTelemetry input sends original spans to `otel_traces_to_metrics`
before the independent trace-storage legs apply sampling or trace-ID changes.
Native Aggregations emits per-window deltas for `llm_span_calls`,
`llm_span_errors`, `llm_span_input_tokens`, `llm_span_output_tokens`, and the
`llm_span_duration_seconds` histogram through the existing VictoriaMetrics
remote-write destination every 10 seconds. VictoriaMetrics combines these
samples into one-minute sums while retaining their metric names. Only spans
with `gen_ai.*` attributes qualify; labels are `service_name`, `agent`,
`tier`, `privacy_class`, `model`, `accelerator`, `system`, and `status`.
`agent_runs` counts root spans with an explicit agent tag and carries `agent`,
`tier`, and `status` labels. `automation_run_callbacks` counts the OpenHands automation
`automation.callback.received` span, one per finished run, labelled
`service_name` and `run_status` (`COMPLETED`, `FAILED` or `unknown`). Missing token usage is excluded from token sums.
Missing or invalid timing is excluded from the histogram while calls still
count. These are span counts, so nested agent and router spans can represent
the same inference request.

The generic S2S and Claude Code inputs also send `event=agent_launch` records through
`agent_launch_to_metrics`, emitting 10-second `agent_launch_events` deltas
labelled `source`, `executor`, `outcome`, and `tier` to the same remote-write
destination. The independent log connection keeps the original `index=llm`
events in Splunk.

After converge, capture the new pipeline's input and output during real LLM
calls and query VictoriaMetrics for `{__name__=~"llm_span_.*"}`. Confirm native
histogram serialization, including sum, count, and cumulative buckets through
`+Inf`, and verify the same original spans still reach the trace stores.

### Agent telemetry

The OpenTelemetry (OTEL) and Cribl-to-Cribl inputs fan extracted spans to
Langfuse, Phoenix, Splunk HTTP Event Collector (HEC), and Arize AX. Logs and
metrics retain their Splunk and VictoriaMetrics connections.

OTLP log records with resource attribute `service.name: local-agent` use the
existing `ai_usage` Splunk index and `otel:log` sourcetype. Splunk keeps
`agent`, `tier`, `privacy_class`, `model`, `accelerator`, `event`, `status`,
`exit`, `reason`, `score_name`, `score_value`, `secs`, `source`, `mode`,
`route`, and `run_id`; other record attributes are removed. Missing run tags
use the defaults in `defaults/main/41-agent-telemetry.yml`.

OTLP log records with an `ocsf.class_uid` attribute come from OpenShell. They
use the `ai_usage` index and the `openshell:ocsf` sourcetype.

Every OTEL leg adds `agent`, `tier`, `privacy_class`, `model`, `accelerator`,
`caller`, and `correlation_id` to the event attributes. Canonical attributes
take precedence over `litellm.metadata.*` aliases and top-level fields. Missing,
null, empty, or invalid values receive defaults from
`defaults/main/41-agent-telemetry.yml`: tier `2`, privacy class `private`, and
`unknown` for the remaining tags. Numeric tier strings become numbers.

Destination URLs and credentials are role inputs:

| Destination | URL variable | Authentication variables |
| --- | --- | --- |
| Langfuse | `cribl_stream_langfuse_url` | `cribl_stream_langfuse_public_key`, `cribl_stream_langfuse_secret_key` |
| Phoenix | `cribl_stream_phoenix_url` | `cribl_stream_phoenix_api_key` |
| Splunk HEC | `cribl_stream_splunk_hec_url` | `cribl_stream_splunk_hec_token` |
| Arize AX | `cribl_stream_arize_url` | `cribl_stream_arize_api_key`, `cribl_stream_arize_space_id` |

Arize inputs default to the `ARIZE_OTLP_ENDPOINT`, `ARIZE_API_KEY`, and
`ARIZE_SPACE_ID` environment variables. Required values fail closed when absent.
OTLP URL inputs are base URLs; the destination appends the signal path.

The Arize connection and output post-processing pipeline both accept only
extracted spans whose normalized `privacy_class` equals `public`. Native
Drop and Eval functions retain only the 7 canonical tags and span identifiers,
timing, kind, and status code. The projection resets the span name, resource,
and scope, and removes prompt, completion, message, event, link, host, address,
and resource identity attributes. The output adds no system fields and uses
verified TLS. [Cribl Eval](https://docs.cribl.io/stream/eval-function/) and the
[OTLP destination](https://docs.cribl.io/stream/destinations-otel/) define these native functions and output settings.

### Cribl Edge log audit

The 2026-11-06 source audit covers 35 roles: 1 source-supported Edge candidate
and 2 provisional containers. Effective logging settings and receipt in Stream
remain **UNKNOWN** for every row; source configuration does not prove delivery.

| Scope | Source configuration | Edge disposition |
| --- | --- | --- |
| `agent_sandbox` / Squid | Unmounted image-default `/var/log/squid/`. | 1 source-supported directory-level candidate. |
| Dify / `ssrf_proxy` | Same pinned Squid image; no log mount or redirect. | Provisional; pinned startup artifacts must confirm file-only output. |
| Dify / `agent_ssrf_proxy` | Same image and bounded inference. | Provisional; pinned startup artifacts must confirm file-only output. |
| Zammad | Native package files outside Docker. | No container Edge candidate. |
| Sim | Documented stdout; vendor Compose unavailable. | No file-only candidate established. |
| ClickHouse, SQL Server, Home Assistant, Homepage | Host-mounted log directories. | Prefer native host-file forwarding when needed. |
| Runner services | Host diagnostics and runtime files. | No additional container Edge justified. |
| Remaining audited containers | Explicit or inherited drivers; destinations vary or are UNKNOWN. | No additional Edge justified by current evidence. |

The candidate list is not exhaustive until UNKNOWN application destinations are
resolved. Exact Squid filenames and live behavior remain UNKNOWN. Runner
diagnostics have a host mount and rsyslog file input; Kubernetes runtime files
are host-visible, but runner diagnostic export remains UNKNOWN. Host mounts do
not establish collection or complete console output.

The sandbox evidence is in `roles/agent_sandbox/templates/squid.conf.j2` and
`roles/agent_sandbox/templates/docker-compose.yml.j2`. Its existing Edge inputs
cover session spools and the allowlist audit, not the Squid log directory.
Dify's [proxy configurations](https://github.com/jpe-ansible/ansible-homelab-ai/tree/develop/roles/dify_docker/templates)
support only a provisional inference: the
[Squid image documentation](https://hub.docker.com/r/ubuntu/squid) describes both
a file-log volume and Pebble logs. Inspect the pinned startup/configuration
artifacts before classifying either Dify proxy as file-only. Evaluate Squid's
native syslog/TCP access logging before adding Edge; establish cache/admin log
handling separately. Eligibility does not authorize deployment.

Zammad's package tasks are in `roles/zammad/tasks/main/elasticsearch_and_package.yml`;
[Zammad logging](https://docs.zammad.org/en/latest/appendix/privacy.html)
and [environment settings](https://docs.zammad.org/en/latest/appendix/environment-variables.html)
describe `/opt/zammad/log/` and native `RAILS_LOG_TO_STDOUT` output. Elasticsearch
also uses native file logs. [Sim observability](https://docs.sim.ai/platform/self-hosting/observability)
does not verify the pinned vendor Compose artifact; the local
[Compose override](https://github.com/jpe-ansible/ansible-homelab-ai/blob/develop/roles/sim_docker/templates/docker-compose.override.yml.j2)
sets images and data volumes without specifying logging. Sim's effective service
inventory, drivers, mounts, cron logging, and OTEL settings remain UNKNOWN;
documented app/realtime stdout and PostgreSQL workflow history do not resolve them.

Docker defaults in `roles/docker_engine/defaults/main.yml` declare journald for
this repository. Other role sources either declare journald explicitly or leave
the driver to the daemon; unavailable vendor configuration stays UNKNOWN.
Existing containers retain their driver until recreated. The daemon default
establishes neither application log destinations nor effective container drivers,
journald-to-rsyslog ingestion, or receipt in Stream. Keep non-file-only streams on
journald to rsyslog to Stream, or direct OTEL, with delivery verified separately.
Host-visible files can use the existing rsyslog imfile inputs, which default empty.
For a verified container-only file stream, record paths and rotation before
configuring a native Edge file source and Stream connection.
[Docker logging configuration](https://docs.docker.com/engine/logging/configure/)
describes that lifecycle.

### Grafana alert delivery

The HEC input sends Grafana alert envelopes to `grafana_alerts_ntfy`. The
pipeline creates one readable notification per envelope with the state, place,
summary, time and links for up to five shown alerts. Its topic is `critical` if
any shown alert is critical, `info` for alerts that open no ticket and for
recoveries, and `alert` for the rest and for unreadable events. The title is the name of the alert,
and the tag `observability` names the area; the ticket bridge finds the ticket by
both. The tag `white_check_mark` marks a full recovery and closes the ticket. A
`warning` without the label `ntfy: "true"` carries `no-zammad` and opens no ticket.

Critical Nautobot drift events use the same pipeline and the `observability` topic.
Their message includes the missing and extra counts, up to five names from each
list, and the tag drift count. Other drift severities and unreadable drift
events do not produce hub notifications.

The `ntfy_grafana_alerts` output publishes the event topic, title, message,
priority, tags and click link as JSON to the configured notification hub.

### Vikunja task events

`cribl_stream_vikunja_task_events_enabled` defaults to false. When enabled, the
HTTP source accepts one Basic sign-on built from `VIKUNJA_TASK_EVENTS_PASSWORD`, routes compact
project task events to a dedicated Splunk HEC destination, keeps event time,
actor, task and project IDs, and trims task titles and comment text to 200
characters. `service_ports.vikunja_task_events` supplies the listener port. The
pipeline's suppress function turns the 20 MiB daily cap into an hourly event
count (cap / 24 / 2,048 bytes per event) and drops events past it. The count
is per worker process.

## Tasks

- Install Cribl Stream package
- Ensure service is running
- Configure persistent queue location
- Set up processing node mode
- Collect LiteLLM's official model price file daily as one small Splunk event
  per model with both base rates

## Admin Login Checks

`--tags cribl_stream_admin` makes one vendor-default login attempt and reports
only its HTTP status. If the default is accepted, the role rotates it to the
configured managed credential and verifies that credential.

For a read-only follow-up, use
`--tags cribl_stream_admin_probe --extra-vars cribl_stream_admin_probe_only=true`.
It makes one vendor-default attempt, reports only its HTTP status, and verifies
the configured credential without changing files or restarting Cribl.

## Handlers

- `restart cribl stream`: Restart the Cribl Stream service
