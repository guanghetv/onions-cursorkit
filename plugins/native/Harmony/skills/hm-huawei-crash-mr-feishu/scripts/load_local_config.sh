#!/usr/bin/env bash

config_file="${HUAWEI_CRASH_CONFIG:-${HOME}/.config/ycmath-harmony/huawei-crash.env}"
if [[ ! -f "${config_file}" ]]; then
  return 0
fi

if [[ "$(uname -s)" == "Darwin" ]]; then
  mode="$(stat -f '%Lp' "${config_file}")"
else
  mode="$(stat -c '%a' "${config_file}")"
fi

if (( (8#${mode} & 8#077) != 0 )); then
  echo "ERROR: credential file must not be accessible by group/others: ${config_file} (mode ${mode})" >&2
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
    AGC_ACCOUNT|AGC_PASSWORD|AGC_CLIENT_ID|AGC_CLIENT_SECRET|GITLAB_TOKEN|FEISHU_WEBHOOK_URL|\
    FEISHU_CRASH_WEBHOOK|\
    AGC_APP_ID|AGC_API_ORIGIN|AGC_PROFILE_DIR|AGC_URL|\
    AGC_HAR_REGISTRY|AGC_APP_INSTALL_COMMAND|AGC_VERIFY_COMMAND|\
    GITLAB_HOST|GITLAB_SCHEME)
      ;;
    *)
      continue
      ;;
  esac

  if [[ ${#value} -ge 2 ]]; then
    first="${value:0:1}"
    last="${value: -1}"
    if [[ "${first}" == "'" && "${last}" == "'" ]] || [[ "${first}" == '"' && "${last}" == '"' ]]; then
      value="${value:1:${#value}-2}"
    fi
  fi

  export "${key}=${value}"
done < "${config_file}"
