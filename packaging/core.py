"""Shared filesystem, lock, and marketplace helpers."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parents[1]
MARKETPLACE_PATH = REPO_ROOT / ".cursor-plugin" / "marketplace.json"
PLUGINS_ROOT = REPO_ROOT / "plugins"

# Codex reuses Claude plugins (.claude-plugin marketplace / plugin layout).
# agent-plugins is the portable Agent Plugins 1.0 package (Cursor / Codex).
AGENTS = ("claude", "pi", "opencode", "gemini", "agent-plugins")
AGENT_ROOTS = {
    "claude": REPO_ROOT / "claude-plugins",
    "pi": REPO_ROOT / "pi-plugins",
    "opencode": REPO_ROOT / "opencode-plugins",
    "gemini": REPO_ROOT / "gemini-plugins",
    "agent-plugins": REPO_ROOT / "agent-plugins",
}

SOURCE_COMPONENT_DIRS = (
    "skills",
    "commands",
    "rules",
    "scripts",
    "references",
    "assets",
)
SOURCE_COMPONENT_FILES = ("mcp.json", ".mcp.json")
IGNORED_NAMES = {"__pycache__", ".DS_Store", "dist", "node_modules"}
FORBIDDEN_MARKETPLACE_TOKENS = (
    "claude-plugins",
    "codex-plugins",
    "pi-plugins",
    "opencode-plugins",
    "gemini-plugins",
    "agent-plugins",
)
NON_PORTABLE_SKILL_FIELDS = {"disable-model-invocation"}
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)(?:\."
    r"(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n?", re.DOTALL)


def load_marketplace() -> list[dict]:
    data = json.loads(MARKETPLACE_PATH.read_text(encoding="utf-8"))
    plugins = data.get("plugins")
    if not isinstance(plugins, list):
        raise ValueError(f"{MARKETPLACE_PATH}: missing plugins array")
    return plugins


def plugin_names() -> list[str]:
    return [str(item["source"]) for item in load_marketplace()]


def plugin_source_dir(name: str) -> Path:
    path = PLUGINS_ROOT / name
    if not path.is_dir():
        raise FileNotFoundError(f"plugin source missing: {path}")
    return path


def agent_plugin_dir(agent: str, name: str) -> Path:
    if agent not in AGENT_ROOTS:
        raise ValueError(f"unknown agent: {agent}")
    return AGENT_ROOTS[agent] / name


def read_cursor_manifest(name: str) -> dict:
    path = plugin_source_dir(name) / ".cursor-plugin" / "plugin.json"
    return json.loads(path.read_text(encoding="utf-8"))


def package_identity(name: str) -> str:
    """Stable package id for agent manifests (Cursor plugin.json name).

    Marketplace ``source`` may be nested (e.g. ``native/Android``); agent
    package names still need a portable slug without path separators.
    """
    meta = read_cursor_manifest(name)
    identity = meta.get("name")
    if isinstance(identity, str) and identity.strip():
        return identity.strip()
    return Path(name).name


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iter_files(root: Path) -> Iterable[Path]:
    if not root.exists():
        return
    for path in sorted(root.rglob("*")):
        if any(part in IGNORED_NAMES for part in path.parts):
            continue
        if path.suffix in {".pyc", ".pyo"}:
            continue
        if path.is_file() and not path.is_symlink():
            yield path


def make_source_lock(name: str) -> dict:
    source = plugin_source_dir(name)
    files: dict[str, str] = {}
    for dirname in SOURCE_COMPONENT_DIRS:
        root = source / dirname
        if not root.is_dir():
            continue
        for path in iter_files(root):
            files[path.relative_to(REPO_ROOT).as_posix()] = sha256(path)
    for filename in SOURCE_COMPONENT_FILES:
        path = source / filename
        if path.is_file():
            files[path.relative_to(REPO_ROOT).as_posix()] = sha256(path)
    return {
        "version": 1,
        "source": source.relative_to(REPO_ROOT).as_posix(),
        "files": files,
    }


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def source_lock_path(agent: str, name: str) -> Path:
    return REPO_ROOT / "packaging" / "locks" / agent / f"{name}.json"


def write_source_lock(agent: str, name: str) -> Path:
    lock_path = source_lock_path(agent, name)
    write_json(lock_path, make_source_lock(name))
    stale = agent_plugin_dir(agent, name) / "source-lock.json"
    if stale.is_file():
        stale.unlink()
    return lock_path


def validate_source_lock(agent: str, name: str) -> list[str]:
    errors: list[str] = []
    stale = agent_plugin_dir(agent, name) / "source-lock.json"
    if stale.exists():
        errors.append(
            f"{stale}: source lock must live at {source_lock_path(agent, name)}"
        )
    lock_path = source_lock_path(agent, name)
    if not lock_path.is_file():
        return errors + [f"{lock_path}: missing source-lock, run sync"]
    try:
        recorded = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return errors + [f"{lock_path}: unreadable ({exc})"]
    current = make_source_lock(name)
    if recorded == current:
        return errors
    recorded_files = recorded.get("files", {}) if isinstance(recorded, dict) else {}
    current_files = current["files"]
    added = sorted(set(current_files) - set(recorded_files))
    removed = sorted(set(recorded_files) - set(current_files))
    changed = sorted(
        path
        for path in set(current_files) & set(recorded_files)
        if current_files[path] != recorded_files[path]
    )
    parts = []
    if added:
        parts.append(f"added {len(added)}")
    if removed:
        parts.append(f"removed {len(removed)}")
    if changed:
        parts.append(f"changed {len(changed)}")
    summary = ", ".join(parts) or "metadata drift"
    return errors + [f"{lock_path}: source drift ({summary}); run sync"]


def validate_cursor_isolation() -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(MARKETPLACE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{MARKETPLACE_PATH}: cannot validate isolation ({exc})"]
    for entry in data.get("plugins", []):
        source = str(entry.get("source") or "")
        name = str(entry.get("name") or "")
        if any(token in source for token in FORBIDDEN_MARKETPLACE_TOKENS):
            errors.append(
                f"{MARKETPLACE_PATH}: non-Cursor package must not be registered "
                f"(name={name!r} source={source!r})"
            )
    for agent, root in AGENT_ROOTS.items():
        if not root.is_dir():
            continue
        for cursor_manifest in root.rglob(".cursor-plugin/plugin.json"):
            errors.append(
                f"{cursor_manifest}: {agent} package must not contain .cursor-plugin"
            )
    return errors


def clear_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def copy_tree(source: Path, destination: Path) -> None:
    if not source.is_dir():
        return
    shutil.copytree(
        source,
        destination,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns(
            "__pycache__",
            "*.pyc",
            "*.pyo",
            ".DS_Store",
            "dist",
            "node_modules",
        ),
    )


def parse_frontmatter(content: str) -> tuple[dict[str, str], str]:
    match = FRONTMATTER_RE.match(content)
    if not match:
        return {}, content
    meta: dict[str, str] = {}
    current_key: str | None = None
    folded: list[str] = []
    for line in match.group(1).splitlines():
        if re.match(r"^[A-Za-z][A-Za-z0-9_-]*:\s*", line):
            if current_key is not None:
                meta[current_key] = " ".join(folded).strip().strip("\"'")
            key, value = line.split(":", 1)
            current_key = key.strip()
            folded = [value.strip()] if value.strip() else []
            continue
        if current_key is not None and (line.startswith(" ") or line.startswith("\t")):
            folded.append(line.strip())
            continue
        if current_key is not None and not line.strip():
            continue
    if current_key is not None:
        meta[current_key] = " ".join(folded).strip().strip("\"'")
    body = content[match.end() :]
    return meta, body


def sanitize_skill_frontmatter(content: str) -> str:
    if not content.startswith("---\n"):
        return content
    end = content.find("\n---", 4)
    if end < 0:
        return content
    frontmatter = content[4:end]
    lines = frontmatter.splitlines()
    sanitized: list[str] = []
    stripped: list[str] = []
    for line in lines:
        match = re.match(r"^([A-Za-z][A-Za-z0-9-]*):", line)
        if match and match.group(1) in NON_PORTABLE_SKILL_FIELDS:
            stripped.append(match.group(1))
            continue
        sanitized.append(line)
    if "disable-model-invocation" in stripped:
        sanitized.append("metadata:")
        sanitized.append('  disable-model-invocation: "true"')
    body = content[end:]
    return "---\n" + "\n".join(sanitized) + body


def _split_glob_list(raw: str) -> list[str]:
    """Split a comma-separated glob list. Commas inside `{a,b}` stay intact."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    for char in raw:
        if char == "{":
            depth += 1
            buf.append(char)
        elif char == "}":
            depth = max(0, depth - 1)
            buf.append(char)
        elif char == "," and depth == 0:
            part = "".join(buf).strip().strip("\"'")
            if part:
                parts.append(part)
            buf = []
        else:
            buf.append(char)
    part = "".join(buf).strip().strip("\"'")
    if part:
        parts.append(part)
    return parts


