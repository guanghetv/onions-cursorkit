# shellcheck shell=bash
# Source from orchestration scripts. A non-zero exit does not send Feishu.
# The agent sends one notification only when the whole task stops.

_AGC_TRAP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"

if [[ -z "${AGC_SKILL_NOTIFY_SENT_FILE:-}" ]]; then
  AGC_SKILL_NOTIFY_SENT_FILE="$(mktemp "${TMPDIR:-/tmp}/agc_skill_notify_sent.XXXXXX")"
  export AGC_SKILL_NOTIFY_SENT_FILE
  AGC_OWN_NOTIFY_SENT_FILE=1
else
  export AGC_SKILL_NOTIFY_SENT_FILE
  AGC_OWN_NOTIFY_SENT_FILE=0
fi

if [[ -z "${AGC_SKILL_BLOCKED_STAGE:-}" ]]; then
  AGC_SKILL_BLOCKED_STAGE="$(basename "${BASH_SOURCE[1]:-${0}}")"
fi

agc_skill_blocked_on_exit() {
  if [[ "${AGC_OWN_NOTIFY_SENT_FILE:-0}" -eq 1 ]]; then
    rm -f "${AGC_SKILL_NOTIFY_SENT_FILE}"
  fi
  return 0
}

agc_skill_blocked_exit_handler() {
  local code=$?
  agc_skill_blocked_on_exit "${code}"
}

if [[ "${AGC_SKILL_INSTALL_EXIT_TRAP:-1}" == "1" ]]; then
  trap 'agc_skill_blocked_exit_handler' EXIT
fi
