#!/usr/bin/env bash
# 复制 NativeSkills 到固定位置；安装 Cursor Plugin，并把 skills / commands / rules / hooks 软链到全局 Cursor。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HARMONY_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_REPO="$(cd "${HARMONY_DIR}/.." && pwd)"

DEST_REPO="${NATIVE_SKILLS_HOME:-${HOME}/Documents/NativeSkills}"
CURSOR_PLUGIN_DIR="${CURSOR_PLUGIN_DIR:-${HOME}/.cursor/plugins/local}"
CURSOR_SKILLS_DIR="${CURSOR_SKILLS_DIR:-${HOME}/.cursor/skills}"
CURSOR_COMMANDS_DIR="${CURSOR_COMMANDS_DIR:-${HOME}/.cursor/commands}"
CURSOR_RULES_DIR="${CURSOR_RULES_DIR:-${HOME}/.cursor/rules}"
CURSOR_HOOKS_DIR="${CURSOR_HOOKS_DIR:-${HOME}/.cursor/hooks}"
CURSOR_HOOKS_JSON="${CURSOR_HOOKS_JSON:-${HOME}/.cursor/hooks.json}"
PLUGIN_NAME="ycmath-harmony"
REPLACE_EXISTING=false
SKIP_COPY=false
SKIP_LINK=false
DRY_RUN=false

