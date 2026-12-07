"""Claude Code plugin adapter (official plugin layout).

Spec: https://code.claude.com/docs/zh-CN/plugins/create
Manifest: https://code.claude.com/docs/en/plugins/manifest-reference

Standard layout under plugin root:
  .claude-plugin/plugin.json   # metadata only; components auto-discovered
  skills/<name>/SKILL.md
  commands/*.md                # legacy; prefer skills for new content
  agents/*.md
  hooks/hooks.json
  .mcp.json

Cursor `rules/*.mdc` is not a Claude plugin component that auto-loads.
Project it to `rules/*.md` + `hooks/hooks.json` +
`scripts/onion-rules.js`: SessionStart injects alwaysApply rules;
PostToolUse injects glob-scoped rules when Read/Edit/Write paths match.
Do not declare a `rules` key in plugin.json, and do not fold rules into
`skills/`.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from packaging.adapters.base import BaseAdapter
from packaging.core import (
    AGENT_ROOTS,
    REPO_ROOT,
    load_marketplace,
    parse_frontmatter,
    plugin_source_dir,
    write_json,
)
from packaging.rules_inject import (
    COMMAND_HOOK_JS,
    claude_hooks_json,
    rule_records,
    validate_rule_markdown,
    write_command_hook_script,
    write_rule_markdown_files,
)

# Known Claude plugin.json top-level keys (extras are stripped with warnings).
ALLOWED_MANIFEST_KEYS = {
    "$schema",
    "name",
    "displayName",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "license",
    "keywords",
    "metadata",
    "icon",
    "documentationUrl",
    "supportUrl",
    "privacyPolicyUrl",
    "termsOfServiceUrl",
    "defaultEnabled",
    "engines",
    "dependencies",
    "network",
    "userConfig",
    "types",
    "skills",
    "commands",
    "agents",
    "hooks",
    "mcpServers",
    "lspServers",
    "outputStyles",
    "channels",
    "experimental",
}


class ClaudeAdapter(BaseAdapter):
    agent = "claude"

    def sync(self, name: str) -> Path:
        target = self._prepare_target(name)
        for component in (
            "skills",
            "commands",
            "rules",
            "scripts",
            "references",
            "assets",
            "hooks",
        ):
            path = target / component
            if path.exists():
                shutil.rmtree(path)
        claude_rules = target / ".claude" / "rules"
        if claude_rules.exists():
            shutil.rmtree(claude_rules)
        claude_dir = target / ".claude"
        if claude_dir.is_dir() and not any(claude_dir.iterdir()):
            claude_dir.rmdir()
        for leftover in (".mcp.json", "mcp.json"):
            path = target / leftover
            if path.exists():
                path.unlink()

        self._copy_skills(name, target)
        self._project_rules_as_hooks(name, target)
        self._copy_commands_md(name, target)
        self._copy_optional_dirs(name, target, ("scripts", "references", "assets"))
        # Re-write hook script after optional scripts copy so source scripts
        # cannot overwrite the generated injector.
        if (target / "hooks" / "hooks.json").is_file():
            write_command_hook_script(target / "scripts")

        source = plugin_source_dir(name)
        mcp_src = source / "mcp.json"
        if mcp_src.is_file():
            write_json(target / ".mcp.json", self._normalize_mcp(mcp_src))

        manifest = self._cursor_meta(name)
        # Metadata-only manifest: default skills/ and commands/ are auto-scanned.
        # Declaring commands would *replace* the default folder scan.
        plugin_json: dict = {
            "name": manifest.get("name", name),
            "version": str(manifest.get("version") or "0.0.0"),
            "description": manifest.get("description")
            or manifest.get("displayName")
            or name,
            "author": self._author(manifest),
            "license": manifest.get("license") or "MIT",
        }
        if manifest.get("displayName"):
            plugin_json["displayName"] = manifest["displayName"]
        if manifest.get("keywords"):
            plugin_json["keywords"] = manifest["keywords"]
        write_json(target / ".claude-plugin" / "plugin.json", plugin_json)
        self._write_marketplace()
        return target

    def _normalize_mcp(self, mcp_src: Path) -> dict:
        """Rewrite Cursor mcp.json into Claude `.mcp.json` shape."""
        data = json.loads(mcp_src.read_text(encoding="utf-8"))
        servers = data.get("mcpServers", data) if isinstance(data, dict) else {}
        if not isinstance(servers, dict):
            return {"mcpServers": {}}
        normalized: dict = {}
        for key, entry in servers.items():
            if not isinstance(entry, dict):
                continue
            item = dict(entry)
            if "url" in item and "type" not in item:
                # Remote MCP must declare type or Claude drops the entry.
                url = str(item.get("url") or "")
                item["type"] = "sse" if url.rstrip("/").endswith("/sse") else "http"
            # Cursor ${env:VAR} → Claude ${VAR} for env values
            env = item.get("env")
            if isinstance(env, dict):
                fixed = {}
                for ek, ev in env.items():
                    if isinstance(ev, str):
                        fixed[ek] = re.sub(
                            r"\$\{env:([A-Za-z0-9_]+)\}", r"${\1}", ev
                        )
                    else:
                        fixed[ek] = ev
                item["env"] = fixed
            normalized[key] = item
        return {"mcpServers": normalized}

    def _write_marketplace(self) -> None:
        """Write Claude marketplace parallel to Cursor's, matching cursor/plugins layout.

        Repo root:
          .cursor-plugin/marketplace.json  → source under plugins/
          .claude-plugin/marketplace.json  → source under claude-plugins/

        Same pattern as https://github.com/cursor/plugins (sibling marketplaces;
        Claude entries may point at a Claude-specific path, e.g. pstack →
        harness/pstack/claude-code).
        """
        plugin_root = AGENT_ROOTS["claude"]
        plugin_root.mkdir(parents=True, exist_ok=True)
        entries = []
        for item in load_marketplace():
            name = str(item["source"])
            if not (plugin_root / name / ".claude-plugin" / "plugin.json").is_file():
                continue
            entries.append(
                {
                    "name": item.get("name", name),
                    # Paths resolve from marketplace root (repo root), like official
                    # `.claude-plugin/marketplace.json` → `./harness/pstack/claude-code`.
                    "source": f"./claude-plugins/{name}",
                    "description": item.get("description", name),
                }
            )
        marketplace = {
            "name": "onions-plugins",
            "owner": {"name": "洋葱学园", "email": "lihui@guanghe.tv"},
            "metadata": {
                "description": "洋葱插件（Claude Code marketplace，与 .cursor-plugin 平行）",
                "version": "0.1.0",
            },
            "plugins": entries,
        }
        # Primary: repo-root sibling of .cursor-plugin (official pattern)
        write_json(REPO_ROOT / ".claude-plugin" / "marketplace.json", marketplace)
        mirror = plugin_root / ".claude-plugin" / "marketplace.json"
        if mirror.is_file():
            mirror.unlink()
        mirror_dir = plugin_root / ".claude-plugin"
        if mirror_dir.is_dir() and not any(mirror_dir.iterdir()):
            mirror_dir.rmdir()
        readme = plugin_root / "README.md"
        readme.write_text(
            "# claude-plugins\n\n"
            "> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 "
            "`python3 packaging/cli.py sync --agent claude`。见仓库根 `AGENTS.md`。\n\n"
            "由 `packaging/cli.py` 从 `plugins/` 投影，符合 "
            "[Claude Code 插件规范](https://code.claude.com/docs/zh-CN/plugins/create)。\n\n"
            "## 与 Cursor 平行的 marketplace（对齐 cursor/plugins）\n\n"
            "仓库根同时有：\n\n"
            "- `.cursor-plugin/marketplace.json` → `plugins/<name>/`\n"
            "- `.claude-plugin/marketplace.json` → `claude-plugins/<name>/`\n\n"
            "每个 Claude 插件根含 `.claude-plugin/plugin.json` + `skills/` / "
            "`commands/` / `hooks/` / `.mcp.json`。`skills/` 只镜像源 skills，"
            "`commands/` 只镜像源 commands。Cursor `rules/*.mdc` 投影为 "
            "`rules/*.md`，由 `hooks/hooks.json` + "
            "`scripts/onion-rules.js` 注入：`alwaysApply: true` 在 "
            "`SessionStart` 进入上下文，其余规则在 `Read` / `Edit` / `Write` / "
            "`Bash` 命中 `globs` 时注入。插件启用后即可分发，不必再拷 "
            "`.claude/rules`。\n\n"
            "## 校验 / 加载\n\n"
            "```bash\n"
            "claude plugin validate ./claude-plugins/<name>\n"
            "claude --plugin-dir ./claude-plugins/<name>\n"
            "python3 packaging/cli.py check --agent claude --all\n"
            "```\n",
            encoding="utf-8",
        )

    def _project_rules_as_hooks(self, name: str, target: Path) -> None:
        records = rule_records(plugin_source_dir(name) / "rules")
        if not records:
            return
        write_rule_markdown_files(target, records)
        hooks_dir = target / "hooks"
        hooks_dir.mkdir(parents=True, exist_ok=True)
        write_json(hooks_dir / "hooks.json", claude_hooks_json())
        write_command_hook_script(target / "scripts")

    def _validate_component_split(self, name: str, target: Path) -> list[str]:
        source = plugin_source_dir(name)
        errors: list[str] = []
        records = rule_records(source / "rules")
        hooks_path = target / "hooks" / "hooks.json"
        script_path = target / "scripts" / "onion-rules.js"
        rules_dir = target / "rules"
        legacy = target / ".claude" / "rules"
        if legacy.exists():
            errors.append(
                f"{legacy}: remove .claude/rules; rules load through plugin hooks"
            )
        if not records:
            if hooks_path.exists():
                errors.append(f"{hooks_path}: hooks written without rules")
            if rules_dir.exists():
                errors.extend(validate_rule_markdown(rules_dir, [], "Claude"))
        else:
            errors.extend(validate_rule_markdown(rules_dir, records, "Claude"))
            if not hooks_path.is_file():
                errors.append(f"{hooks_path}: missing Claude rules hooks")
            else:
                try:
                    hooks = json.loads(hooks_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    errors.append(f"{hooks_path}: invalid JSON ({exc})")
                else:
                    if hooks != claude_hooks_json():
                        errors.append(f"{hooks_path}: Claude hooks drifted")
            if not script_path.is_file():
                errors.append(f"{script_path}: missing onion-rules hook script")
            elif script_path.read_text(encoding="utf-8") != COMMAND_HOOK_JS:
                errors.append(f"{script_path}: onion-rules hook script drifted")
        source_skills = source / "skills"
        source_names = (
            {path.name for path in source_skills.iterdir() if path.is_dir()}
            if source_skills.is_dir()
            else set()
        )
        skills_dst = target / "skills"
        if skills_dst.is_dir():
            for child in skills_dst.iterdir():
                if child.is_dir() and child.name not in source_names:
                    errors.append(
                        f"{child}: skill is not in plugins/{name}/skills; "
                        "do not project rules into skills"
                    )
        return errors

    def validate(self, name: str) -> list[str]:
        target = self.target_dir(name)
        errors: list[str] = []
        manifest_path = target / ".claude-plugin" / "plugin.json"
        if not manifest_path.is_file():
            return [f"{manifest_path}: missing Claude plugin manifest"]
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return [f"{manifest_path}: invalid JSON ({exc})"]
        if not manifest.get("name"):
            errors.append(f"{manifest_path}: missing name")
        if not str(manifest.get("license") or "").strip():
            errors.append(f"{manifest_path}: missing license (SPDX or LICENSE file)")
        unknown = sorted(set(manifest) - ALLOWED_MANIFEST_KEYS)
        if unknown:
            errors.append(
                f"{manifest_path}: unknown Claude fields: {', '.join(unknown)}"
            )
        if "rules" in manifest:
            errors.append(
                f"{manifest_path}: `rules` is not a Claude plugin field; "
                "project Cursor rules through hooks instead"
            )
        errors.extend(self._validate_component_split(name, target))
        # Default-layout keys should not replace/duplicate discovery unnecessarily
        if manifest.get("commands") in ("./commands/", "./commands"):
            errors.append(
                f"{manifest_path}: omit commands when using default commands/ "
                "(declaring it replaces default scan)"
            )
        skills = target / "skills"
        if skills.is_dir():
            for skill_file in skills.rglob("SKILL.md"):
                content = skill_file.read_text(encoding="utf-8")
                meta, _ = parse_frontmatter(content)
                if not meta.get("name") or not meta.get("description"):
                    errors.append(
                        f"{skill_file}: SKILL.md needs name and description frontmatter"
                    )
        mirror = AGENT_ROOTS["claude"] / ".claude-plugin" / "marketplace.json"
        if mirror.exists():
            errors.append(
                f"{mirror}: Claude marketplace belongs only at "
                f"{REPO_ROOT / '.claude-plugin' / 'marketplace.json'}"
            )
        root_marketplace = REPO_ROOT / ".claude-plugin" / "marketplace.json"
        if not root_marketplace.is_file():
            errors.append(
                f"{root_marketplace}: missing repo-root Claude marketplace "
                "(should sit parallel to .cursor-plugin/marketplace.json)"
            )
        else:
            data = json.loads(root_marketplace.read_text(encoding="utf-8"))
            by_name = {
                entry.get("name"): entry for entry in data.get("plugins", [])
            }
            entry = by_name.get(name) or by_name.get(manifest.get("name"))
            if not entry:
                errors.append(f"{root_marketplace}: plugin {name} not listed")
            else:
                expected = f"./claude-plugins/{name}"
                if entry.get("source") != expected:
                    errors.append(
                        f"{root_marketplace}: {name} source must be {expected!r}, "
                        f"got {entry.get('source')!r}"
                    )
        if (target / ".cursor-plugin").exists():
            errors.append(f"{target}: must not contain .cursor-plugin")
        # Isolation: Claude marketplace must not live only under plugins/
        if (REPO_ROOT / "plugins" / name / ".claude-plugin").exists():
            errors.append(
                f"plugins/{name}/.claude-plugin: keep Claude manifests under "
                "claude-plugins/ (Cursor source stays plugins/); use parallel "
                "root marketplaces like cursor/plugins"
            )

        # Prefer official CLI when available (ignore directory-catalog icon/license noise)
        claude_bin = shutil.which("claude")
        if claude_bin:
            try:
                proc = subprocess.run(
                    [claude_bin, "plugin", "validate", str(target)],
                    capture_output=True,
                    text=True,
                    timeout=60,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                errors.append(f"{target}: claude plugin validate failed to run ({exc})")
            else:
                combined = (proc.stdout or "") + (proc.stderr or "")
                hard = []
                if "Unknown field" in combined:
                    hard.append("unknown manifest field")
                if re.search(r"✘ Found \d+ errors?:", combined):
                    hard.append("manifest/MCP validation errors")
                if hard:
                    detail = "; ".join(
                        line.strip()
                        for line in combined.splitlines()
                        if "Unknown field" in line
                        or line.strip().startswith("❯")
                        or re.match(r"✘ Found \d+ errors?:", line.strip())
                    )[:500]
                    errors.append(
                        f"{target}: claude plugin validate ({', '.join(hard)}): "
                        f"{detail or 'see claude plugin validate output'}"
                    )
        return errors
