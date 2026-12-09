#!/usr/bin/env bash
# Source into other scripts. Loads GITLAB_TOKEN if unset.

if [[ -n "${GITLAB_TOKEN:-}" ]]; then
  return 0 2>/dev/null || exit 0
fi

config_file="${PERF_MEMORY_SCAN_CONFIG:-${HOME}/.config/ycmath-harmony/huawei-crash.env}"
if [[ -f "${config_file}" ]]; then
  while IFS= read -r line || [[ -n "${line}" ]]; do
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    [[ -z "${line}" || "${line}" == \#* || "${line}" != *=* ]] && continue
    key="${line%%=*}"
    value="${line#*=}"
    key="${key%"${key##*[![:space:]]}"}"
    value="${value#"${value%%[![:space:]]*}"}"
    value="${value%"${value##*[![:space:]]}"}"
    if [[ ${#value} -ge 2 ]]; then
      first="${value:0:1}"
      last="${value: -1}"
      if [[ "${first}" == "'" && "${last}" == "'" ]] || [[ "${first}" == '"' && "${last}" == '"' ]]; then
        value="${value:1:${#value}-2}"
      fi
    fi
    case "${key}" in
      GITLAB_TOKEN|GITLAB_HOST|GITLAB_SCHEME)
        export "${key}=${value}"
        ;;
    esac
  done < "${config_file}"
fi

if [[ -z "${GITLAB_TOKEN:-}" ]] && command -v security >/dev/null 2>&1; then
  GITLAB_TOKEN="$(security find-generic-password -a "$USER" -s "YCMathHarmony GitLab Token" -w 2>/dev/null || true)"
  export GITLAB_TOKEN
fi
