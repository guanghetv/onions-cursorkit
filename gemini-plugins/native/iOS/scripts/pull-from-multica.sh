#!/usr/bin/env bash
# Pull Multica skills (managed_by=yc-ios-skill) back into nativeskills/iOS/skills.
# Inverse of sync-to-multica.sh. Does not delete local-only files (e.g. gitlab.json)
# unless --prune is passed.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
DEST_DIR="${REPO_ROOT}/skills"
MANAGED_BY="yc-ios-skill"
DRY_RUN=false
PRUNE=false
NAME_FILTER=""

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
Usage: ./iOS/scripts/pull-from-multica.sh [--dry-run] [--prune] [--name <skill>] [--company|--cloud] [--profile NAME]

从 Multica 拉回由本仓库同步过的 iOS Skill（config.managed_by=yc-ios-skill），
写回 nativeskills/iOS/skills/<skill>/。

Options:
  --dry-run       只打印计划，不写文件
  --prune         删除远端已不存在、但本地仍有的附属文件（永不删 gitlab.json / *.local.json）
  --name NAME     只拉指定 skill 名
  --company       公司自建 Multica（默认）
  --cloud         官方 Multica Cloud（api.multica.ai）
  --profile NAME  显式指定 multica --profile
  -h, --help      帮助

Environment:
  MULTICA_WORKSPACE_ID  workspace；company 有默认值，cloud 默认用 CLI 配置
  MULTICA_PROFILE       显式 profile（非空时优先）
  MULTICA_TARGET        company | cloud
EOF
}

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=true ;;
    --prune) PRUNE=true ;;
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
    --name)
      shift
      NAME_FILTER="${1:-}"
      if [[ -z "${NAME_FILTER}" ]]; then
        echo "ERROR: --name requires a value" >&2
        exit 1
      fi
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

if [[ "${MULTICA_TARGET}" == "company" && "${TARGET_EXPLICIT}" != "true" ]]; then
  if ! multica_profile_has_server "${MULTICA_PROFILE}"; then
    if multica_profile_has_server ""; then
      echo "NOTE: 公司 profile「${MULTICA_PROFILE}」未配置 server，自动改用官方 Multica Cloud。"
      apply_cloud_defaults
    fi
  fi
fi

if ! command -v multica >/dev/null 2>&1; then
  echo "ERROR: multica CLI not found in PATH" >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found in PATH" >&2
  exit 1
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/yc-ios-pull-multica.XXXXXX")"
trap 'rm -rf "${TMP_DIR}"' EXIT

echo "Target:    ${MULTICA_TARGET}"
if [[ -n "${MULTICA_PROFILE}" ]]; then
  echo "Profile:   ${MULTICA_PROFILE}"
else
  echo "Profile:   (default ~/.multica/config.json — Multica Cloud)"
fi
echo "Workspace: ${MULTICA_WORKSPACE_ID:-"(from CLI config)"}"
echo "Dest:      ${DEST_DIR}"
echo "Managed:   ${MANAGED_BY}"
echo "Listing Multica skills..."
if ! multica skill list --output json > "${TMP_DIR}/skills.json" 2>"${TMP_DIR}/list.err"; then
  echo "ERROR: multica skill list failed" >&2
  cat "${TMP_DIR}/list.err" >&2 || true
  if grep -q "No server configured" "${TMP_DIR}/list.err" 2>/dev/null; then
    echo >&2
    if [[ "${MULTICA_TARGET}" == "company" ]]; then
      echo "Hint: 公司 profile 未 setup，或改用官方 Cloud：$0 --cloud" >&2
    else
      echo "Hint: 先登录官方 Multica：multica setup cloud  或  multica login" >&2
    fi
  fi
  exit 1
fi

python3 - "${TMP_DIR}/skills.json" "${MANAGED_BY}" "${NAME_FILTER}" "${TMP_DIR}/targets.json" <<'PY'
import json
import sys
from pathlib import Path

skills = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
managed_by = sys.argv[2]
name_filter = sys.argv[3].strip()
out = Path(sys.argv[4])

targets = []
for item in skills:
    cfg = item.get("config") or {}
    if not isinstance(cfg, dict):
        continue
    if cfg.get("managed_by") != managed_by:
        continue
    name = item.get("name") or ""
    sid = item.get("id") or ""
    if not name or not sid:
        continue
    if name_filter and name != name_filter:
        continue
    targets.append({"id": sid, "name": name})

out.write_text(json.dumps(targets, ensure_ascii=False, indent=2), encoding="utf-8")
print("Managed skills to pull: %d" % len(targets))
for t in targets:
    print("  - %s (%s)" % (t["name"], t["id"]))
