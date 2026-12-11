"""Locate a few verifiable presentation issues in a local PRD. No semantic score."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

from comparison_tables import (add_table_argument, logical_rows, review_table_rows,
                               validate_table_arguments)
from rule_hierarchy import review_module_pairs, rule_content_issues

ITEM = re.compile(r"^\s*(?:[-*+] |\d+[.)] )\s*\*\*(.+?)\*\*(.*)$")
DETAIL_HEADER = ["模块名", "示例图", "需求说明"]


def detail_header_issue(values):
    labels = [s.strip().strip("*").strip() for s in values]
    has_image_column = any(re.fullmatch(r"示例图(?:[（(].+[）)])?", label) for label in labels)
    if "需求说明" in labels and ("模块名" in labels or has_image_column) and labels != DETAIL_HEADER:
        return "页面需求详情使用三列「模块名｜示例图｜需求说明」，一行一个小模块。"
    return None


def label_issue(label, following):
    following = following.lstrip()
    if not following or following.startswith("："):
        return None
    return f"检查行内标签「{label}」。作说明标签时，粗体后接全角冒号「：」。"


class MarkupChecks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.issues = []
        self.cell = ""
        self.header = []
        self.line = 0
        self.in_row = False
        self.in_th = False
        self.block = None
        self.tables = []
        self.modules = []

    def handle_table_start(self, tag, attrs):
        # Keep the list, its leading bold title, and boundaries around literal copy.
        if tag == "table" or (self.tables and tag in {"thead", "tbody", "tfoot", "tr", "td", "th",
                                                      "p", "ol", "ul", "li", "b", "strong", "span",
                                                      "blockquote", "pre", "code", "whiteboard"}):
            attributes = {k: v for k, v in attrs if k in {"id", "rowspan", "colspan"} and v is not None}
            node = ET.Element(tag, attributes, line=str(self.getpos()[0]))
            if self.tables:
                self.tables[-1].append(node)
            self.tables.append(node)
        elif self.tables and tag == "br":
            ET.SubElement(self.tables[-1], "br")

    def check_table_rules(self, table):
        rows = [row for child in table for row in
                ([child] if child.tag == "tr" else child.findall("tr"))]
        if not rows or ["".join(c.itertext()).strip() for c in rows[0]] != DETAIL_HEADER:
            return
        grid = logical_rows(table)
        next(grid)
        for raw, row in zip(rows[1:], grid):
            if len(row) == 3 and len(set(row)) == 3 and row[-1] in raw and row[-1].tag == "td":
                cell = row[-1]
                name = "".join(row[0].itertext()).strip()
                line = int(cell.get("line"))
                self.modules.append((name, cell, line))
                self.issues.extend((line, f"{name}　{problem}")
                                   for problem in rule_content_issues(cell))

    def handle_starttag(self, tag, attrs):
        self.handle_table_start(tag, attrs)
        if tag == "tr":
            self.header, self.line, self.in_row = [], self.getpos()[0], True
        elif tag == "th":
            self.cell, self.in_th = "", True
        if tag in ("li", "p"):
            self.block = {"line": self.getpos()[0], "first": True, "tag": "", "label": "", "pending": False}
        elif self.block and self.block["first"]:
            self.block["first"] = False
            if tag in ("strong", "b"):
                self.block["tag"] = tag
        elif self.block and self.block["pending"] and tag in ("ul", "ol", "table", "br"):
            self.block = None

    def handle_data(self, value):
        if self.tables:
            parent = self.tables[-1]
            if len(parent):
                parent[-1].tail = (parent[-1].tail or "") + value
            else:
                parent.text = (parent.text or "") + value
        if self.in_th:
            self.cell += value
        if not self.block or not value.strip():
            return
        if self.block["tag"]:
            self.block["label"] += value
        elif self.block["pending"]:
            issue = label_issue(self.block["label"].strip(), value)
            if issue:
                self.issues.append((self.block["line"], issue))
            self.block = None
        else:
            self.block["first"] = False

    def handle_endtag(self, tag):
        if self.tables and self.tables[-1].tag == tag:
            node = self.tables.pop()
            if tag == "table" and not self.tables:
                self.check_table_rules(node)
        if tag == "th" and self.in_th:
            self.header.append(self.cell.strip())
            self.in_th = False
        if tag == "tr" and self.in_row:
            issue = detail_header_issue(self.header)
            if issue:
                self.issues.append((self.line, issue))
            self.in_row = False
        if self.block:
            if tag == self.block["tag"]:
                self.block["tag"], self.block["pending"] = "", True
            elif tag in ("li", "p"):
                self.block = None


def findings(content, *, final=False, rule_pairs=(), table_rows=(), notes=None):
    masked = []
    issues = []
    fence = None
    module_table = False
    modules = []
    for number, line in enumerate(content.splitlines(), start=1):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            module_table = False
            marker = stripped[:3]
            if fence is None:
                fence = marker
            elif marker == fence:
                fence = None
            masked.append("")
            continue
        if fence:
            masked.append("")
            continue
        masked.append(line)
        item = ITEM.match(line)
        if item:
            issue = label_issue(item[1], item[2])
            if issue:
                issues.append((number, issue))
        if stripped.startswith("|"):
            cells = re.split(r"(?<!\\)\|", stripped.strip().strip("|"))
            labels = [c.strip().strip("*").strip() for c in cells]
            issue = detail_header_issue(cells)
            if issue:
                issues.append((number, issue))
            if labels == DETAIL_HEADER:
                module_table = True
            elif module_table and len(cells) == 3 and not re.fullmatch(r"[:\-\s]+", cells[2]):
                # Markdown tables can contain HTML lists or quoted UI text inside a cell.
                inline = MarkupChecks()
                inline.feed("<table><tr>" + "".join(f"<th>{v}</th>" for v in DETAIL_HEADER) +
                            "</tr><tr>" + "".join(f"<td>{v}</td>" for v in cells) + "</tr></table>")
                inline.close()
                issues.extend((number, issue) for _, issue in inline.issues)
                modules.extend((name, cell, number) for name, cell, _ in inline.modules)
        else:
            module_table = False
        for fragment in re.split(r"</(?:li|p|td)>|[。！？]", line):
            if fragment.count("；") >= 2:
                issues.append((number, "一处有连续的分号，检查各条件能否归到自己的层级或小表。"))
                break
    parser = MarkupChecks()
    parser.feed("\n".join(masked))
    parser.close()
    modules.extend(parser.modules)
    if final or rule_pairs:
        issues.extend((line or 1, problem) for line, problem in
                      review_module_pairs(modules, rule_pairs, all_modules=final))
    issues.extend((line or 1, problem) for line, problem in review_table_rows(modules, table_rows, notes=notes))
    return sorted(set(issues + parser.issues))


def main():
    parser = argparse.ArgumentParser(description="检查说明格的业务分项、示例位置、三列表头和标点")
    parser.add_argument("draft", type=Path)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--final", dest="final", action="store_true", help="逐行核明示例子的直属规则（默认）")
    scope.add_argument("--draft", dest="final", action="store_false", help="试写片段时，只核格式、明显堆叠和已指定的归属")
    parser.set_defaults(final=True)
    parser.add_argument("--rule-pair", nargs=3, action="append", default=[], metavar=("模块", "父项", "子项"),
                        help="各用能定位的原词，可重复。重名行可用 #说明格行号。")
    add_table_argument(parser)
    args = parser.parse_args()
    validate_table_arguments(parser, args.table_row)
    if any(not term.strip() for pair in args.rule_pair for term in pair):
        parser.error("--rule-pair 的模块、父项和子项都要填写。")
    try:
        notes = []
        issues = findings(args.draft.read_text(encoding="utf-8"), final=args.final,
                          rule_pairs=args.rule_pair, table_rows=args.table_row, notes=notes)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    for line, note in notes:
        print(f"选表复核　{args.draft}:{line} {note}")
    if issues:
        for line, note in issues:
            print(f"{args.draft}:{line} {note}")
        return 1
    scope_label = "说明格逐行检查" if args.final else "片段初查"
    table_count = len({tuple(row[:2]) for row in args.table_row})
    print(f"{scope_label}完成。对照了 {len(args.rule_pair)} 组指定的父子关系、{table_count} 张业务对照表。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
