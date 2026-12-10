"""Generate Cursor rules and skills.sh.json from skill frontmatter."""

from __future__ import annotations

import json
import re
from pathlib import Path

from packaging.core import (
    REPO_ROOT,
    cursor_rule_globs,
    parse_frontmatter,
    plugin_names,
    plugin_source_dir,
)

SKILLS_SH_PATH = REPO_ROOT / "skills.sh.json"
SKILLS_SH_SCHEMA = "https://skills.sh/schemas/skills.sh.schema.json"
GENERATED_MARKER_RE = re.compile(
    r"<!--\s*由 skills/(?P<name>[^/\s]+)/SKILL\.md"
    r"(?:（(?P<body>[^）]+)）)?生成，禁止手改。\s*-->"
)


def _truthy(value: str | None) -> bool:
    return str(value or "").strip().lower() in {"true", "yes", "1"}


def _has_rule_keys(content: str) -> bool:
    match = re.match(r"^---\n(.*?)\n---\n?", content, re.DOTALL)
    if not match:
        return False
    block = match.group(1)
    return bool(
        re.search(r"^alwaysApply\s*:", block, re.MULTILINE)
        or re.search(r"^globs\s*:", block, re.MULTILINE)
        or re.search(r"^ruleBody\s*:", block, re.MULTILINE)
    )


def iter_skill_files(plugin: str) -> list[Path]:
    skills = plugin_source_dir(plugin) / "skills"
    if not skills.is_dir():
        return []
    return sorted(
        path
        for path in skills.rglob("SKILL.md")
        if path.is_file() and "node_modules" not in path.parts
    )


def skill_dir_name(skill_md: Path) -> str:
    return skill_md.parent.name


def load_rule_skill(skill_md: Path) -> dict | None:
    content = skill_md.read_text(encoding="utf-8")
    if not _has_rule_keys(content):
        return None
    meta, body = parse_frontmatter(content)
    name = (meta.get("name") or skill_dir_name(skill_md)).strip()
    description = _normalize_description(meta.get("description") or "")
    globs = cursor_rule_globs(content)
    rule_body = (meta.get("ruleBody") or "").strip().strip("\"'")
    always_raw = meta.get("alwaysApply")
    fm_block = ""
    if content.startswith("---\n"):
        end = content.find("\n---", 4)
        if end > 0:
            fm_block = content[4:end]
    always_present = bool(re.search(r"^alwaysApply\s*:", fm_block, re.MULTILINE))
    return {
        "path": skill_md,
        "name": name,
        "description": description,
        "globs": globs,
        "rule_body": rule_body,
        "always_apply": _truthy(always_raw) if always_present else None,
        "always_present": bool(always_present),
        "body": body,
        "content": content,
    }


def _format_globs(globs: list[str]) -> list[str]:
    if not globs:
        return []
    if len(globs) == 1:
        return [f'globs: "{globs[0]}"']
    lines = ["globs:"]
    for item in globs:
        lines.append(f'  - "{item}"')
    return lines


def _normalize_description(raw: str) -> str:
    desc = (raw or "").strip()
    for prefix in (">-", ">", "|-", "|"):
        if desc.startswith(prefix):
            desc = desc[len(prefix) :].strip()
            break
    return " ".join(desc.split())


def render_rule_mdc(skill: dict) -> str:
    skill_md: Path = skill["path"]
    name = skill["name"]
    rule_body_rel = skill["rule_body"]
    if rule_body_rel:
        body_path = skill_md.parent / rule_body_rel
        body = body_path.read_text(encoding="utf-8").lstrip("\n")
        marker = (
            f"<!-- 由 skills/{name}/SKILL.md（{rule_body_rel}）生成，禁止手改。 -->"
        )
    else:
        body = skill["body"].lstrip("\n")
        marker = f"<!-- 由 skills/{name}/SKILL.md 生成，禁止手改。 -->"

    front: list[str] = ["---"]
    desc = _normalize_description(skill["description"])
    if desc:
        if len(desc) > 100:
            front.append("description: >-")
            front.append(f"  {desc}")
        else:
            front.append(f"description: {desc}")
    front.extend(_format_globs(skill["globs"]))
    if skill["always_apply"] is not None:
        front.append(
            "alwaysApply: true" if skill["always_apply"] else "alwaysApply: false"
        )
    front.append("---")
    return "\n".join(front) + "\n\n" + marker + "\n\n" + body.rstrip() + "\n"


def expected_rules_for_plugin(plugin: str) -> dict[str, str]:
    """Map rule stem -> rendered mdc text for rule-generating skills."""
    out: dict[str, str] = {}
    for skill_md in iter_skill_files(plugin):
        skill = load_rule_skill(skill_md)
        if skill is None:
            continue
        out[skill["name"]] = render_rule_mdc(skill)
    return out


def sync_plugin_rules(plugin: str) -> list[str]:
    messages: list[str] = []
    source = plugin_source_dir(plugin)
    rules_dir = source / "rules"
    expected = expected_rules_for_plugin(plugin)
    if expected:
        rules_dir.mkdir(parents=True, exist_ok=True)
    for stem, text in sorted(expected.items()):
        dest = rules_dir / f"{stem}.mdc"
        if dest.exists() and dest.read_text(encoding="utf-8") == text:
            continue
        dest.write_text(text, encoding="utf-8")
        messages.append(f"[skill-rules] wrote {dest.relative_to(REPO_ROOT)}")

    if not rules_dir.is_dir():
        return messages
    for path in sorted(rules_dir.glob("*.mdc")):
        text = path.read_text(encoding="utf-8")
        match = GENERATED_MARKER_RE.search(text)
        if not match:
            continue
        if path.stem not in expected:
            path.unlink()
            messages.append(
                f"[skill-rules] removed stale {path.relative_to(REPO_ROOT)}"
            )
    return messages


