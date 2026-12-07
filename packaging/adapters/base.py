"""Base adapter helpers for projecting Cursor plugins."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from packaging.core import (
    SKILL_NAME_RE,
    agent_plugin_dir,
    clear_dir,
    copy_tree,
    iter_files,
    mdc_to_markdown,
    parse_frontmatter,
    plugin_source_dir,
    read_cursor_manifest,
    sanitize_skill_frontmatter,
)


class BaseAdapter:
    agent: str

    def target_dir(self, name: str) -> Path:
        return agent_plugin_dir(self.agent, name)

    def sync(self, name: str) -> Path:
        raise NotImplementedError

    def validate(self, name: str) -> list[str]:
        raise NotImplementedError

    def pack(self, name: str, output: Path | None = None) -> Path:
        """Default pack: ensure sync tree exists; return target dir."""
        target = self.target_dir(name)
        if not target.is_dir():
            raise FileNotFoundError(f"missing projected plugin: {target}; run sync")
        return target

    def _prepare_target(self, name: str) -> Path:
        target = self.target_dir(name)
        target.mkdir(parents=True, exist_ok=True)
        return target

    def _reset_component(self, target: Path, component: str) -> Path:
        path = target / component
        clear_dir(path)
        return path

    def _copy_skills(self, name: str, target: Path) -> None:
        source = plugin_source_dir(name) / "skills"
        if not source.is_dir():
            return
        dest = target / "skills"
        if dest.exists():
            import shutil

            shutil.rmtree(dest)
        copy_tree(source, dest)
        for skill_file in dest.rglob("SKILL.md"):
            skill_file.write_text(
                sanitize_skill_frontmatter(skill_file.read_text(encoding="utf-8")),
                encoding="utf-8",
            )

    def _copy_commands_md(self, name: str, target: Path) -> None:
        source = plugin_source_dir(name) / "commands"
        if not source.is_dir():
            return
        dest = self._reset_component(target, "commands")
        for path in sorted(source.glob("*.md")):
            shutil.copy2(path, dest / path.name)

    def _copy_rules_as_md(self, name: str, target: Path) -> None:
        source = plugin_source_dir(name) / "rules"
        if not source.is_dir():
            return
        dest = self._reset_component(target, "rules")
        for path in sorted(iter_files(source)):
            if path.suffix.lower() not in {".mdc", ".md"}:
                continue
            content = path.read_text(encoding="utf-8")
            out_name = path.stem + ".md"
            if path.suffix.lower() == ".mdc":
                content = mdc_to_markdown(content)
            (dest / out_name).write_text(content, encoding="utf-8")

    def _project_rules_as_skills(self, name: str, target: Path) -> None:
        """Cursor rules → skills for clients that have no rules/ component."""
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
            stem = path.stem
            skill_name = stem if SKILL_NAME_RE.fullmatch(stem) else re.sub(
                r"[^a-z0-9]+", "-", stem.lower()
            ).strip("-")
            if not skill_name:
                skill_name = f"rule-{path.stem}"
            dest_dir = skills_root / skill_name
            if dest_dir.exists():
                skill_name = f"rule-{skill_name}"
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

    def _validate_skills_match_source(self, name: str, target: Path) -> list[str]:
        source_skills = plugin_source_dir(name) / "skills"
        source_names = (
            {path.name for path in source_skills.iterdir() if path.is_dir()}
            if source_skills.is_dir()
            else set()
        )
        errors: list[str] = []
        skills_dst = target / "skills"
        if not skills_dst.is_dir():
            return errors
        for child in skills_dst.iterdir():
            if child.is_dir() and child.name not in source_names:
                errors.append(
                    f"{child}: skill is not in plugins/{name}/skills; "
                    "do not project rules into skills"
                )
        return errors

    def _validate_rules_projected(self, name: str, target: Path) -> list[str]:
        source = plugin_source_dir(name) / "rules"
        if not source.is_dir():
            return []
        errors: list[str] = []
        for path in sorted(iter_files(source)):
            if path.suffix.lower() not in {".mdc", ".md"}:
                continue
            stem = path.stem
            skill_name = stem if SKILL_NAME_RE.fullmatch(stem) else re.sub(
                r"[^a-z0-9]+", "-", stem.lower()
            ).strip("-") or f"rule-{stem}"
            direct = target / "skills" / skill_name / "SKILL.md"
            prefixed = target / "skills" / f"rule-{skill_name}" / "SKILL.md"
            if not direct.is_file() and not prefixed.is_file():
                errors.append(f"{direct}: missing skill projected from rules/{path.name}")
        return errors

    def _copy_optional_dirs(self, name: str, target: Path, dirs: tuple[str, ...]) -> None:
        source_root = plugin_source_dir(name)
        for dirname in dirs:
            source = source_root / dirname
            if source.is_dir():
                dest = target / dirname
                if dest.exists():
                    shutil.rmtree(dest)
                copy_tree(source, dest)

    def _cursor_meta(self, name: str) -> dict:
        return read_cursor_manifest(name)

    def _author(self, manifest: dict) -> dict:
        author = manifest.get("author") or {}
        if isinstance(author, dict) and author.get("name"):
            return {"name": author["name"], **(
                {"email": author["email"]} if author.get("email") else {}
            )}
        return {"name": "洋葱学园"}
