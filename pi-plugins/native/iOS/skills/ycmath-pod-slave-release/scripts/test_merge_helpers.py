#!/usr/bin/env python3
"""merge 辅助解析单测：parse_existing_mr_iid（409 已有 MR）。"""

from __future__ import annotations

import unittest

from merge import parse_existing_mr_iid


class TestParseExistingMrIid(unittest.TestCase):
    def test_parse_from_string_with_bang(self):
        msg = (
            "Another open merge request already exists for this source branch: !11"
        )
        self.assertEqual(parse_existing_mr_iid(msg), 11)

    def test_parse_from_list(self):
        msg = [
            "Another open merge request already exists for this source branch: !42"
        ]
        self.assertEqual(parse_existing_mr_iid(msg), 42)

    def test_parse_last_bang_when_multiple(self):
        msg = "see !3 then !99"
        self.assertEqual(parse_existing_mr_iid(msg), 99)

    def test_returns_none_when_no_iid(self):
        self.assertIsNone(parse_existing_mr_iid("conflict without iid"))
        self.assertIsNone(parse_existing_mr_iid([]))
        self.assertIsNone(parse_existing_mr_iid(""))


if __name__ == "__main__":
    unittest.main()
