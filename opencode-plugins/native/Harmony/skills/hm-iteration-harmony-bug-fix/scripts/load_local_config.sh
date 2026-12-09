#!/usr/bin/env bash

config_file="${ITERATION_BUG_CONFIG:-${HOME}/.config/ycmath-harmony/iteration-bug-fix.env}"
if [[ ! -f "${config_file}" ]]; then
  return 0
fi

if [[ "$(uname -s)" == "Darwin" ]]; then
  mode="$(stat -f '%Lp' "${config_file}")"
else
  mode="$(stat -c '%a' "${config_file}")"
fi
if (( (8#${mode} & 8#077) != 0 )); then
  echo "ERROR: credential file must use mode 600: ${config_file}" >&2
  return 1
fi

while IFS= read -r line || [[ -n "${line}" ]]; do
  line="${line#"${line%%[![:space:]]*}"}"
  line="${line%"${line##*[![:space:]]}"}"
  [[ -z "${line}" || "${line}" == \#* || "${line}" != *=* ]] && continue
  key="${line%%=*}"
  value="${line#*=}"
  key="${key%"${key##*[![:space:]]}"}"
  value="${value#"${value%%[![:space:]]*}"}"
  value="${value%"${value##*[![:space:]]}"}"
  case "${key}" in
    FEISHU_ITERATION_BUG_WEBHOOK|GITLAB_TOKEN|GITLAB_HOST|GITLAB_SCHEME|\
    ITERATION_BUG_VERIFY_COMMAND)
      ;;
    *)
      continue
      ;;
  esac
  if [[ ${#value} -ge 2 ]]; then
    first="${value:0:1}"
    last="${value: -1}"
    if [[ "${first}" == "'" && "${last}" == "'" ]] ||
      [[ "${first}" == '"' && "${last}" == '"' ]]; then
      value="${value:1:${#value}-2}"
    fi
  fi
  export "${key}=${value}"
done < "${config_file}"