def cursor_rule_globs(content: str) -> list[str]:
    """Read Cursor rule `globs` as a list. Comma-separated strings and YAML lists both work."""
    match = FRONTMATTER_RE.match(content)
    if not match:
        return []
    items: list[str] = []
    collecting = False
    for line in match.group(1).splitlines():
        if not collecting:
            header = re.match(r"^globs:\s*(.*)$", line)
            if not header:
                continue
            raw = header.group(1).strip()
            if raw in {"", "|", ">", "|-", ">-", "|+", ">+"}:
                collecting = True
                continue
            return _split_glob_list(raw)
        if re.match(r"^[A-Za-z][A-Za-z0-9_-]*:\s*", line):
            break
        item = re.match(r"^\s*-\s+(.*)$", line)
        if not item:
            continue
        value = item.group(1).strip().strip("\"'")
        if value:
            items.append(value)
    return items


def cursor_rule_to_claude_rule(content: str) -> str:
    """Project a Cursor `.mdc` rule into a Claude `.claude/rules` markdown file.

    Claude only reads `paths`. `alwaysApply: true` omits frontmatter so the rule
    stays always-on, including when Cursor also set `globs`.
    """
    meta, body = parse_frontmatter(content)
    always = str(meta.get("alwaysApply", "")).lower() in {"true", "yes", "1"}
    paths = [] if always else cursor_rule_globs(content)
    text = body.lstrip("\n")
    if text and not text.endswith("\n"):
        text += "\n"
    if not paths:
        return text
    lines = ["---", "paths:"]
    for item in paths:
        lines.append(f"  - {json.dumps(item, ensure_ascii=False)}")
    lines.extend(["---", ""])
    return "\n".join(lines) + text


