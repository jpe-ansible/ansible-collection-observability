# ntfy Docker role

## Semaphore message template

The role ships the named ntfy message template `semaphore`, deployed to
`config/templates/semaphore.yml` and mounted read-only at `/etc/ntfy/templates`.
A Slack-format webhook POSTs to `<topic>?template=semaphore` and ntfy renders
the body's attachment titles and texts as the message at high priority.

## Terrakube message template

The template `terrakube` is deployed the same way. A Terrakube webhook POSTs to
`<topic>?template=terrakube`, and ntfy renders the workspace, the result, the
link to the run and the first 300 characters of the reason.

## Zammad alert subscriber

The subscriber uses a stable key derived from topic and title. It records the first
firing as the ticket's opening article, suppresses unchanged firing repeats
until the configured interval, and includes the suppressed count and start time
in the next article. Tag or priority changes append immediately. A resolved
message appends its article and closes a ticket only when the bridge's
ntfy-zammad-managed tag is present and the ticket number is not denied.

Repeat state is written atomically to ntfy_docker_zammad_state_dir, the
persistent host directory already used by the subscriber spool. It survives
subscriber restarts. The state also holds the id of the alert's ticket, so a
recovery finds it at once; the search is used when no id is stored or that
ticket no longer fits. The bridge relies on the managed tag rather than reading
ticket articles, which avoids loading large incident histories.

Role variables:

- ntfy_docker_zammad_repeat_interval_seconds: unchanged firing interval in
  seconds before another article is appended; default 3600. Set to 0 to append
  every firing.
- ntfy_docker_zammad_close_denylist: ticket numbers the bridge never closes;
  default ['1000854'].
- ntfy_docker_zammad_state_dir: persistent directory for spool and repeat
  state; default /var/lib/ntfy-zammad.