def discover_skills_paths() -> list[str]:
    paths: list[str] = []
    for plugin in plugin_names():
        skills = plugin_source_dir(plugin) / "skills"
        if skills.is_dir():
            paths.append(f"./plugins/{plugin}/skills")
    return sorted(paths)


def sync_skills_sh() -> str:
    payload = {
        "$schema": SKILLS_SH_SCHEMA,
        "paths": discover_skills_paths(),
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if SKILLS_SH_PATH.exists() and SKILLS_SH_PATH.read_text(encoding="utf-8") == text:
        return f"[skill-rules] {SKILLS_SH_PATH.relative_to(REPO_ROOT)} unchanged"
    SKILLS_SH_PATH.write_text(text, encoding="utf-8")
    return f"[skill-rules] wrote {SKILLS_SH_PATH.relative_to(REPO_ROOT)}"


def validate_rule_skill(skill: dict) -> list[str]:
    errors: list[str] = []
    path: Path = skill["path"]
    if not skill["name"]:
        errors.append(f"{path}: rule skill missing name")
    if not skill["description"]:
        errors.append(f"{path}: rule skill missing description")
    # globs type already normalized via cursor_rule_globs; reject non-list/str at parse
    match = re.match(r"^---\n(.*?)\n---\n?", skill["content"], re.DOTALL)
    if match:
        for line in match.group(1).splitlines():
            header = re.match(r"^globs:\s*(.*)$", line)
            if not header:
                continue
            raw = header.group(1).strip()
            if raw and raw not in {"|", ">", ">-", "|-"} and not raw.startswith("[") and not (
                raw.startswith('"') or raw.startswith("'") or raw.startswith("-")
            ):
                # scalar string ok; YAML list continues on next lines
                pass
            break
    if skill["rule_body"]:
        body_path = path.parent / skill["rule_body"]
        if not body_path.is_file():
            errors.append(f"{path}: ruleBody missing: {skill['rule_body']}")
    else:
        # validate globs field if present is string or list (cursor_rule_globs handles both)
        pass
    try:
        render_rule_mdc(skill)
    except OSError as exc:
        errors.append(f"{path}: cannot render rule ({exc})")
    return errors


def validate_plugin_skill_rules(plugin: str) -> list[str]:
    errors: list[str] = []
    source = plugin_source_dir(plugin)
    rules_dir = source / "rules"
    expected = expected_rules_for_plugin(plugin)

    for skill_md in iter_skill_files(plugin):
        skill = load_rule_skill(skill_md)
        if skill is None:
            continue
        errors.extend(validate_rule_skill(skill))

    for stem, text in expected.items():
        dest = rules_dir / f"{stem}.mdc"
        if not dest.is_file():
            errors.append(
                f"{dest}: missing generated rule for skills/{stem}/SKILL.md; run sync"
            )
            continue
        actual = dest.read_text(encoding="utf-8")
        if actual != text:
            errors.append(
                f"{dest}: drifts from skills/{stem}/SKILL.md; do not hand-edit, run sync"
            )

    if rules_dir.is_dir():
        for path in sorted(rules_dir.glob("*.mdc")):
            if path.stem in expected:
                continue
            text = path.read_text(encoding="utf-8")
            if GENERATED_MARKER_RE.search(text):
                errors.append(
                    f"{path}: generated rule has no matching skill; run sync"
                )
            else:
                errors.append(
                    f"{path}: hand-written rule without skill source; migrate to skills/"
                )
    return errors


def validate_skills_sh() -> list[str]:
    errors: list[str] = []
    expected_paths = discover_skills_paths()
    if not SKILLS_SH_PATH.is_file():
        return [f"{SKILLS_SH_PATH}: missing; run sync"]
    try:
        data = json.loads(SKILLS_SH_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{SKILLS_SH_PATH}: invalid JSON ({exc})"]
    paths = data.get("paths")
    if not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
        return [f"{SKILLS_SH_PATH}: paths must be a string array"]
    if sorted(paths) != expected_paths:
        errors.append(
            f"{SKILLS_SH_PATH}: paths drift; expected {expected_paths}, got {sorted(paths)}"
        )
    covered: set[Path] = set()
    for raw in paths:
        if not raw.startswith("./"):
            errors.append(f"{SKILLS_SH_PATH}: path must start with ./: {raw}")
            continue
        root = REPO_ROOT / raw[2:]
        if not root.is_dir():
            errors.append(f"{SKILLS_SH_PATH}: path missing: {raw}")
            continue
        for skill_md in root.rglob("SKILL.md"):
            if "node_modules" in skill_md.parts:
                continue
            covered.add(skill_md.resolve())
    for plugin in plugin_names():
        for skill_md in iter_skill_files(plugin):
            if skill_md.resolve() not in covered:
                errors.append(
                    f"{skill_md}: not covered by skills.sh.json paths"
                )
    return errors


def sync_all_skill_rules(plugins: list[str] | None = None) -> list[str]:
    names = plugins if plugins is not None else plugin_names()
    messages: list[str] = []
    for name in names:
        messages.extend(sync_plugin_rules(name))
    messages.append(sync_skills_sh())
    return messages


def validate_all_skill_rules(plugins: list[str] | None = None) -> list[str]:
    names = plugins if plugins is not None else plugin_names()
    errors: list[str] = []
    for name in names:
        errors.extend(validate_plugin_skill_rules(name))
    errors.extend(validate_skills_sh())
    return errors