def cursor_rule_to_instruction_markdown(content: str) -> str:
    """Project a Cursor rule into plain instruction markdown.

    Gemini, OpenCode, and Pi have no `paths` field. `alwaysApply: true` omits
    scope. Other rules keep globs in an HTML comment ahead of the body.
    """
    meta, body = parse_frontmatter(content)
    always = str(meta.get("alwaysApply", "")).lower() in {"true", "yes", "1"}
    paths = [] if always else cursor_rule_globs(content)
    text = body.lstrip("\n")
    if text and not text.endswith("\n"):
        text += "\n"
    if not paths:
        return text
    return f"<!-- paths: {', '.join(paths)} -->\n\n{text}"


def mdc_to_markdown(content: str) -> str:
    """Strip Cursor-only rule keys; keep description as body preface if useful."""
    meta, body = parse_frontmatter(content)
    description = meta.get("description", "").strip()
    kept = []
    if description:
        kept.append(f"# {description}\n")
    kept.append(body.lstrip())
    return "\n".join(kept).rstrip() + "\n"


def command_stem(path: Path) -> str:
    return path.stem


def escape_toml_multiline(text: str) -> str:
    return text.replace('"""', '\\"""')


def markdown_command_to_toml(content: str, name: str) -> str:
    meta, body = parse_frontmatter(content)
    description = meta.get("description") or meta.get("title") or name
    prompt = body.strip()
    if not prompt:
        raise ValueError(f"command {name}: empty body, cannot convert to TOML")
    return (
        f'description = "{description.replace(chr(34), chr(92)+chr(34))}"\n'
        f'prompt = """\n{escape_toml_multiline(prompt)}\n"""\n'
    )


def display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path.resolve())
