# shellcheck shell=bash
# Keep only the scheme and the host name of each address in the log of ntfy-to-slack.
exec sed -E -u 's#(https?://)([^/:\\[:space:]"]+)[^\\[:space:]"]*#\1\2#g'
