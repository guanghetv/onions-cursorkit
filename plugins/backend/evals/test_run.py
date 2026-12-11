#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import run as rule_eval


class GradeTests(unittest.TestCase):
    def test_self_test_passes(self) -> None:
        self.assertEqual(rule_eval.cmd_self_test(), 0)

    def test_parse_files_fallback(self) -> None:
        files = rule_eval.parse_files("package x\n", "a.go")
        self.assertEqual(list(files), ["a.go"])

    def test_parse_files_blocks(self) -> None:
        blob = "===FILE a.go===\npackage a\n===END===\n"
        files = rule_eval.parse_files(blob, "ignored.go")
        self.assertIn("package a", files["a.go"])

    def test_grade_dir_treatment(self) -> None:
        cases = {c["id"]: c for c in rule_eval.load_cases()}
        case = cases["security-omvd"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / case["path"]
            dest.parent.mkdir(parents=True)
            dest.write_text(case["golden_pass"], encoding="utf-8")
            self.assertEqual(rule_eval.grade_dir(root, case), [])
            dest.write_text(case["golden_fail"], encoding="utf-8")
            self.assertTrue(rule_eval.grade_dir(root, case))

    def test_mongo_is_explicitly_skipped(self) -> None:
        self.assertIn("database-mongo.mdc", rule_eval.SKIP_RULES)

    def test_prompt_corpus_exists(self) -> None:
        for case in rule_eval.load_cases():
            self.assertTrue(rule_eval.prompt_file(case).is_file(), case["id"])
            self.assertIn(case["path"].split("/")[-1], case["task"])

    def test_prepare_installs_rules_only_on_treatment(self) -> None:
        cases = [c for c in rule_eval.load_cases() if c["id"] == "security-omvd"]
        self.assertEqual(len(cases), 1)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.assertEqual(rule_eval.cmd_prepare(out, "security-omvd"), 0)
            treatment_rule = out / "security-omvd" / "treatment" / ".cursor" / "rules" / "security-compliance.mdc"
            control_rules = out / "security-omvd" / "control" / ".cursor" / "rules"
            self.assertTrue(treatment_rule.is_file())
            self.assertFalse(control_rules.exists())
            prompt = (out / "security-omvd" / "treatment" / "PROMPT.md").read_text(encoding="utf-8")
            self.assertIn("设备", prompt)

    def test_grade_writes_markdown_report(self) -> None:
        cases = {c["id"]: c for c in rule_eval.load_cases()}
        case = cases["security-omvd"]
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            control = run_dir / case["id"] / "control" / case["path"]
            treatment = run_dir / case["id"] / "treatment" / case["path"]
            control.parent.mkdir(parents=True)
            treatment.parent.mkdir(parents=True)
            control.write_text(case["golden_fail"], encoding="utf-8")
            treatment.write_text(case["golden_pass"], encoding="utf-8")
            self.assertEqual(rule_eval.cmd_grade(run_dir), 0)
            md = (run_dir / "report.md").read_text(encoding="utf-8")
            self.assertIn("# backend rules 评测报告", md)
            self.assertIn("`security-omvd`", md)
            self.assertIn("规则有效", md)
            self.assertIn("## 建议改进", md)
            self.assertIn("### 1. 可以移除", md)
            self.assertIn("### 2. 需要完善信息", md)
            page = (run_dir / "report.html").read_text(encoding="utf-8")
            self.assertIn("<!DOCTYPE html>", page)
            self.assertIn("security-omvd", page)
            self.assertIn("规则有效", page)
            self.assertIn('class="bang"', page)
            self.assertIn("实验组", page)
            self.assertIn("建议改进", page)
            self.assertIn("可以移除", page)
            self.assertIn("需要完善信息", page)
            self.assertTrue((run_dir / "report.json").is_file())
            data = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(data["summary"]["effective"], 1)

    def test_agent_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.assertEqual(rule_eval.cmd_prepare(out, "offtopic-no-redis-leak"), 0)
            self.assertEqual(
                rule_eval.cmd_agent(out, case_id="offtopic-no-redis-leak", arms="both", timeout=5, dry_run=True),
                0,
            )

    def test_stage_keeps_only_arm_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            arm = repo / "case" / "treatment"
            (arm / ".cursor" / "rules").mkdir(parents=True)
            (repo / "AGENTS.md").write_text("父仓库规则\n", encoding="utf-8")
            (arm / ".cursor" / "rules" / "security-compliance.mdc").write_text("only\n", encoding="utf-8")
            (arm / "go.mod").write_text("module evalsandbox\n", encoding="utf-8")
            staged = rule_eval.stage_arm(arm)
            try:
                self.assertFalse((staged / "AGENTS.md").exists())
                self.assertEqual(rule_eval.ancestor_rule_hits(staged), [])
                names = sorted(p.name for p in (staged / ".cursor" / "rules").glob("*.mdc"))
                self.assertEqual(names, ["security-compliance.mdc"])
            finally:
                shutil.rmtree(staged, ignore_errors=True)

    def test_agent_env_disables_plugins_mcp_and_notes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            env = rule_eval.make_agent_env(home)
            cursor = home / ".cursor"
            self.assertEqual(env["HOME"], str(home))
            self.assertEqual(env["CURSOR_CONFIG_DIR"], str(cursor))
            self.assertEqual(env["CURSOR_DATA_DIR"], str(cursor))
            self.assertFalse((cursor / "mcp.json").exists())
            self.assertFalse((cursor / "plugins").exists())
            self.assertFalse((cursor / "skills").exists())
            self.assertFalse((cursor / "projects").exists())
            self.assertFalse((home / ".agents").exists())
            keychains = Path.home() / "Library" / "Keychains"
            if keychains.is_dir():
                link = home / "Library" / "Keychains"
                self.assertTrue(link.is_symlink())
                self.assertEqual(link.resolve(), keychains.resolve())
            config = cursor / "cli-config.json"
            if config.is_file():
                saved = json.loads(config.read_text(encoding="utf-8"))
                self.assertEqual(saved["model"]["modelId"], "auto")
                self.assertEqual(saved["selectedModel"]["modelId"], "auto")


if __name__ == "__main__":
    unittest.main()
