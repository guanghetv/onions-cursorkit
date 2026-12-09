#!/usr/bin/env python3
"""local_git 单测：tempfile + 真实 git init。"""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from local_git import (
    _parse_ls_remote_tags,
    commit_all_if_dirty,
    diff_stat_since,
    git_status_porcelain,
    is_git_repo,
    list_tags,
    list_tags_including_remote,
)


def _git(cwd: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _init_repo(path: Path, *, default_branch: str = "main") -> None:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-b", default_branch)
    _git(path, "config", "user.name", "Test User")
    _git(path, "config", "user.email", "test@example.com")
    (path / "README.md").write_text("init\n", encoding="utf-8")
    _git(path, "add", "README.md")
    _git(path, "commit", "-m", "chore: init")


class TestLocalGit(unittest.TestCase):
    def test_is_git_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertFalse(is_git_repo(root))
            _init_repo(root)
            self.assertTrue(is_git_repo(root))

    def test_commit_all_if_dirty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            self.assertFalse(commit_all_if_dirty(root, "chore: noop"))
            self.assertEqual(git_status_porcelain(root), "")

            (root / "a.txt").write_text("hello\n", encoding="utf-8")
            self.assertTrue(bool(git_status_porcelain(root)))
            self.assertTrue(commit_all_if_dirty(root, "feat: add a"))
            self.assertEqual(git_status_porcelain(root), "")
            self.assertFalse(commit_all_if_dirty(root, "chore: again"))
            self.assertIn("feat: add a", _git(root, "log", "-1", "--pretty=%s"))

    def test_list_tags_and_diff_stat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            _git(root, "tag", "1.0.0")
            (root / "b.txt").write_text("line1\nline2\n", encoding="utf-8")
            _git(root, "add", "b.txt")
            _git(root, "commit", "-m", "feat: b")

            tags = list_tags(root)
            self.assertIn("1.0.0", tags)

            since_tag = diff_stat_since(root, "1.0.0")
            self.assertGreaterEqual(since_tag["files_changed"], 1)
            self.assertIn("b.txt", since_tag["paths"])
            self.assertGreater(since_tag["insertions"], 0)

            empty = diff_stat_since(root, None)
            self.assertGreaterEqual(empty["files_changed"], 1)
            self.assertTrue(any("README" in p or p == "README.md" for p in empty["paths"]))

            # 无 origin 时 list_tags_including_remote 回退本地
            self.assertEqual(list_tags_including_remote(root), tags)

    def test_parse_ls_remote_tags(self) -> None:
        output = (
            "abc\trefs/tags/7.114.0.1\n"
            "abc\trefs/tags/7.114.0.1^{}\n"
            "def\trefs/tags/7.114.0.3\n"
        )
        self.assertEqual(
            _parse_ls_remote_tags(output),
            ["7.114.0.1", "7.114.0.3"],
        )


if __name__ == "__main__":
    unittest.main()
