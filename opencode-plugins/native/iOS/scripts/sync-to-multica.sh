#!/usr/bin/env bash
# Sync nativeskills/iOS skills to Multica workspace and attach them to the iOS Agent.
# Rules:
# - Full sync of every skill directory that contains SKILL.md (no exclude list).
# - Same-name existing Multica skills are updated (takeover), including runtime_local.
# - Push SKILL.md as skill content; upsert all other files under the skill directory.
# - Never delete Multica skills or unassign agent skills when a local skill is removed (scheme A).
# - Only touch skills from this repository; never agent skills set (replace).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# iOS/ Cursor Plugin 根目录
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_DIR="${REPO_ROOT}/skills"
# 默认挂到 Multica「iOS Agent」
DEFAULT_AGENT_ID="f27fc9cd-ab9a-475e-98b3-c20d6899b332"
AGENT_ID="${MULTICA_IOS_AGENT_ID:-${MULTICA_BUGFIX_AGENT_ID:-${DEFAULT_AGENT_ID}}}"
MANAGED_BY="yc-ios-skill"
DRY_RUN=false
SKIP_ASSIGN=false

# Target: company (自建 multica.yc345.tv) | cloud (官方 api.multica.ai)
# 可用 --company / --cloud / --profile，或 MULTICA_TARGET=company|cloud
COMPANY_WORKSPACE_ID="646366c2-408f-4f37-a95d-02a37280ccf5"
COMPANY_PROFILE="desktop-multica.yc345.tv"
MULTICA_TARGET="${MULTICA_TARGET:-}"
TARGET_EXPLICIT=false
PROFILE_EXPLICIT=false
MULTICA_PROFILE="${MULTICA_PROFILE:-}"

multica() {
  if [[ -n "${MULTICA_PROFILE}" ]]; then
    command multica --profile "${MULTICA_PROFILE}" "$@"
  else
    command multica "$@"
  fi
}

# Return 0 if the given profile (empty = default config) has server_url set.
multica_profile_has_server() {
  local profile="${1:-}"
  local out
  if [[ -n "${profile}" ]]; then
    out="$(command multica --profile "${profile}" config show 2>/dev/null || true)"
  else
    out="$(command multica config show 2>/dev/null || true)"
  fi
  printf '%s\n' "${out}" | grep -Eq '^server_url:[[:space:]]+https?://'
}

apply_cloud_defaults() {
  MULTICA_TARGET="cloud"
  if [[ "${PROFILE_EXPLICIT}" != "true" ]]; then
    MULTICA_PROFILE=""
  fi
  if [[ -n "${MULTICA_WORKSPACE_ID:-}" && "${MULTICA_WORKSPACE_ID}" != "${COMPANY_WORKSPACE_ID}" ]]; then
    export MULTICA_WORKSPACE_ID
  else
    unset MULTICA_WORKSPACE_ID 2>/dev/null || true
  fi
}

