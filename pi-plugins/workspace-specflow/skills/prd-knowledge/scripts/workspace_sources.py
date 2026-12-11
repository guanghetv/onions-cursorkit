#!/usr/bin/env python3
"""Resolve a specs registry from a standalone PRD workbench using read-only Git calls."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit


REGISTRY_FILES = (Path("workspace-repos.json"), Path("scripts/workspace-repos.json"))
DEFAULT_CONFIG = Path(__file__).resolve().parents[3] / "知识库" / "workspace.local.json"
STATES = {
    "readable": "可读",
    "no_path": "未配置本地路径",
    "missing": "本地目录缺失",
    "not_git_root": "目录并非独立 Git 工作树根",
    "no_commit": "当前提交不可读",
    "wrong_origin": "本地来源与注册仓不符",
    "unverified_origin": "缺少可核对的本地来源",
}


def read_json(path):
    try:
        with path.open(encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取 JSON 文件 {path}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"JSON 文件需要是对象 {path}")
    return value


def absolute_path(value, base):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("路径需要是非空字符串。")
    if re.match(r"^[a-z][a-z0-9+.-]*://", value, re.IGNORECASE):
        raise ValueError("请填写本机目录路径。")
    return (base / Path(value).expanduser()).resolve()


def find_registry(root):
    return next((root / name for name in REGISTRY_FILES if (root / name).is_file()), None)


def binding(args):
    cwd = Path.cwd()
    config_path = absolute_path(str(args.config or DEFAULT_CONFIG), cwd)
    try:
        config = read_json(config_path) if args.config or config_path.exists() else {}
        configured_root = absolute_path(config["specs_root"], config_path.parent) if "specs_root" in config else None
    except ValueError:
        if args.config or not (args.specs_root or os.environ.get("PRD_SPECS_ROOT")):
            raise
        config, configured_root = {}, None
    if args.specs_root:
        root, via = absolute_path(args.specs_root, cwd), "--specs-root"
    elif os.environ.get("PRD_SPECS_ROOT"):
        root, via = absolute_path(os.environ["PRD_SPECS_ROOT"], cwd), "PRD_SPECS_ROOT"
    elif configured_root:
        root, via = configured_root, "workspace.local.json"
    else:
        def is_specs(path):
            return find_registry(path) or (args.find_docs and (path / "requirements").is_dir())

        root = next((p for p in (cwd, *cwd.parents) if is_specs(p)), None)
        via = "当前 specs 目录"
        if not root and is_specs(Path.home() / "aiclass-specs"):
            root, via = Path.home() / "aiclass-specs", "~/aiclass-specs"
        if not root:
            raise ValueError("尚未绑定 specs。可传入 --specs-root 或设置 PRD_SPECS_ROOT。")
    registry = find_registry(root)
    if not registry and not args.find_docs:
        raise ValueError(f"在指定的 specs 根目录中找不到 workspace-repos.json 或 scripts/workspace-repos.json：{root}")
    overrides = config.get("repo_paths", {}) if root == configured_root else {}
    if not isinstance(overrides, dict):
        raise ValueError("repo_paths 需要是以注册名为键的对象。")
    return root, via, registry, {name: absolute_path(path, config_path.parent) for name, path in overrides.items()}


def remote_identity(remote):
    """Return a host/path pair without userinfo, query parameters or fragments."""
    if not remote or not isinstance(remote, str):
        return None
    try:
        if "://" in remote:
            url = urlsplit(remote)
            if url.scheme not in {"http", "https", "ssh", "git"}:
                return None
            host, path = url.hostname, url.path
        else:
            match = re.fullmatch(r"(?:[^@/\s]+@)?([A-Za-z0-9.-]+):([^?#]+)", remote)
            if not match:
                return None
            host, path = match.groups()
    except ValueError:
        return None
    if not host:
        return None
    path = path.strip("/")
    if path.endswith(".git"):
        path = path[:-4]
    parts = path.split("/")
    if not parts or any(p in {"", ".", ".."} or not re.fullmatch(r"[\w.-]+", p) for p in parts):
        return None
    return host.lower(), "/".join(parts)


def git_field(directory, *args):
    process = subprocess.run(
        ["git", "--no-optional-locks", "-C", str(directory), *args],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, check=False, env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0"),
    )
    return process.stdout.strip() if process.returncode == 0 else None


def locate_repos(registry):
    entries = read_json(registry).get("repos")
    if not isinstance(entries, list):
        raise ValueError("仓库注册表缺少 repos 数组。")
    names = set()
    for entry in entries:
        name = entry.get("name") if isinstance(entry, dict) else None
        if not isinstance(name, str) or not name.strip() or any(c in name for c in "\r\n\t"):
            raise ValueError("仓库注册表包含无有效 name 的条目。")
        if name in names:
            raise ValueError(f"仓库注册名重复，请核对 {name}")
        names.add(name)
    return entries


def describe(entry, root, overrides):
    name = entry["name"]
    expected = remote_identity(entry.get("remote"))
    path = overrides.get(name)
    if path is None and entry.get("path"):
        path = absolute_path(entry["path"], root)
    row = {
        "name": name, "registered_remote": bool(entry.get("remote")), "namespace": expected[1] if expected else None,
        "path": str(path) if path else None, "state": "no_path", "branch": None, "commit": None
    }
    if path is None:
        return row
    if not path.is_dir():
        row["state"] = "missing"
        return row
    top = git_field(path, "rev-parse", "--show-toplevel")
    if top is None or Path(top).resolve() != path:
        row["state"] = "not_git_root"
        return row
    if entry.get("remote"):
        local_origin = remote_identity(git_field(path, "remote", "get-url", "origin"))
        if not expected or not local_origin:
            row["state"] = "unverified_origin"
            return row
        if local_origin != expected:
            row["state"] = "wrong_origin"
            return row
    commit = git_field(path, "rev-parse", "--verify", "HEAD^{commit}")
    if not commit:
        row["state"] = "no_commit"
        return row
    row.update(state="readable", commit=commit, branch=git_field(path, "symbolic-ref", "--short", "-q", "HEAD"))
    return row


def project_documents(root, term):
    base = root / "requirements"
    if not base.is_dir():
        raise ValueError(f"指定的 specs 没有需求资料目录 {base}")
    term = term.strip().casefold()
    if not term:
        raise ValueError("请输入需求名或其中连续的几个字。")
    formats = {".md", ".pdf", ".docx", ".xlsx", ".html", ".xmind", ".drawio", ".svg",
               ".png", ".jpg", ".jpeg", ".webp", ".txt"}
    skipped = {"node_modules", "__pycache__", "dist", "build"}
    hits = []
    for folder in base.iterdir():
        if folder.is_symlink() or not folder.is_dir() or term not in folder.name.casefold():
            continue
        for directory, dirs, names in os.walk(folder):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in skipped]
            for name in names:
                path = Path(directory) / name
                if not name.startswith(".") and path.suffix.lower() in formats and not path.is_symlink():
                    hits.append(str(path.relative_to(root)))
    return sorted(hits, key=lambda p: (Path(p).name.casefold() != "prd.md", len(Path(p).parts), p))


def run(args):
    root, via, registry, overrides = binding(args)
    if args.find_docs:
        hits = project_documents(root, args.find_docs)
        return {"specs_root": str(root), "binding": via, "query": args.find_docs,
                "total": len(hits), "documents": hits[:args.limit]}
    entries = locate_repos(registry)
    if args.repo:
        entries = [entry for entry in entries if entry["name"] == args.repo]
        if not entries:
            raise ValueError(f"仓库注册表中没有 {args.repo}")
    return {"specs_root": str(root), "binding": via, "registry": str(registry),
            "repos": [describe(entry, root, overrides) for entry in entries]}


def main():
    parser = argparse.ArgumentParser(description="列出注册仓的本地只读状态、目录、分支和当前提交。")
    parser.add_argument("--specs-root", help="specs 根目录。可传相对于当前目录的路径。")
    parser.add_argument("--config", help="本机绑定 JSON，默认读取 知识库/workspace.local.json。")
    select = parser.add_mutually_exclusive_group()
    select.add_argument("--repo", help="只核对一个注册名。")
    select.add_argument("--find-docs", help="按需求目录名查 specs 的 requirements 下的 PRD、图片、原型等资料。")
    parser.add_argument("--limit", type=int, default=15, help="资料最多显示条数，默认 15。")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit 需要大于零")
    try:
        result = run(args)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.find_docs:
        print(f"资料根目录  {result['specs_root']}（{result['binding']}）")
        print(f"匹配 {result['total']} 份，显示 {len(result['documents'])} 份")
        for document in result["documents"]:
            print(document)
    else:
        print(f"注册表  {result['registry']}（{result['binding']}）")
        for row in result["repos"]:
            version = f"  {row['branch'] or 'detached HEAD'}  {row['commit']}" if row["commit"] else ""
            print(f"{row['name']}  {STATES[row['state']]}  {row['path'] or '—'}{version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