usage() {
  cat <<'EOF'
Usage: ./Harmony/scripts/install.sh [options]

把当前 NativeSkills 工程复制到 ~/Documents/NativeSkills，然后：
1. 把 Harmony Cursor Plugin 软链到 ~/.cursor/plugins/local/ycmath-harmony
   （加载 commands / hooks / rules / skills）
2. 再把 Harmony/skills/* 软链到 ~/.cursor/skills
   （Agent 个人 Skill 发现路径，确保立刻可用）
3. 再把 Harmony/commands/*.md 软链到 ~/.cursor/commands
   （全局斜杠命令发现路径，确保立刻可用）
4. 再把 Harmony/rules/*.mdc 软链到 ~/.cursor/rules
5. 再把 Harmony/hooks/*.sh 软链到 ~/.cursor/hooks，并把 hooks.json 合并进 ~/.cursor/hooks.json
   （不覆盖本机已有钩子）

Options:
  --replace-existing  覆盖非法目标仓或冲突的同名插件 / skill / command / rule / hook
  --skip-copy         不复制工程，只安装软链
  --skip-link         只复制工程，不改 Cursor 配置
  --dry-run           只打印计划，不写盘
  -h, --help          帮助

Environment:
  NATIVE_SKILLS_HOME    目标工程路径（默认 ~/Documents/NativeSkills）
  CURSOR_PLUGIN_DIR     Cursor 本地插件目录（默认 ~/.cursor/plugins/local）
  CURSOR_SKILLS_DIR     Cursor 个人 skills 目录（默认 ~/.cursor/skills）
  CURSOR_COMMANDS_DIR   Cursor 个人 commands 目录（默认 ~/.cursor/commands）
  CURSOR_RULES_DIR      Cursor 个人 rules 目录（默认 ~/.cursor/rules）
  CURSOR_HOOKS_DIR      Cursor 个人 hooks 脚本目录（默认 ~/.cursor/hooks）
  CURSOR_HOOKS_JSON     Cursor 全局 hooks 配置（默认 ~/.cursor/hooks.json）
EOF
}

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --replace-existing) REPLACE_EXISTING=true ;;
    --skip-copy) SKIP_COPY=true ;;
    --skip-link) SKIP_LINK=true ;;
    --dry-run) DRY_RUN=true ;;
    -h|--help) usage; exit 0 ;;
    *)
      echo "ERROR: unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
  shift
done

resolve_path() {
  python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$1"
}

relpath_from() {
  python3 -c 'import os, sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))' "$1" "$2"
}

merge_hooks_json() {
  python3 - "$1" "$2" "$3" "$4" <<'PY'
import json, os, sys

plugin_path, global_path, hooks_dir, dry_run = sys.argv[1:5]
dry = dry_run == "true"

def load(path):
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"version": 1, "hooks": {}}

plugin = load(plugin_path)
global_cfg = load(global_path)
plugin_hooks = plugin.get("hooks") or {}
global_hooks = global_cfg.setdefault("hooks", {})
global_cfg.setdefault("version", 1)


def rewrite(entry):
    out = dict(entry)
    cmd = out.get("command")
    if isinstance(cmd, str) and (cmd.startswith("./hooks/") or cmd.startswith("hooks/")):
        out["command"] = os.path.join(hooks_dir, os.path.basename(cmd))
    return out


def key_of(entry):
    if "prompt" in entry:
        return ("prompt", str(entry.get("prompt", ""))[:120])
    return ("command", os.path.basename(str(entry.get("command", ""))), str(entry.get("matcher", "")))


existing = set()
for event, items in global_hooks.items():
    for item in items or []:
        existing.add((event, key_of(item)))

added = 0
for event, items in plugin_hooks.items():
    bucket = global_hooks.setdefault(event, [])
    for item in items or []:
        rewritten = rewrite(item)
        k = (event, key_of(rewritten))
        if k in existing:
            continue
        bucket.append(rewritten)
        existing.add(k)
        added += 1

if added == 0:
    print(f"OK      hooks.json already contains plugin hooks")
elif dry:
    print(f"DRY-RUN: would merge {added} hook(s) into {global_path}")
else:
    os.makedirs(os.path.dirname(global_path) or ".", exist_ok=True)
    with open(global_path, "w", encoding="utf-8") as f:
        json.dump(global_cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"MERGED  {added} hook(s) -> {global_path}")
sys.exit(0)
PY
}

link_or_update() {
  local target="$1"
  local want="$2"
  local want_link="$3"
  local label="$4"

  if [[ -L "${target}" ]]; then
    local current current_real want_real
    current="$(readlink "${target}")"
    current_real="$(resolve_path "${target}" 2>/dev/null || true)"
    want_real="$(resolve_path "${want}")"
    if [[ "${current_real}" == "${want_real}" && "${current}" == "${want_link}" ]]; then
      echo "OK      ${label} -> ${want_link}"
      unchanged=$((unchanged + 1))
      return
    fi
    if [[ "${DRY_RUN}" == "true" ]]; then
      echo "DRY-RUN: would relink ${label} -> ${want_link}"
    else
      ln -sfn "${want_link}" "${target}"
      echo "RELINK  ${label} -> ${want_link}"
    fi
    relinked=$((relinked + 1))
  elif [[ -e "${target}" ]]; then
    if [[ "${REPLACE_EXISTING}" != "true" ]]; then
      echo "CONFLICT: ${target} exists and is not a symlink (use --replace-existing)" >&2
      conflict=$((conflict + 1))
      return
    fi
    if [[ "${DRY_RUN}" == "true" ]]; then
      echo "DRY-RUN: would replace ${label} with symlink ${want_link}"
    else
      rm -rf "${target}"
      ln -s "${want_link}" "${target}"
      echo "REPLACE ${label} -> ${want_link}"
    fi
    relinked=$((relinked + 1))
  elif [[ "${DRY_RUN}" == "true" ]]; then
    echo "DRY-RUN: would link ${label} -> ${want_link}"
    linked=$((linked + 1))
  else
    ln -s "${want_link}" "${target}"
    echo "LINK    ${label} -> ${want_link}"
    linked=$((linked + 1))
  fi
}

if [[ ! -f "${HARMONY_DIR}/.cursor-plugin/plugin.json" || ! -d "${HARMONY_DIR}/skills" ]]; then
  echo "ERROR: invalid Harmony Cursor Plugin: ${HARMONY_DIR}" >&2
  exit 1
fi

if [[ ! -d "${SOURCE_REPO}/iOS" || ! -d "${SOURCE_REPO}/Harmony" ]]; then
  echo "ERROR: not a NativeSkills repo root: ${SOURCE_REPO}" >&2
  exit 1
fi

source_real="$(resolve_path "${SOURCE_REPO}")"
dest_real=""
if [[ -e "${DEST_REPO}" ]]; then
  dest_real="$(resolve_path "${DEST_REPO}")"
fi

echo "Source:   ${SOURCE_REPO}"
echo "Dest:     ${DEST_REPO}"
echo "Plugin:   ${CURSOR_PLUGIN_DIR}/${PLUGIN_NAME}"
echo "Skills:   ${CURSOR_SKILLS_DIR}"
echo "Commands: ${CURSOR_COMMANDS_DIR}"
echo "Rules:    ${CURSOR_RULES_DIR}"
echo "Hooks:    ${CURSOR_HOOKS_DIR}"
echo "HookJSON: ${CURSOR_HOOKS_JSON}"

copied=false
if [[ "${SKIP_COPY}" == "true" ]]; then
  echo "Skip copy (--skip-copy)."
  if [[ -z "${dest_real}" ]]; then
    DEST_REPO="${SOURCE_REPO}"
    dest_real="${source_real}"
    echo "Link source fallback: ${DEST_REPO}"
  fi
elif [[ -n "${dest_real}" && "${dest_real}" == "${source_real}" ]]; then
  echo "SKIP COPY: already running from ${DEST_REPO}"
else
  if [[ -e "${DEST_REPO}" && ! -d "${DEST_REPO}/Harmony" ]]; then
    if [[ "${REPLACE_EXISTING}" != "true" ]]; then
      echo "ERROR: ${DEST_REPO} exists but is not a NativeSkills checkout." >&2
      echo "Re-run with --replace-existing to overwrite." >&2
      exit 1
    fi
    if [[ "${DRY_RUN}" == "true" ]]; then
      echo "DRY-RUN: would replace ${DEST_REPO}"
    else
      rm -rf "${DEST_REPO}"
      echo "REPLACED DEST: ${DEST_REPO}"
    fi
  fi

  if [[ "${DRY_RUN}" == "true" ]]; then
    echo "DRY-RUN: would rsync ${SOURCE_REPO}/ -> ${DEST_REPO}/"
  else
    mkdir -p "${DEST_REPO}"
    rsync -a \
      --exclude '.DS_Store' \
      --exclude '__pycache__/' \
      --exclude '*.pyc' \
      "${SOURCE_REPO}/" "${DEST_REPO}/"
    copied=true
    echo "COPIED: ${SOURCE_REPO} -> ${DEST_REPO}"
  fi
  dest_real="$(resolve_path "${DEST_REPO}")"
fi

plugin_source="${dest_real}/Harmony"
skills_source="${plugin_source}/skills"
commands_source="${plugin_source}/commands"
rules_source="${plugin_source}/rules"
hooks_source="${plugin_source}/hooks"
if [[ ! -f "${plugin_source}/.cursor-plugin/plugin.json" ]]; then
  if [[ "${DRY_RUN}" == "true" && "${SKIP_COPY}" != "true" ]]; then
    echo "DRY-RUN: plugin manifest will be copied to ${plugin_source}"
  else
    echo "ERROR: plugin manifest missing after copy: ${plugin_source}" >&2
    exit 1
  fi
fi

linked=0
relinked=0
unchanged=0
conflict=0

if [[ "${SKIP_LINK}" == "true" ]]; then
  echo "Skip Cursor links (--skip-link)."
else
  if [[ "${DRY_RUN}" != "true" ]]; then
    mkdir -p "${CURSOR_PLUGIN_DIR}" "${CURSOR_SKILLS_DIR}" "${CURSOR_COMMANDS_DIR}" "${CURSOR_RULES_DIR}" "${CURSOR_HOOKS_DIR}"
  fi

  plugin_target="${CURSOR_PLUGIN_DIR}/${PLUGIN_NAME}"
  plugin_want_link="$(relpath_from "${plugin_source}" "${CURSOR_PLUGIN_DIR}")"
  link_or_update "${plugin_target}" "${plugin_source}" "${plugin_want_link}" "${PLUGIN_NAME}"

  for skill_dir in "${skills_source}"/*/; do
    [[ -f "${skill_dir}/SKILL.md" ]] || continue
    skill_name="$(basename "${skill_dir}")"
    want="${skills_source}/${skill_name}"
    target="${CURSOR_SKILLS_DIR}/${skill_name}"
    want_link="$(relpath_from "${want}" "${CURSOR_SKILLS_DIR}")"
    link_or_update "${target}" "${want}" "${want_link}" "${skill_name}"
  done

  if [[ -d "${commands_source}" ]]; then
    for command_file in "${commands_source}"/*.md; do
      [[ -f "${command_file}" ]] || continue
      command_name="$(basename "${command_file}")"
      want="${commands_source}/${command_name}"
      target="${CURSOR_COMMANDS_DIR}/${command_name}"
      want_link="$(relpath_from "${want}" "${CURSOR_COMMANDS_DIR}")"
      link_or_update "${target}" "${want}" "${want_link}" "${command_name}"
    done
  fi

  if [[ -d "${rules_source}" ]]; then
    for rule_file in "${rules_source}"/*.mdc; do
      [[ -f "${rule_file}" ]] || continue
      rule_name="$(basename "${rule_file}")"
      want="${rules_source}/${rule_name}"
      target="${CURSOR_RULES_DIR}/${rule_name}"
      want_link="$(relpath_from "${want}" "${CURSOR_RULES_DIR}")"
      link_or_update "${target}" "${want}" "${want_link}" "${rule_name}"
    done
  fi

  if [[ -d "${hooks_source}" ]]; then
    for hook_file in "${hooks_source}"/*.sh; do
      [[ -f "${hook_file}" ]] || continue
      hook_name="$(basename "${hook_file}")"
      want="${hooks_source}/${hook_name}"
      target="${CURSOR_HOOKS_DIR}/${hook_name}"
      want_link="$(relpath_from "${want}" "${CURSOR_HOOKS_DIR}")"
      link_or_update "${target}" "${want}" "${want_link}" "${hook_name}"
    done
    if [[ -f "${hooks_source}/hooks.json" ]]; then
      if [[ -L "${CURSOR_HOOKS_JSON}" ]]; then
        echo "CONFLICT: ${CURSOR_HOOKS_JSON} is a symlink; merge skipped (use a real file)" >&2
        conflict=$((conflict + 1))
      else
        merge_out="$(merge_hooks_json "${hooks_source}/hooks.json" "${CURSOR_HOOKS_JSON}" "${CURSOR_HOOKS_DIR}" "${DRY_RUN}")"
        echo "${merge_out}"
        if [[ "${merge_out}" == MERGED* || "${merge_out}" == DRY-RUN:* ]]; then
          relinked=$((relinked + 1))
        else
          unchanged=$((unchanged + 1))
        fi
      fi
    fi
  fi
fi

echo
echo "Copied:    ${copied}"
echo "Linked:    ${linked}"
echo "Relinked:  ${relinked}"
echo "Unchanged: ${unchanged}"
echo "Conflicts: ${conflict}"
echo "Home:      ${DEST_REPO}"
echo "Plugin:    ${CURSOR_PLUGIN_DIR}/${PLUGIN_NAME}"
echo "Skills:    ${CURSOR_SKILLS_DIR}"
echo "Commands:  ${CURSOR_COMMANDS_DIR}"
echo "Rules:     ${CURSOR_RULES_DIR}"
echo "Hooks:     ${CURSOR_HOOKS_DIR}"
echo "HookJSON:  ${CURSOR_HOOKS_JSON}"

if [[ "${conflict}" -gt 0 ]]; then
  exit 1
fi

if [[ "${DRY_RUN}" == "true" ]]; then
  echo "Dry-run finished. Re-run without --dry-run to apply."
else
  echo "Install finished. Reload Cursor (Developer: Reload Window) to refresh skills/commands/rules/hooks."
fi