usage() {
  cat <<'EOF'
Usage: ./iOS/scripts/sync-to-multica.sh [--dry-run] [--skip-assign] [--company|--cloud] [--profile NAME]

Run from the nativeskills repository root (script path stays under iOS/scripts/).

Sync nativeskills/iOS/skills/* (含 SKILL.md 的目录) to Multica, then append-assign them to iOS Agent.

Options:
  --dry-run       Print planned actions only; do not call Multica write APIs.
  --skip-assign   Sync skill content only; do not change agent skill assignments.
  --company       公司自建 Multica（profile=desktop-multica.yc345.tv）
  --cloud         官方 Multica Cloud（api.multica.ai；用 ~/.multica/config.json，不加 --profile）
  --profile NAME  显式指定 multica --profile（覆盖 --company/--cloud 的 profile）
  -h, --help      Show this help.

默认：优先公司 profile；若未 setup 且官方 Cloud 已登录，则自动回退到 --cloud。

Environment:
  MULTICA_IOS_AGENT_ID     Override target agent id (default: iOS Agent)
  MULTICA_BUGFIX_AGENT_ID  兼容别名，同上
  MULTICA_WORKSPACE_ID     workspace；company 有默认值，cloud 默认用 CLI 配置里的 workspace
  MULTICA_PROFILE          显式 profile（非空时优先）
  MULTICA_TARGET           company | cloud（与 --company / --cloud 等价）
EOF
}

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=true ;;
    --skip-assign) SKIP_ASSIGN=true ;;
    --company)
      MULTICA_TARGET="company"
      TARGET_EXPLICIT=true
      ;;
    --cloud)
      MULTICA_TARGET="cloud"
      TARGET_EXPLICIT=true
      ;;
    --profile)
      shift
      MULTICA_PROFILE="${1:-}"
      if [[ -z "${MULTICA_PROFILE}" ]]; then
        echo "ERROR: --profile requires a value" >&2
        exit 1
      fi
      PROFILE_EXPLICIT=true
      ;;
    -h|--help) usage; exit 0 ;;
    *)
      echo "ERROR: unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
  shift
done

# Resolve target + profile + workspace defaults
if [[ -z "${MULTICA_TARGET}" ]]; then
  if [[ "${PROFILE_EXPLICIT}" == "true" ]] || [[ -n "${MULTICA_PROFILE}" ]]; then
    MULTICA_TARGET="custom"
  else
    MULTICA_TARGET="company"
  fi
fi

case "${MULTICA_TARGET}" in
  company)
    if [[ "${PROFILE_EXPLICIT}" != "true" ]]; then
      MULTICA_PROFILE="${MULTICA_PROFILE:-${COMPANY_PROFILE}}"
    fi
    export MULTICA_WORKSPACE_ID="${MULTICA_WORKSPACE_ID:-${COMPANY_WORKSPACE_ID}}"
    ;;
  cloud)
    apply_cloud_defaults
    ;;
  custom)
    if [[ -n "${MULTICA_WORKSPACE_ID:-}" ]]; then
      export MULTICA_WORKSPACE_ID
    else
      export MULTICA_WORKSPACE_ID="${COMPANY_WORKSPACE_ID}"
    fi
    ;;
  *)
    echo "ERROR: unknown MULTICA_TARGET=${MULTICA_TARGET} (use company|cloud)" >&2
    exit 1
    ;;
esac

# 默认（未显式 --company）时：公司 profile 未 setup → 自动回退官方 Cloud
if [[ "${MULTICA_TARGET}" == "company" && "${TARGET_EXPLICIT}" != "true" ]]; then
  if ! multica_profile_has_server "${MULTICA_PROFILE}"; then
    if multica_profile_has_server ""; then
      echo "NOTE: 公司 profile「${MULTICA_PROFILE}」未配置 server，自动改用官方 Multica Cloud。"
      echo "      强制公司环境请先 setup，或显式传 --company。"
      apply_cloud_defaults
      if [[ "${AGENT_ID}" == "${DEFAULT_AGENT_ID}" && "${SKIP_ASSIGN}" != "true" ]]; then
        SKIP_ASSIGN=true
        echo "NOTE: cloud 回退下跳过挂 Agent（公司 iOS Agent id 不适用）。需要挂载请设 MULTICA_IOS_AGENT_ID 并去掉自动 skip。"
      fi
    fi
  fi
fi

if [[ ! -d "${SOURCE_DIR}" ]]; then
  echo "ERROR: skills directory not found: ${SOURCE_DIR}" >&2
  exit 1
fi

if ! command -v multica >/dev/null 2>&1; then
  echo "ERROR: multica CLI not found in PATH" >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found in PATH" >&2
  exit 1
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/yc-ios-skill-multica.XXXXXX")"
trap 'rm -rf "${TMP_DIR}"' EXIT

echo "Target:    ${MULTICA_TARGET}"
if [[ -n "${MULTICA_PROFILE}" ]]; then
  echo "Profile:   ${MULTICA_PROFILE}"
else
  echo "Profile:   (default ~/.multica/config.json — Multica Cloud)"
fi
echo "Workspace: ${MULTICA_WORKSPACE_ID:-"(from CLI config)"}"
echo "Source:    ${SOURCE_DIR}"
echo "Agent:     ${AGENT_ID}"
if [[ "${MULTICA_TARGET}" == "cloud" && "${SKIP_ASSIGN}" != "true" && "${AGENT_ID}" == "${DEFAULT_AGENT_ID}" ]]; then
  echo "NOTE: cloud 模式默认 Agent 仍是公司「iOS Agent」id；请用 MULTICA_IOS_AGENT_ID 覆盖，或加 --skip-assign。"
fi
echo "Listing Multica workspace skills..."
if ! multica skill list --output json > "${TMP_DIR}/skills.json" 2>"${TMP_DIR}/list.err"; then
  echo "ERROR: multica skill list failed" >&2
  cat "${TMP_DIR}/list.err" >&2 || true
  if grep -q "No server configured" "${TMP_DIR}/list.err" 2>/dev/null; then
    echo >&2
    if [[ "${MULTICA_TARGET}" == "company" ]]; then
      echo "Hint: 公司 profile 未 setup。可先配置自建：" >&2
      echo "  multica --profile ${COMPANY_PROFILE} setup self-host --server-url <API> --app-url https://multica.yc345.tv" >&2
      echo "或改用官方 Cloud：" >&2
      echo "  $0 --cloud --skip-assign   # 或设置 MULTICA_IOS_AGENT_ID" >&2
    else
      echo "Hint: 先登录官方 Multica：multica setup cloud  或  multica login" >&2
    fi
  fi
  exit 1
fi

python3 - "${SOURCE_DIR}" "${REPO_ROOT}" "${MANAGED_BY}" "${TMP_DIR}/skills.json" "${TMP_DIR}/plan.json" <<'PY'
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

source_dir = Path(sys.argv[1])
repo_root = Path(sys.argv[2])
managed_by = sys.argv[3]
skills_json_path = Path(sys.argv[4])
plan_path = Path(sys.argv[5])

existing = {item["name"]: item for item in json.loads(skills_json_path.read_text(encoding="utf-8"))}


def parse_frontmatter(text):
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    raw = parts[1]
    meta = {}
    lines = raw.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.strip().startswith("#"):
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value in (">", ">-", "|", "|-"):
            folded = []
            i += 1
            while i < len(lines):
                nxt = lines[i]
                if nxt and not nxt.startswith(" ") and not nxt.startswith("\t") and ":" in nxt:
                    break
                folded.append(nxt.strip())
                i += 1
            meta[key] = " ".join(x for x in folded if x)
            continue
        if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
            value = value[1:-1]
        meta[key] = value
        i += 1
    return meta, parts[2].lstrip("\n")


def iter_skill_files(skill_dir):
    skip_names = {".DS_Store", "gitlab.json", "config.local.json"}
    skip_suffixes = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".zip", ".pyc"}
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.name in skip_names:
            continue
        if path.suffix.lower() in skip_suffixes:
            continue
        if "__pycache__" in path.parts:
            continue
        # 本地密钥 / 示例配置不进 Multica
        if path.name.endswith(".local.json"):
            continue
        yield path.relative_to(skill_dir).as_posix(), path


plan = {"skills": []}
skip_dirs = {"scripts", ".git"}
for skill_dir in sorted(p for p in source_dir.iterdir() if p.is_dir()):
    if skill_dir.name in skip_dirs or skill_dir.name.startswith("."):
        continue
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        continue
    name = skill_dir.name
    text = skill_md.read_text(encoding="utf-8")
    meta, _ = parse_frontmatter(text)
    description = (meta.get("description") or "").strip() or ("Synced from nativeskills/iOS/skills/%s" % name)
    remote = existing.get(name)
    files = []
    for rel, path in iter_skill_files(skill_dir):
        if rel == "SKILL.md":
            continue
        files.append({"path": rel, "abs": str(path)})
    synced_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    config = {}
    if remote and isinstance(remote.get("config"), dict):
        config.update(remote["config"])
    config.update({
        "managed_by": managed_by,
        "repo": str(repo_root),
        "source": str(skill_dir),
        "synced_at": synced_at,
    })
    plan["skills"].append({
        "name": name,
        "action": "update" if remote else "create",
        "id": None if not remote else remote.get("id"),
        "description": description,
        "skill_md": str(skill_md),
        "files": files,
        "config": config,
    })

plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
print("Planned skills: %d" % len(plan["skills"]))
for item in plan["skills"]:
    print("  %s: %s (+%d files)" % (item["action"].upper(), item["name"], len(item["files"])))
PY

PLAN_JSON="${TMP_DIR}/plan.json"
CREATED=0
UPDATED=0
FILE_UPSERTS=0
ASSIGNED=0
FAILED=0

: > "${TMP_DIR}/synced-ids.txt"

python3 -c 'import json,sys; [print(json.dumps(x, ensure_ascii=False)) for x in json.load(open(sys.argv[1], encoding="utf-8"))["skills"]]' "${PLAN_JSON}" > "${TMP_DIR}/items.jsonl"

while IFS= read -r item_json; do
  name="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["name"])' "${item_json}")"
  action="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["action"])' "${item_json}")"
  skill_md="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["skill_md"])' "${item_json}")"
  description="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["description"])' "${item_json}")"
  config_json="$(python3 -c 'import json,sys; print(json.dumps(json.loads(sys.argv[1])["config"], ensure_ascii=False))' "${item_json}")"
  skill_id="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1]).get("id") or "")' "${item_json}")"
  action_upper="$(printf '%s' "${action}" | tr '[:lower:]' '[:upper:]')"

  echo
  echo ">>> ${action_upper}: ${name}"

  if [[ "${DRY_RUN}" == "true" ]]; then
    echo "DRY-RUN: would ${action} skill ${name}"
    python3 -c 'import json,sys; print("DRY-RUN: files:", ", ".join(f["path"] for f in json.loads(sys.argv[1])["files"]) or "(none)")' "${item_json}"
    if [[ "${action}" == "create" ]]; then
      CREATED=$((CREATED + 1))
    else
      UPDATED=$((UPDATED + 1))
    fi
    FILE_UPSERTS=$((FILE_UPSERTS + $(python3 -c 'import json,sys; print(len(json.loads(sys.argv[1])["files"]))' "${item_json}") ))
    continue
  fi

  if [[ "${action}" == "create" ]]; then
    if ! result="$(multica skill create --name "${name}" --description "${description}" --content-file "${skill_md}" --config "${config_json}" --output json 2>"${TMP_DIR}/err.txt")"; then
      echo "ERROR: create failed for ${name}" >&2
      cat "${TMP_DIR}/err.txt" >&2 || true
      FAILED=$((FAILED + 1))
      continue
    fi
    skill_id="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["id"])' <<<"${result}")"
    CREATED=$((CREATED + 1))
    echo "CREATED: ${name} (${skill_id})"
  else
    if ! result="$(multica skill update "${skill_id}" --description "${description}" --content-file "${skill_md}" --config "${config_json}" --output json 2>"${TMP_DIR}/err.txt")"; then
      echo "ERROR: update failed for ${name}" >&2
      cat "${TMP_DIR}/err.txt" >&2 || true
      FAILED=$((FAILED + 1))
      continue
    fi
    UPDATED=$((UPDATED + 1))
    echo "UPDATED: ${name} (${skill_id})"
  fi

  python3 -c 'import json,sys; print(json.dumps(json.loads(sys.argv[1])["files"]))' "${item_json}" > "${TMP_DIR}/files-${name}.json"
  python3 -c 'import json,sys; [print(json.dumps(x, ensure_ascii=False)) for x in json.load(open(sys.argv[1], encoding="utf-8"))]' "${TMP_DIR}/files-${name}.json" > "${TMP_DIR}/files-${name}.jsonl"
  while IFS= read -r file_json; do
    [[ -n "${file_json}" ]] || continue
    fpath="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["path"])' "${file_json}")"
    fabs="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["abs"])' "${file_json}")"
    if [[ ! -s "${fabs}" ]]; then
      echo "  SKIP empty: ${fpath}"
      continue
    fi
    if ! multica skill files upsert "${skill_id}" --path "${fpath}" --content-file "${fabs}" --output json >/dev/null 2>"${TMP_DIR}/err.txt"; then
      echo "ERROR: upsert failed for ${name}/${fpath}" >&2
      cat "${TMP_DIR}/err.txt" >&2 || true
      FAILED=$((FAILED + 1))
      continue
    fi
    FILE_UPSERTS=$((FILE_UPSERTS + 1))
    echo "  UPSERT: ${fpath}"
  done < "${TMP_DIR}/files-${name}.jsonl"

  echo "${skill_id}" >> "${TMP_DIR}/synced-ids.txt"
done < "${TMP_DIR}/items.jsonl"

echo
if [[ "${SKIP_ASSIGN}" == "true" ]]; then
  echo "Skip agent assignment (--skip-assign)."
elif [[ "${DRY_RUN}" == "true" ]]; then
  ids_count="$(python3 -c 'import json; print(len(json.load(open("'"${PLAN_JSON}"'", encoding="utf-8"))["skills"]))')"
  echo "DRY-RUN: would agent skills add ${AGENT_ID} with ${ids_count} skill ids"
  ASSIGNED="${ids_count}"
else
  multica skill list --output json > "${TMP_DIR}/skills-after.json"
  python3 - "${PLAN_JSON}" "${TMP_DIR}/skills-after.json" > "${TMP_DIR}/synced-ids-resolved.txt" <<'PY'
import json, sys
plan = json.load(open(sys.argv[1], encoding="utf-8"))
remote = {s["name"]: s["id"] for s in json.load(open(sys.argv[2], encoding="utf-8"))}
for item in plan["skills"]:
    sid = remote.get(item["name"])
    if sid:
        print(sid)
PY
  if [[ ! -s "${TMP_DIR}/synced-ids-resolved.txt" ]]; then
    echo "WARNING: no skill ids resolved for assignment." >&2
  else
    multica agent skills list "${AGENT_ID}" --output json > "${TMP_DIR}/agent-skills.json" || echo '[]' > "${TMP_DIR}/agent-skills.json"
    python3 - "${TMP_DIR}/agent-skills.json" "${TMP_DIR}/synced-ids-resolved.txt" > "${TMP_DIR}/to-add.txt" <<'PY'
import json, sys
assigned = json.load(open(sys.argv[1], encoding="utf-8"))
have = set()
if isinstance(assigned, list):
    for item in assigned:
        if isinstance(item, dict):
            sid = item.get("id") or item.get("skill_id")
            if sid:
                have.add(sid)
        elif isinstance(item, str):
            have.add(item)
for sid in open(sys.argv[2], encoding="utf-8"):
    sid = sid.strip()
    if sid and sid not in have:
        print(sid)
PY
    if [[ ! -s "${TMP_DIR}/to-add.txt" ]]; then
      echo "Agent already has all synced skills assigned."
    else
      IDS_CSV="$(paste -sd, "${TMP_DIR}/to-add.txt")"
      ASSIGN_COUNT="$(wc -l < "${TMP_DIR}/to-add.txt" | tr -d ' ')"
      if multica agent skills add "${AGENT_ID}" --skill-ids "${IDS_CSV}" --output json >/dev/null; then
        ASSIGNED="${ASSIGN_COUNT}"
        echo "ASSIGNED: ${ASSIGNED} skills -> agent ${AGENT_ID}"
      else
        echo "ERROR: agent skills add failed" >&2
        FAILED=$((FAILED + 1))
      fi
    fi
  fi
fi

echo
echo "Source: ${SOURCE_DIR}"
echo "Agent:  ${AGENT_ID}"
echo "Created: ${CREATED}"
echo "Updated: ${UPDATED}"
echo "File upserts: ${FILE_UPSERTS}"
echo "Assigned: ${ASSIGNED}"
echo "Failed: ${FAILED}"
if [[ "${DRY_RUN}" == "true" ]]; then
  echo "Dry-run finished. Re-run without --dry-run to apply."
fi

if [[ "${FAILED}" -gt 0 ]]; then
  exit 1
fi