PY

TARGET_COUNT="$(python3 -c 'import json; print(len(json.load(open("'"${TMP_DIR}/targets.json"'", encoding="utf-8"))))')"
if [[ "${TARGET_COUNT}" -eq 0 ]]; then
  echo "No managed Multica skills matched. Nothing to do."
  exit 0
fi

PULLED=0
CHANGED=0
FAILED=0

python3 -c 'import json,sys; [print(json.dumps(x, ensure_ascii=False)) for x in json.load(open(sys.argv[1], encoding="utf-8"))]' \
  "${TMP_DIR}/targets.json" > "${TMP_DIR}/targets.jsonl"

while IFS= read -r target_json; do
  [[ -n "${target_json}" ]] || continue
  skill_id="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["id"])' "${target_json}")"
  skill_name="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["name"])' "${target_json}")"
  dest_skill="${DEST_DIR}/${skill_name}"

  echo
  echo ">>> PULL: ${skill_name}"

  if ! multica skill get "${skill_id}" --output json > "${TMP_DIR}/get-${skill_name}.json" 2>"${TMP_DIR}/err.txt"; then
    echo "ERROR: skill get failed for ${skill_name}" >&2
    cat "${TMP_DIR}/err.txt" >&2 || true
    FAILED=$((FAILED + 1))
    continue
  fi

  if [[ "${DRY_RUN}" == "true" ]]; then
    python3 - "${TMP_DIR}/get-${skill_name}.json" "${dest_skill}" <<'PY'
import json, sys
from pathlib import Path
data = json.load(open(sys.argv[1], encoding="utf-8"))
dest = Path(sys.argv[2])
files = data.get("files") or []
print("DRY-RUN: would write SKILL.md + %d files -> %s" % (len(files), dest))
for f in files:
    print("  - %s" % f.get("path"))
PY
    PULLED=$((PULLED + 1))
    continue
  fi

  if ! write_out="$(python3 - "${TMP_DIR}/get-${skill_name}.json" "${dest_skill}" "${PRUNE}" <<'PY'
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
dest = Path(sys.argv[2])
prune = sys.argv[3] == "true"

protect_names = {"gitlab.json", "config.local.json"}
protect_suffixes = (".local.json",)

dest.mkdir(parents=True, exist_ok=True)
changed = 0

def write_file(rel: str, content: str) -> None:
    global changed
    path = dest / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    new = content if content is not None else ""
    old = path.read_text(encoding="utf-8") if path.is_file() else None
    if old != new:
        path.write_text(new, encoding="utf-8")
        changed += 1
        print("  WRITE: %s" % rel)
    else:
        print("  SAME:  %s" % rel)

content = data.get("content")
if content is None:
    raise SystemExit("missing skill content")
write_file("SKILL.md", content)

remote_rels = {"SKILL.md"}
for item in data.get("files") or []:
    rel = item.get("path") or ""
    if not rel or rel == "SKILL.md":
        continue
    name = Path(rel).name
    if name in protect_names or name.endswith(protect_suffixes):
        print("  KEEP:  %s (local secret)" % rel)
        continue
    write_file(rel, item.get("content") or "")
    remote_rels.add(rel)

if prune:
    for path in sorted(dest.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(dest).as_posix()
        name = path.name
        if name in protect_names or name.endswith(protect_suffixes):
            continue
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        if rel in remote_rels:
            continue
        path.unlink()
        changed += 1
        print("  PRUNE: %s" % rel)

print("CHANGED_FILES=%d" % changed)
PY
)"; then
    echo "ERROR: write failed for ${skill_name}" >&2
    FAILED=$((FAILED + 1))
    continue
  fi

  printf '%s\n' "${write_out}"
  file_changed="$(printf '%s\n' "${write_out}" | sed -n 's/^CHANGED_FILES=//p' | tail -1)"
  if [[ "${file_changed:-0}" -gt 0 ]]; then
    CHANGED=$((CHANGED + 1))
  fi
  PULLED=$((PULLED + 1))
  echo "PULLED: ${skill_name} -> ${dest_skill}"
done < "${TMP_DIR}/targets.jsonl"

echo
echo "Pulled: ${PULLED}"
echo "Skills with changes: ${CHANGED}"
echo "Failed: ${FAILED}"
if [[ "${DRY_RUN}" == "true" ]]; then
  echo "Dry-run finished. Re-run without --dry-run to write NativeSkills/iOS."
else
  echo "Pull finished. Run git -C nativeskills status / diff before committing."
fi

if [[ "${FAILED}" -gt 0 ]]; then
  exit 1
fi
