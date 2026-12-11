"""Agent Plugins 1.0 package adapter.

Spec: https://agent-plugins.org/specification

Portable layout (directory is the package; v1 components are skills + MCP only):

  plugin.json
  skills/<name>/SKILL.md
  mcp.json          # only when the source declares MCP servers
  references/       # kept so skill paths like ../../references/*.md resolve for Codex

Cursor rules and commands are not v1 components. They are projected into
skills/ so Cursor and Codex can still load that content from this package.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlparse

from packaging.adapters.base import BaseAdapter
from packaging.core import (
    AGENT_ROOTS,
    SKILL_NAME_RE,
    iter_files,
    parse_frontmatter,
    plugin_source_dir,
    write_json,
)

PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
MANIFEST_KEYS = {
    "$schema",
    "name",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "license",
    "keywords",
    "extensions",
}
AUTHOR_KEYS = {"name", "email", "url"}
PLUGIN_NAME_RE = re.compile(
    r"^(?:[a-z0-9]|[a-z0-9](?:[a-z0-9]|[.-](?![.-]))*[a-z0-9])$"
)
ENV_PLACEHOLDER_RE = re.compile(r"\$\{env:([A-Za-z0-9_]+)\}")
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


class AgentPluginsAdapter(BaseAdapter):
    agent = "agent-plugins"

    def sync(self, name: str) -> Path:
        target = self._prepare_target(name)
        for component in ("skills", "commands", "rules", "scripts", "references", "assets"):
            path = target / component
            if path.exists():
                shutil.rmtree(path)
        for leftover in ("mcp.json", ".mcp.json", "plugin.json"):
            path = target / leftover
            if path.is_file():
                path.unlink()
        cursor_meta = target / ".cursor-plugin"
        if cursor_meta.exists():
            shutil.rmtree(cursor_meta)

        self._copy_skills(name, target)
        self._flatten_skills(target)
        # Skill bodies link to ../../references/…；Codex 读包时需要这份目录。
        self._copy_optional_dirs(name, target, ("references", "scripts", "assets"))
        self._project_rules_as_skills(name, target)
        self._project_commands_as_skills(name, target)
        self._write_mcp(name, target)
        self._write_manifest(name, target)
        self._write_readme(name, target)
        return target

    def validate(self, name: str) -> list[str]:
        target = self.target_dir(name)
        errors: list[str] = []
        manifest_path = target / "plugin.json"
        if not manifest_path.is_file():
            return [f"{manifest_path}: missing Agent Plugins manifest"]
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return [f"{manifest_path}: invalid JSON ({exc})"]
        if not isinstance(manifest, dict):
            return [f"{manifest_path}: manifest must be an object"]
        unknown = sorted(set(manifest) - MANIFEST_KEYS)
        if unknown:
            errors.append(f"{manifest_path}: unknown fields: {', '.join(unknown)}")
        if manifest.get("$schema") != PLUGIN_SCHEMA:
            errors.append(f"{manifest_path}: $schema must be {PLUGIN_SCHEMA}")
        plugin_name = manifest.get("name")
        if not isinstance(plugin_name, str) or not PLUGIN_NAME_RE.fullmatch(plugin_name):
            errors.append(f"{manifest_path}: invalid name {plugin_name!r}")
        elif len(plugin_name) > 64:
            errors.append(f"{manifest_path}: name longer than 64 characters")
        elif plugin_name != name:
            errors.append(f"{manifest_path}: name must be {name}")
        author = manifest.get("author")
        if author is not None:
            if not isinstance(author, dict) or set(author) - AUTHOR_KEYS:
                errors.append(f"{manifest_path}: author only allows name, email, url")
            elif any(not isinstance(value, str) for value in author.values()):
                errors.append(f"{manifest_path}: author fields must be strings")
        errors.extend(self._validate_skills(target))
        errors.extend(self._validate_mcp(name, target))
        if (target / ".cursor-plugin").exists():
            errors.append(f"{target}: must not contain .cursor-plugin")
        if (target / "rules").exists() or (target / "commands").exists():
            errors.append(
                f"{target}: Agent Plugins v1 has no rules/ or commands/; "
                "project them into skills/"
            )
        return errors

    def pack(self, name: str, output: Path | None = None) -> Path:
        target = self.target_dir(name)
        if not (target / "plugin.json").is_file():
            raise FileNotFoundError(
                f"sync {name} for agent-plugins first: {target}"
            )
        if output is None:
            return target
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(
            target,
            output,
            ignore=shutil.ignore_patterns("source-lock.json", ".DS_Store"),
        )
        return output

    def _write_manifest(self, name: str, target: Path) -> None:
        manifest = self._cursor_meta(name)
        plugin_json: dict = {
            "$schema": PLUGIN_SCHEMA,
            "name": name,
            "version": str(manifest.get("version") or "0.0.0"),
            "description": manifest.get("description")
            or manifest.get("displayName")
            or name,
            "license": manifest.get("license") or "MIT",
            "author": self._author(manifest),
        }
        keywords = manifest.get("keywords")
        if isinstance(keywords, list) and all(isinstance(item, str) for item in keywords):
            plugin_json["keywords"] = keywords
        homepage = manifest.get("homepage")
        if isinstance(homepage, str) and homepage.strip():
            plugin_json["homepage"] = homepage
        repository = manifest.get("repository")
        if isinstance(repository, str) and repository.strip():
            plugin_json["repository"] = repository
        write_json(target / "plugin.json", plugin_json)

    def _write_mcp(self, name: str, target: Path) -> None:
        servers, _skipped = self._portable_mcp(name)
        if not servers:
            return
        write_json(
            target / "mcp.json",
            {
                "$schema": MCP_SCHEMA,
                "mcpServers": servers,
            },
        )

    def _portable_mcp(self, name: str) -> tuple[dict, list[str]]:
        source = plugin_source_dir(name) / "mcp.json"
        if not source.is_file():
            return {}, []
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return {}, [f"{source}: invalid JSON ({exc})"]
        raw = data.get("mcpServers", data) if isinstance(data, dict) else None
        if not isinstance(raw, dict):
            return {}, [f"{source}: mcpServers must be an object"]
        servers: dict = {}
        skipped: list[str] = []
        for key, entry in raw.items():
            converted, reason = _convert_server(entry)
            if converted is None:
                skipped.append(f"{source}: server {key!r} skipped ({reason})")
                continue
            servers[str(key)] = converted
        return servers, skipped

    def _validate_skills(self, target: Path) -> list[str]:
        skills = target / "skills"
        if not skills.exists():
            return []
        if not skills.is_dir():
            return [f"{skills}: skills must be a directory"]
        errors: list[str] = []
        for child in sorted(skills.iterdir()):
            if not child.is_dir():
                errors.append(f"{child}: skill entries must be directories")
                continue
            skill_file = child / "SKILL.md"
            if not skill_file.is_file():
                errors.append(f"{child}: missing SKILL.md")
                continue
            if not SKILL_NAME_RE.fullmatch(child.name):
                errors.append(f"{child}: directory name is not a skill name")
            meta, _body = parse_frontmatter(skill_file.read_text(encoding="utf-8"))
            declared = str(meta.get("name") or "").strip().strip("\"'")
            if declared and declared != child.name:
                errors.append(
                    f"{skill_file}: name {declared!r} != dir {child.name}"
                )
        return errors

    def _validate_mcp(self, name: str, target: Path) -> list[str]:
        servers, skipped = self._portable_mcp(name)
        errors = list(skipped)
        mcp_path = target / "mcp.json"
        if not servers:
            if mcp_path.exists():
                errors.append(f"{mcp_path}: present but no portable MCP servers")
            return errors
        if not mcp_path.is_file():
            return errors + [f"{mcp_path}: missing mcp.json"]
        try:
            data = json.loads(mcp_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return errors + [f"{mcp_path}: invalid JSON ({exc})"]
        if data.get("$schema") != MCP_SCHEMA:
            errors.append(f"{mcp_path}: $schema must be {MCP_SCHEMA}")
        if set(data) != {"$schema", "mcpServers"}:
            errors.append(f"{mcp_path}: only $schema and mcpServers are allowed")
        if data.get("mcpServers") != servers:
            errors.append(f"{mcp_path}: mcpServers drifted from source conversion")
        return errors

    def _flatten_skills(self, target: Path) -> None:
        """Hoist nested skills to skills/<name>/ and align the directory with frontmatter name.

        Agent Plugins discovers only immediate children of skills/.
        """
        skills = target / "skills"
        if not skills.is_dir():
            return
        skill_files = sorted(
            skills.rglob("SKILL.md"),
            key=lambda path: (len(path.relative_to(skills).parts), path.as_posix()),
        )
        if not skill_files:
            return
        staging = target / ".skills-flat-tmp"
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir()
        used: set[str] = set()
        for skill_file in skill_files:
            content = skill_file.read_text(encoding="utf-8")
            meta, _body = parse_frontmatter(content)
            declared = str(meta.get("name") or skill_file.parent.name).strip().strip("\"'")
            skill_name = declared if SKILL_NAME_RE.fullmatch(declared) else _skill_name(declared)
            if skill_name in used:
                # Shallower skill already claimed this name.
                continue
            used.add(skill_name)
            dest = staging / skill_name
            _copy_skill_dir(skill_file.parent, dest)
            skill_md = dest / "SKILL.md"
            skill_md.write_text(
                _rewrite_skill_name(skill_md.read_text(encoding="utf-8"), skill_name),
                encoding="utf-8",
            )
        shutil.rmtree(skills)
        staging.rename(skills)

    def _project_rules_as_skills(self, name: str, target: Path) -> None:
        source = plugin_source_dir(name) / "rules"
        if not source.is_dir():
            return
        skills_root = target / "skills"
        skills_root.mkdir(parents=True, exist_ok=True)
        for path in sorted(iter_files(source)):
            if path.suffix.lower() not in {".mdc", ".md"}:
                continue
            content = path.read_text(encoding="utf-8")
            meta, body = parse_frontmatter(content)
            skill_name = _skill_name(path.stem)
            dest_dir = skills_root / skill_name
            if dest_dir.exists():
                skill_name = _skill_name(f"rule-{skill_name}")
                dest_dir = skills_root / skill_name
            dest_dir.mkdir(parents=True, exist_ok=True)
            description = (
                meta.get("description")
                or f"Coding rule projected from Cursor rules/{path.name}"
            )
            always = str(meta.get("alwaysApply", "")).lower() in {"true", "yes", "1"}
            globs = str(meta.get("globs") or "").strip()
            when = []
            if always:
                when.append("Apply whenever relevant in this session.")
            if globs:
                when.append(f"Prefer when working on files matching: {globs}")
            if not when:
                when.append("Use when the task matches this rule's domain.")
            full_description = f"{description}. {' '.join(when)}"
            skill_body = (
                "---\n"
                f"name: {skill_name}\n"
                f"description: {json.dumps(full_description, ensure_ascii=False)}\n"
                "---\n\n"
                f"{body.lstrip()}"
            )
            (dest_dir / "SKILL.md").write_text(skill_body, encoding="utf-8")

    def _project_commands_as_skills(self, name: str, target: Path) -> None:
        source = plugin_source_dir(name) / "commands"
        if not source.is_dir():
            return
        skills_root = target / "skills"
        skills_root.mkdir(parents=True, exist_ok=True)
        for path in sorted(source.glob("*.md")):
            meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
            skill_name = _skill_name(str(meta.get("name") or path.stem))
            dest_dir = skills_root / skill_name
            if dest_dir.exists():
                skill_name = _skill_name(f"command-{path.stem}")
                dest_dir = skills_root / skill_name
            dest_dir.mkdir(parents=True, exist_ok=True)
            description = meta.get("description") or f"Command {path.stem}"
            skill_body = (
                "---\n"
                f"name: {skill_name}\n"
                f"description: {json.dumps(str(description), ensure_ascii=False)}\n"
                "---\n\n"
                f"{body.lstrip()}"
            )
            (dest_dir / "SKILL.md").write_text(skill_body, encoding="utf-8")

    def _write_readme(self, name: str, target: Path) -> None:
        root = AGENT_ROOTS[self.agent]
        root.mkdir(parents=True, exist_ok=True)
        readme = root / "README.md"
        readme.write_text(
            "# agent-plugins\n\n"
            "> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 "
            "`python3 packaging/cli.py sync --agent agent-plugins`。见仓库根 `AGENTS.md`。\n\n"
            "符合 [Agent Plugins 1.0](https://agent-plugins.org/specification)："
            "清单字段以 `skills/` 与可选 `mcp.json` 为主；另保留 `references/` 等，"
            "以便技能内相对路径在 Codex 中可解析。\n"
            "Cursor `rules/` 与 `commands/` 投影为 skills。\n\n"
            "```bash\n"
            "python3 packaging/cli.py pack --agent agent-plugins --plugin <name>\n"
            "```\n\n"
            "Cursor 与 Codex 可直接加载 `agent-plugins/<name>/`；"
            "企业端也可 Import 根级 `.claude-plugin/marketplace.json`（`claude-plugins/`）。\n",
            encoding="utf-8",
        )
        _ = name
        _ = target


def _copy_skill_dir(source: Path, dest: Path) -> None:
    dest.mkdir(parents=True)
    for item in source.iterdir():
        if item.name == ".DS_Store":
            continue
        if item.is_dir() and any(item.rglob("SKILL.md")):
            continue
        if item.is_dir():
            shutil.copytree(item, dest / item.name)
        elif item.is_file():
            shutil.copy2(item, dest / item.name)


def _rewrite_skill_name(content: str, skill_name: str) -> str:
    if not content.startswith("---\n"):
        return (
            "---\n"
            f"name: {skill_name}\n"
            f"description: {json.dumps(skill_name, ensure_ascii=False)}\n"
            "---\n\n"
            f"{content.lstrip()}"
        )
    end = content.find("\n---", 4)
    if end < 0:
        return content
    frontmatter = content[4:end]
    lines = []
    replaced = False
    for line in frontmatter.splitlines():
        if line.startswith("name:"):
            lines.append(f"name: {skill_name}")
            replaced = True
        else:
            lines.append(line)
    if not replaced:
        lines.insert(0, f"name: {skill_name}")
    return "---\n" + "\n".join(lines) + content[end:]


def _skill_name(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")
    if not slug or not SKILL_NAME_RE.fullmatch(slug):
        slug = "skill"
    return slug


def _convert_server(entry: object) -> tuple[dict | None, str]:
    if not isinstance(entry, dict):
        return None, "entry is not an object"
    if "url" in entry:
        return _convert_remote(entry)
    if "command" in entry:
        return _convert_stdio(entry)
    return None, "missing command or url"


def _convert_stdio(entry: dict) -> tuple[dict | None, str]:
    command = str(entry.get("command") or "").strip()
    if not command or any(char.isspace() for char in command):
        return None, "command must be a single executable token"
    if command.startswith("../") or command.startswith("/"):
        return None, "command must be a bare name or ./ path"
    server: dict = {"type": "stdio", "command": command}
    args = entry.get("args")
    if isinstance(args, list) and all(isinstance(item, str) for item in args):
        server["args"] = args
    env = entry.get("env")
    if isinstance(env, dict):
        cleaned: dict[str, str] = {}
        for key, value in env.items():
            if key in {"PLUGIN_ROOT", "PLUGIN_DATA"} or not isinstance(value, str):
                continue
            if ENV_PLACEHOLDER_RE.search(value):
                # Cursor ${env:NAME} is not an Agent Plugins placeholder.
                # Omit it so a client may still inherit the ambient variable.
                continue
            cleaned[str(key)] = value
        if cleaned:
            server["env"] = cleaned
    cwd = entry.get("cwd")
    if isinstance(cwd, str) and (
        cwd.startswith("./")
        or cwd == "${PLUGIN_ROOT}"
        or cwd.startswith("${PLUGIN_ROOT}/")
        or cwd == "${PLUGIN_DATA}"
        or cwd.startswith("${PLUGIN_DATA}/")
    ):
        server["cwd"] = cwd
    return server, ""


def _convert_remote(entry: dict) -> tuple[dict | None, str]:
    url = str(entry.get("url") or "").strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None, "url must be absolute http(s)"
    if parsed.username or parsed.fragment:
        return None, "url must not contain user info or a fragment"
    host = (parsed.hostname or "").lower()
    loopback = host in LOOPBACK_HOSTS
    if parsed.scheme == "http" and not loopback:
        return None, "non-loopback HTTP is not allowed"
    kind = "sse" if url.rstrip("/").endswith("/sse") else "streamable-http"
    server: dict = {"type": kind, "url": url}
    headers = entry.get("headers")
    if isinstance(headers, dict) and headers:
        if not all(isinstance(key, str) and isinstance(value, str) for key, value in headers.items()):
            return None, "headers must be an object of strings"
        folded = [key.lower() for key in headers]
        if len(folded) != len(set(folded)):
            return None, "duplicate header names"
        server["headers"] = headers
    return server, ""
