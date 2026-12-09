#!/usr/bin/env python3
"""Heuristic scanner for HarmonyOS perf / leak candidates."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

SKIP_DIR_NAMES = {
    ".git",
    "oh_modules",
    "node_modules",
    "build",
    ".hvigor",
    "ohosTest",
    ".cxx",
    "CMakeFiles",
}
SKIP_NAME_RE = re.compile(r"(test_|mock_|\.spec\.|\.test\.|_test\.|Test\.ets$)", re.I)
SOURCE_EXTS = {".ets", ".ts", ".js", ".jsx", ".tsx", ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".hxx"}
C_EXTS = {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".hxx"}
JS_EXTS = {".ets", ".ts", ".js", ".jsx", ".tsx"}

ON_WHITELIST = ("netcon", "netconnection", "netconn")

C_PAIRS = [
    ("napi_create_reference", "napi_delete_reference", "high", "Node-API"),
    ("napi_open_handle_scope", "napi_close_handle_scope", "high", "Node-API"),
    ("napi_create_async_work", "napi_delete_async_work", "medium", "Node-API"),
    ("OH_Drawing_CanvasCreate", "OH_Drawing_CanvasDestroy", "medium", "Graphics"),
    ("OH_NativeBuffer_Alloc", "OH_NativeBuffer_Unreference", "medium", "Graphics"),
    ("OH_NativeVSync_Create", "OH_NativeVSync_Destroy", "medium", "Graphics"),
    ("OH_PixelmapNative_CreatePixelmap", "OH_PixelmapNative_Destroy", "high", "Media"),
    ("OH_ArkWeb_CreateResponse", "OH_ArkWeb_DestroyResponse", "high", "ArkWeb"),
]

JS_PAIRS = [
    ("Animator.create", ".finish()", "high", "ArkUI"),
    ("new BuilderNode", ".dispose()", "high", "ArkUI"),
    ("new ComponentContent", ".dispose()", "medium", "ArkUI"),
    ("createAVPlayer", ".release()", "medium", "Media"),
    ("createImageSource", ".release()", "medium", "Media"),
    ("createPixelMap", ".release()", "high", "Media"),
    ("getEffectPixelMap", ".release()", "high", "Media"),
    ("setInterval", "clearInterval", "high", "Timer"),
]


def should_skip_dir(name: str) -> bool:
    return name in SKIP_DIR_NAMES or name.startswith(".")


def iter_source_files(root: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not should_skip_dir(d)]
        for filename in filenames:
            path = Path(dirpath) / filename
            if path.suffix.lower() not in SOURCE_EXTS:
                continue
            if SKIP_NAME_RE.search(filename):
                continue
            yield path


def strip_comments(text: str, is_c: bool) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    if is_c:
        text = re.sub(r"//.*?$", "", text, flags=re.M)
    else:
        text = re.sub(r"//.*?$", "", text, flags=re.M)
    return text


def add_issue(
    issues: List[Dict[str, Any]],
    path: Path,
    root: Path,
    line: int,
    category: str,
    confidence: str,
    message: str,
    snippet: str,
    auto_fix: bool,
) -> None:
    issues.append(
        {
            "file": str(path.relative_to(root)),
            "line": line,
            "category": category,
            "confidence": confidence,
            "message": message,
            "snippet": snippet.strip()[:240],
            "autoFixCandidate": auto_fix,
        }
    )


def line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def snippet_at(lines: List[str], lineno: int) -> str:
    idx = max(0, lineno - 1)
    return lines[idx] if idx < len(lines) else ""


def scan_pairs(text: str, lines: List[str], pairs: List[Tuple[str, str, str, str]], path: Path, root: Path, issues: List[Dict[str, Any]]) -> None:
    for create, release, confidence, category in pairs:
        if create not in text:
            continue
        if release in text:
            continue
        idx = text.find(create)
        lineno = line_of(text, idx)
        add_issue(
            issues,
            path,
            root,
            lineno,
            "resource-leak",
            confidence,
            f"found `{create}` without `{release}` in the same file",
            snippet_at(lines, lineno),
            confidence == "high",
        )


def scan_on_off(text: str, lines: List[str], path: Path, root: Path, issues: List[Dict[str, Any]]) -> None:
    on_re = re.compile(r"([A-Za-z_][\w\.]*)\s*\.on\s*\(\s*['\"]([^'\"]+)['\"]")
    for match in on_re.finditer(text):
        obj, event = match.group(1), match.group(2)
        if any(w in obj.lower() for w in ON_WHITELIST):
            continue
        off_pat = re.compile(
            rf"{re.escape(obj)}\s*\.off\s*\(\s*['\"]{re.escape(event)}['\"]"
        )
        if off_pat.search(text):
            continue
        lineno = line_of(text, match.start())
        add_issue(
            issues,
            path,
            root,
            lineno,
            "memory-leak",
            "high",
            f"`{obj}.on('{event}')` has no matching `.off('{event}')`",
            snippet_at(lines, lineno),
            True,
        )


def scan_settimeout(text: str, lines: List[str], path: Path, root: Path, issues: List[Dict[str, Any]]) -> None:
    if "setTimeout" not in text:
        return
    if "clearTimeout" in text:
        return
    if "aboutToDisappear" in text or "onPageHide" in text:
        idx = text.find("setTimeout")
        lineno = line_of(text, idx)
        add_issue(
            issues,
            path,
            root,
            lineno,
            "resource-leak",
            "medium",
            "setTimeout used in a component file without clearTimeout",
            snippet_at(lines, lineno),
            False,
        )


def scan_complexity(text: str, lines: List[str], path: Path, root: Path, issues: List[Dict[str, Any]]) -> None:
    loop_re = re.compile(r"\b(for\s*\(|forEach\s*\(|\.map\s*\()")
    loop_lines = [i + 1 for i, line in enumerate(lines) if loop_re.search(line)]
    # crude nested-loop: three loop keywords within 40 lines
    for i, start in enumerate(loop_lines):
        window = [n for n in loop_lines if start <= n <= start + 40]
        if len(window) >= 3:
            add_issue(
                issues,
                path,
                root,
                start,
                "complexity",
                "low",
                "possible nested loops (3+ loop constructs within 40 lines)",
                snippet_at(lines, start),
                False,
            )
            break

    build_re = re.compile(r"\bbuild\s*\(\s*\)\s*\{", re.M)
    for match in build_re.finditer(text):
        start = match.end()
        depth = 1
        i = start
        while i < len(text) and depth:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        body = text[start:i]
        body_start_line = line_of(text, start)
        if "JSON.parse" in body:
            lineno = body_start_line + body[: body.find("JSON.parse")].count("\n")
            add_issue(
                issues,
                path,
                root,
                lineno,
                "complexity",
                "medium",
                "JSON.parse inside build()",
                snippet_at(lines, lineno),
                False,
            )
        foreach_m = re.search(r"\bForEach\s*\(", body)
        if foreach_m and "LazyForEach" not in body and "Repeat" not in body:
            lineno = body_start_line + body[: foreach_m.start()].count("\n")
            add_issue(
                issues,
                path,
                root,
                lineno,
                "complexity",
                "medium",
                "ForEach in build() without LazyForEach/Repeat in the same function",
                snippet_at(lines, lineno),
                False,
            )


def scan_file(path: Path, root: Path, issues: List[Dict[str, Any]]) -> None:
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return
    is_c = path.suffix.lower() in C_EXTS
    text = strip_comments(raw, is_c)
    lines = text.splitlines()
    if path.suffix.lower() in C_EXTS:
        scan_pairs(text, lines, C_PAIRS, path, root, issues)
    if path.suffix.lower() in JS_EXTS:
        scan_pairs(text, lines, JS_PAIRS, path, root, issues)
        scan_on_off(text, lines, path, root, issues)
        scan_settimeout(text, lines, path, root, issues)
        scan_complexity(text, lines, path, root, issues)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        raise SystemExit(f"not a directory: {root}")

    issues: List[Dict[str, Any]] = []
    file_count = 0
    for path in iter_source_files(root):
        file_count += 1
        scan_file(path, root, issues)

    result = {
        "root": str(root),
        "fileCount": file_count,
        "issueCount": len(issues),
        "issues": issues,
    }
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload + "\n", encoding="utf-8")
        print(f"SCAN_OUT={out}")
    else:
        print(payload)
    print(f"ISSUE_COUNT={len(issues)}")
    print(f"FILE_COUNT={file_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
