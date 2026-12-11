"""用灰条的实际输入和人为加入的错误，复核成稿计分边界。"""

import json
import unittest
from pathlib import Path

from 复算评分 import WEIGHTS, score, unique_keys


CASES = Path(__file__).resolve().parents[1] / "验证"


class ScoreTests(unittest.TestCase):
    def setUp(self):
        example = Path(__file__).with_name("评分样例.json")
        self.record = json.loads(example.read_text(encoding="utf-8"))
        self.issue = self.record["问题"][0]

    def test_actual_draft_and_reviewed_fix(self):
        material = (CASES / "题目/会话灰条.md").read_text(encoding="utf-8")
        before = (CASES / "出稿/试写一-灰条.md").read_text(encoding="utf-8")
        after = (CASES / "出稿/复测-灰条.md").read_text(encoding="utf-8")
        self.assertIn("时间只到分钟", material)
        self.assertNotIn("只显示到分钟", before)
        self.assertIn("当前灰条时间只显示到分钟", after)
        self.assertEqual(score(self.record)["百分数"], 92)
        self.issue["状态"] = "已改待复查"
        self.assertEqual(score(self.record)["百分数"], 92)
        self.issue["状态"] = "复查通过"
        result = score(self.record)
        self.assertEqual(result["百分数"], 100)
        self.assertEqual(result["结论"], ["当前范围已核"])

    def test_all_literal_strings_survive_a_wrong_scene_mapping(self):
        draft = (CASES / "出稿/复测-灰条.md").read_text(encoding="utf-8")
        strings = (CASES / "题目/灰条逐字项.txt").read_text(encoding="utf-8").splitlines()
        success, failure = strings[-2:]
        rows = draft.splitlines()
        wrong_rows = []
        for row in rows:
            if "| 会话转接成功 |" in row:
                row = row.replace(success, failure)
            elif "| 客服B未接受或拒绝转接" in row:
                row = row.replace(failure, success)
            wrong_rows.append(row)
        wrong_draft = "\n".join(wrong_rows)
        self.assertTrue(all(line in wrong_draft for line in strings))
        wrong_row = next(row for row in wrong_rows if "| 客服B未接受或拒绝转接" in row)
        right_row = next(row for row in rows if "| 客服B未接受或拒绝转接" in row)
        self.assertIn(success, wrong_row)
        self.assertNotIn(failure, wrong_row)
        self.assertIn(failure, right_row)
        self.assertNotIn(success, right_row)

    def test_wrong_receiver_blocks_even_with_eighty(self):
        self.issue.update({"等级": "P0", "维度": "规则可判定性", "状态": "已改待复查"})
        self.assertEqual(score(self.record)["百分数"], 80)
        self.assertIn("需修复关键问题", score(self.record)["结论"])
        self.issue["状态"] = "复查通过"
        self.assertEqual(score(self.record)["百分数"], 100)

    def test_independent_issues_stack_and_stop_at_dimension_floor(self):
        self.record["问题"] = [
            {"编号": str(index), "等级": level, "维度": "目标与用户场景", "状态": "待改"}
            for index, level in enumerate(["P1", "P1", "P2", "P2", "P2", "P2"])
        ]
        result = score(self.record)
        self.assertEqual(result["分项"]["目标与用户场景"], 0)
        self.assertEqual(result["已核得分"], 75)
        self.assertEqual(result["未关闭"], {"P0": 0, "P1": 2, "P2": 4})

    def test_local_range_removes_only_two_inapplicable_weights(self):
        self.issue["维度"] = "规则可判定性"
        skipped = ("目标与用户场景", "范围与边界完整性")
        for name in skipped:
            self.record["已核对"].pop(name)
        self.record["不适用"] = {name: "只核这处已定规则的写法" for name in skipped}
        result = score(self.record)
        self.assertEqual((result["已核得分"], result["已核权重"], result["百分数"]), (47, 55, 85.5))

    def test_unavailable_evidence_suspends_score_and_keeps_other_findings(self):
        self.record["已核对"].pop("规则可判定性")
        self.record["待核实"] = {"规则可判定性": "还缺完成权限的正式决定"}
        self.record["问题"].append({
            "编号": "Q02", "等级": "P0", "维度": "规则可判定性", "状态": "待改"
        })
        result = score(self.record)
        self.assertIsNone(result["百分数"])
        self.assertEqual((result["已核得分"], result["已核权重"]), (72, 80))
        self.assertIn("需修复关键问题", result["结论"])
        self.assertIn("待补证", result["结论"])

    def test_pending_pm_choice_does_not_change_arithmetic(self):
        self.issue["状态"] = "复查通过"
        decision = {"问题": "谁负责这次发布？", "影响本轮结论": True}
        self.record["待决定"] = [decision]
        result = score(self.record)
        self.assertEqual(result["百分数"], 100)
        self.assertEqual(result["结论"], ["待 PM 决定"])
        decision["影响本轮结论"] = False
        self.assertEqual(score(self.record)["结论"], ["当前范围已核"])

    def test_no_applicable_dimension_is_not_a_hundred(self):
        self.record.pop("已核对")
        self.record.pop("问题")
        self.record["不适用"] = {name: "本次没有候选稿" for name in WEIGHTS}
        self.assertIsNone(score(self.record)["百分数"])

    def test_pending_scope_decision_cannot_be_scored_as_verified(self):
        dimension = "范围与边界完整性"
        self.record["待决定"] = [{"问题": "第二个入口操作后是否计入原名单？",
                              "影响本轮结论": True, "待核维度": dimension}]
        with self.assertRaisesRegex(ValueError, "受待决定项影响"):
            score(self.record)
        self.record["已核对"].pop(dimension)
        self.record["待核实"] = {dimension: "缺两个入口的统计归属决定"}
        result = score(self.record)
        self.assertIsNone(result["百分数"])
        self.assertNotIn(dimension, result["分项"])

    def test_current_review_needs_the_effect_of_each_open_decision(self):
        item = {"问题": "由谁安排发布？", "影响本轮结论": True}
        self.record["待决定"] = [item]
        with self.assertRaisesRegex(ValueError, "需填写待核维度"):
            score(self.record, current=True)
        item["待核维度"] = "仅影响交付"
        self.assertIn("待 PM 决定", score(self.record, current=True)["结论"])

    def test_reject_duplicate_finding_or_scope(self):
        self.record["问题"].append(self.issue.copy())
        with self.assertRaisesRegex(ValueError, "编号"):
            score(self.record)
        self.record["问题"].pop()
        self.record["不适用"] = {"范围与边界完整性": "重复登记"}
        with self.assertRaisesRegex(ValueError, "重复标明"):
            score(self.record)

    def test_reject_missing_scope_and_findings_outside_scope(self):
        self.record["已核对"].pop("目标与用户场景")
        with self.assertRaisesRegex(ValueError, "缺少适用状态"):
            score(self.record)
        self.record["不适用"] = {"目标与用户场景": "本次仅核提示映射"}
        with self.assertRaisesRegex(ValueError, "不适用维度"):
            score(self.record)

    def test_reject_invalid_decision_flags_and_duplicate_json_keys(self):
        self.record["待决定"] = [{"问题": "由谁转交？", "影响本轮结论": "false"}]
        with self.assertRaisesRegex(ValueError, "true 或 false"):
            score(self.record)
        with self.assertRaisesRegex(ValueError, "字段重复"):
            json.loads('{"范围":"全文","范围":"局部"}', object_pairs_hook=unique_keys)


if __name__ == "__main__":
    unittest.main()
