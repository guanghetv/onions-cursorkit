#!/usr/bin/env bash
# Sync nativeskills/Android/skills to Multica workspace and attach them to the bugfix agent.
# Rules:
# - Full sync of every skill directory that contains SKILL.md (no exclude list).
# - Same-name existing Multica skills are updated (takeover), including runtime_local.
# - Push SKILL.md as skill content; upsert all other files under the skill directory.
# - Never delete Multica skills or unassign agent skills when a local skill is removed (scheme A).
# - Only touch skills from this repository; never agent skills set (replace).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_DIR="${REPO_ROOT}/skills"
DEFAULT_AGENT_ID="f8175b87-1ac9-4553-becd-0533a498a389"
AGENT_ID="${MULTICA_BUGFIX_AGENT_ID:-${DEFAULT_AGENT_ID}}"
MANAGED_BY="yc-android-skill"
DRY_RUN=false
SKIP_ASSIGN=false

usage() {
  cat <<'EOF'
Usage: ./Android/scripts/sync-to-multica.sh [--dry-run] [--skip-assign]

Run from the nativeskills repository root (script path stays under Android/scripts/).

Sync nativeskills/Android/skills/* to Multica, then append-assign them to the bugfix agent.

Options:
  --dry-run       Print planned actions only; do not call Multica write APIs.
  --skip-assign   Sync skill content only; do not change agent skill assignments.
  -h, --help      Show this help.

Environment:
  MULTICA_BUGFIX_AGENT_ID  Override target agent id
                           (default: Android迭代bug修复智能体).
EOF
}

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=true ;;
    --skip-assign) SKIP_ASSIGN=true ;;
    -h|--help) usage; exit 0 ;;
    *)
      echo "ERROR: unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
  shift
done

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

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/yc-android-skill-multica.XXXXXX")"
trap 'rm -rf "${TMP_DIR}"' EXIT

echo "Listing Multica workspace skills..."
multica skill list --output json > "${TMP_DIR}/skills.json"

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
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.name == ".DS_Store":
            continue
        yield path.relative_to(skill_dir).as_posix(), path


plan = {"skills": []}
for skill_dir in sorted(p for p in source_dir.iterdir() if p.is_dir()):
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        continue
    name = skill_dir.name
    text = skill_md.read_text(encoding="utf-8")
    meta, _ = parse_frontmatter(text)
    description = (meta.get("description") or "").strip() or ("Synced from YC-Android_Skill/%s" % name)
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
