"""Check scene hierarchy, field mappings and merged row groups in Feishu DocxXML."""
import argparse
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "prd-write" / "scripts"))
from comparison_tables import block_text, board_table_rows, logical_rows, row_values, rows, tidy
from rule_hierarchy import rule_content_issues, rule_pair_issues


def read_document(path):
    content = path.read_text(encoding="utf-8-sig")
    document = {}
    if path.suffix.lower() == ".json":
        try:
            document = json.loads(content)["data"]["document"]
            content = document["content"]
        except (KeyError, TypeError) as error:
            raise ValueError("需要包含 data.document.content 的飞书回读 JSON。") from error
    elif path.suffix.lower() != ".xml":
        raise ValueError("输入应为飞书 XML 或包含该 XML 的回读 JSON。")
    if not isinstance(content, str) or not content.lstrip().startswith("<"):
        raise ValueError("需要含文档块的 XML，请用 xml 格式回读对应模块。")
    fragment = re.sub(r"^<\?xml\s+[^?]*\?>", "", content.lstrip())
    return ET.fromstring(f"<document>{fragment}</document>"), document


def read_snapshot(path):
    root, document = read_document(path)
    return root, document.get("revision_id")


def section_contains(root, title, text):
    """Match body text under a document heading, up to the next peer heading."""
    while len(root) == 1 and root[0].tag in {"doc", "document", "body"}:
        root = root[0]
    level = None
    for block in root:
        if re.fullmatch(r"h[1-9]", block.tag):
            depth = int(block.tag[1])
            if tidy("".join(block.itertext())) == title:
                level = depth
            elif level is not None and depth <= level:
                level = None
        elif level is not None and text in tidy("".join(block.itertext())):
            return True
    return False


def has_merged_group(grid, label):
    first_cells = [row[0] for row in grid if row and tidy(block_text(row[0])) == label]
    return len(first_cells) > 1 and len(set(first_cells)) == 1


def image_matches(cell, value=None):
    for image in cell.iter("img"):
        if not image.get("src", "").strip():
            continue
        if value is None or value in [tidy(image.get(key, "")) for key in ("id", "name", "caption")]:
            return True
    return False


def find_scene(root, name, title_id, require_three, image_labels, include_title=False):
    matches = []
    for table in root.iter("table"):
        table_rows = iter(rows(table))
        header = next(table_rows, None)
        if header is None:
            continue
        values = row_values(header)
        three = values == ["模块名", "示例图", "需求说明"]
        legacy = len(values) == 2 and values[1] == "需求说明" and re.fullmatch(r"示例图(?:[（(].+[）)])?", values[0])
        if not three and (require_three or not legacy):
            continue
        grid = logical_rows(table)
        next(grid)
        for row, cells in zip(table_rows, grid):
            if len(cells) != len(values) or cells[-1] not in row or cells[-1].tag != "td":
                continue
            description = cells[-1]
            if three:
                label = tidy(block_text(cells[0]))
                anchors = [n.get("id") for c in (description, cells[0]) for n in c.iter() if n.get("id")]
            else:
                if not len(description) or description[0].tag not in ("p", "b", "strong"):
                    continue
                label = tidy(block_text(description[0]))
                anchors = [description[0].get("id")]
            if label == name and (title_id is None or title_id in anchors):
                matches.append((next(iter(anchors), None), cells[0], cells[-2], description))
    if not matches:
        raise ValueError(f"未找到「{name}」。请核对详情表列序、模块名、块 ID 和回读范围。")
    if len(matches) > 1 and image_labels:
        filtered = [m for m in matches if all(image_matches(m[2], value) for value in image_labels)]
        if len(filtered) == 1:
            matches = filtered
    if len(matches) > 1:
        ids = "、".join(m[0] or "无 ID" for m in matches)
        raise ValueError(f"「{name}」有多行。请用本行独有的 --image 或 --title-id 定位（{ids}）。")
    return matches[0][1:] if include_title else matches[0][2:]


def content_signature(node):
    """Retain text, native formatting, media and block IDs, ignoring XML indentation."""
    def words(value):
        if not value or ("\n" in value and not value.strip()):
            return ""
        return value

    children = tuple((content_signature(child), words(child.tail)) for child in node)
    return node.tag, sorted(node.attrib.items()), words(node.text), children


def ordinal_labels(index):
    alphabetic = ""
    value = index
    while value:
        value, digit = divmod(value - 1, 26)
        alphabetic = chr(ord("a") + digit) + alphabetic
    roman = ""
    value = index
    for unit, letters in ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"),
                          (100, "c"), (90, "xc"), (50, "l"), (40, "xl"),
                          (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        count, value = divmod(value, unit)
        roman += letters * count
    return (str(index) + ".", alphabetic + ".", roman + ".")


# A decimal in product copy such as “1.5 分” is not a hand-typed bullet.
TYPED_MARKER = re.compile(r"^\s*(?:[0-9]+|[a-z]|[ivxlcdm]+)[.)、](?:\s+|(?=[\u3400-\u9fff]))")


def ordered_rule_issues(cell):
    """Check rule lists in one description, leaving quoted UI copy and state matrices intact."""
    issues = []

    def check_group(group, depth):
        if group.tag == "ul":
            issues.append(f"第 {depth} 层使用无序项目符号，应为原生有序列表。")
        else:
            if group.get("start", "1") != "1":
                issues.append(f"第 {depth} 层没有从首项开始编号。")
            if depth <= 3:
                default_type = ("1", "a", "i")[depth - 1]
                if group.get("type", default_type) != default_type:
                    issues.append(f"第 {depth} 层的编号样式错误。")
        if not len(group):
            issues.append(f"第 {depth} 层列表为空。")
        for index, item in enumerate(group, 1):
            if item.tag != "li":
                issues.append(f"第 {depth} 层列表中有 {item.tag}，子列表须放在对应的 li 内。")
                continue
            if group.tag == "ol":
                labels = ordinal_labels(index)
                expected = labels[depth - 1:depth] if depth <= 3 else labels
                marker = item.get("seq-marker")
                if marker is not None and marker.strip() not in expected:
                    choices = " 或 ".join(expected)
                    issues.append(f"第 {depth} 层第 {index} 项的标识「{marker.strip()}」与顺序不符，预期 {choices}。")
                if item.get("seq", "auto") not in ("auto", str(index)) or item.get("value", str(index)) != str(index):
                    issues.append(f"第 {depth} 层第 {index} 项被设为其他序号。")
            check_container(item, depth + 1)

    def check_container(parent, depth):
        paragraphs = 0
        previous_list = False
        own_words = parent.text or ""
        for node in parent:
            if node.tag == "p":
                words = tidy(block_text(node))
                if not words:
                    continue
                paragraphs += 1
                if paragraphs == 2:
                    issues.append("有连续的同级段落。并列规则请用原生编号，条件下的结果放进其子项。")
                if TYPED_MARKER.match(words):
                    issues.append(f"「{words[:28]}」使用了手打序号。")
            else:
                paragraphs = 0

            if node.tag in ("ol", "ul"):
                if previous_list:
                    issues.append(f"第 {depth} 层相邻列表被拆开，须核对是否意外重新编号。")
                check_group(node, depth)
            elif node.tag == "li":
                issues.append("列表项缺少所属的原生列表。")
            elif node.tag in ("b", "strong", "span", "em", "a"):
                own_words += "".join(node.itertext())
            own_words += node.tail or ""
            previous_list = node.tag in ("ol", "ul")
        if TYPED_MARKER.match(tidy(own_words)):
            issues.append(f"「{tidy(own_words)[:28]}」使用了手打序号。")

    check_container(cell, 1)
    return list(dict.fromkeys(issues))


def item_paths(container, prefix=(), *, exact_result=False):
    for group in container:
        if group.tag not in ("ul", "ol"):
            continue
        for item in group.findall("li"):
            own_text = tidy(block_text(item))
            labels = {own_text}
            first = item
            while first.tag in ("li", "p", "span") and not (first.text or "").strip() and len(first):
                first = first[0]
            if first.tag in ("b", "strong"):
                labels.add(tidy(block_text(first)))
            if "：" in own_text:
                labels.add(own_text.partition("：")[0].strip())
            path = prefix + (labels,)
            # Parents may be identified by label. A delivery check needs the actual outcome.
            yield item, (prefix + ({own_text},) if exact_result else path)
            yield from item_paths(item, path, exact_result=exact_result)


def list_paths(container, prefix=(), *, exact_result=False):
    for _, path in item_paths(container, prefix, exact_result=exact_result):
        yield path


def standalone_statements(cell):
    """Return independent top-level statements, never text borrowed from child rules."""
    if not any(child.tag in ("p", "ul", "ol", "table", "whiteboard") for child in cell):
        yield tidy(block_text(cell))
    for block in cell:
        if block.tag == "p":
            yield tidy(block_text(block))
        elif block.tag in ("ul", "ol"):
            for item in block.findall("li"):
                if not any(child.tag in ("ul", "ol", "table", "whiteboard") for child in item):
                    yield tidy(block_text(item))


def main():
    parser = argparse.ArgumentParser(description="核对飞书的场景层级、表格字段和纵向分组")
    parser.add_argument("snapshot", type=Path, help="DocxXML 文件或 +fetch 返回的 JSON")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--verify-module", help="在三列详情的指定模块验收本次规则，需给出规则预期")
    target.add_argument("--module", help="三列详情表第一列中的小模块名")
    target.add_argument("--scene", help="小模块名，也可回读旧两列稿右格开头的场景名")
    target.add_argument("--table-id", help="按回读中的块 ID 核对指定表格")
    parser.add_argument("--title-id", help="同名行的模块名或说明段落块 ID")
    parser.add_argument("--image", action="append", default=[], help="本行示例图的图注、文件名或图片块 ID")
    parser.add_argument("--unchanged-from", type=Path, metavar="PM手改回读.json",
                        help="指定 --module 时，逐格比较同一主稿的示例行、图片、原生样式和块 ID")
    parser.add_argument("--ordered", action="store_true", help="按本期默认有序样式核本模块说明格；单句和矩阵可直接使用")
    parser.add_argument("--path", action="append", nargs="+", default=[], metavar="列表项",
                        help="从格内顶层逐级填到目标项。可重复指定相邻分支")
    parser.add_argument("--statement", action="append", default=[], metavar="原句",
                        help="核对说明格中独立成段或同级列出的完整规则")
    parser.add_argument("--row", action="append", nargs="+", default=[], metavar="单元格",
                        help="按表头顺序填写整行。合并组名在该组每一行均可使用")
    parser.add_argument("--row-group", action="append", default=[], metavar="组名",
                        help="核对首列同名的多行是否共用一个原生合并格")
    parser.add_argument("--board", action="store_true", help="定位本格画板，图面内容另行核对")
    parser.add_argument("--board-table", nargs=2, metavar=("直属父项或点号", "节点回读目录"),
                        help="核直属父项下的画板原生表，全格单表用点号。目录存实际 token 命名的 raw JSON，用 --row 核表头和全部数据。")
    parser.add_argument("--section-text", action="append", nargs=2, default=[],
                        metavar=("章节标题", "正文片段"), help="在全文回读中核对指定章节及其正文，可重复指定")
    args = parser.parse_args()
    if args.board_table and (not args.verify_module or len(args.row) < 2 or args.row_group):
        parser.error("--board-table 需配合 --verify-module，并用 --row 提供表头和各数据行。")
    if args.unchanged_from and not args.module:
        parser.error("--unchanged-from 需用 --module 指定原样保留的示例行。")
    if any(value is not None and not tidy(value) for value in (args.verify_module, args.module, args.scene, args.table_id)):
        parser.error("请填写要核对的模块名、场景名或表格块 ID。")
    if any(not tidy(value) for pair in args.section_text for value in pair):
        parser.error("--section-text 需要章节标题和非空正文片段。")
    if any(len(row) < 2 for row in args.row):
        parser.error("--row 至少要指定两列。")
    if args.table_id and (args.path or args.statement or args.board or args.title_id or args.image or args.ordered):
        parser.error("--path、--statement、--board、--image、--ordered 和 --title-id 需按模块或场景定位。")
    if any(not tidy(value) for value in args.statement):
        parser.error("--statement 需要一条完整的独立规则。")
    if args.verify_module:
        if not (args.path or args.row or args.statement):
            parser.error("验收模块需要 --path 父项 结果原句、--row 状态及各列，或 --statement 独立原句。")
        if any(len(path) < 2 or not all(tidy(term) for term in path) for path in args.path):
            parser.error("验收父子关系时，--path 至少包含父项和完整结果。")
    try:
        root, document = read_document(args.snapshot)
        revision = document.get("revision_id")
        preserved = []
        if args.table_id is None:
            name = tidy(args.verify_module or args.module or args.scene or "")
            title, image_cell, cell = find_scene(root, name, args.title_id, args.scene is None, args.image, include_title=True)
            if args.unchanged_from:
                old_root, old_doc = read_document(args.unchanged_from)
                if old_doc.get("document_id") and document.get("document_id") != old_doc["document_id"]:
                    raise ValueError("参照行与本次回读应来自同一份主稿。")
                old_row = find_scene(old_root, name, args.title_id, True, args.image, include_title=True)
                for label, old, actual in zip(("模块名", "示例图", "需求说明"), old_row, (title, image_cell, cell)):
                    preserved.append((content_signature(old) == content_signature(actual), f"原样保留　{label}格"))
            tables = cell.iter("table")
            selected = f"场景「{name}」"
        else:
            cell = next((t for t in root.iter("table") if t.get("id") == args.table_id), None)
            if cell is None:
                raise ValueError(f"未找到表格 {args.table_id}，请核对块 ID 和回读范围。")
            tables = (cell,)
            selected = f"表格 {args.table_id}"
        grids = []
        board_rows = None
        if args.board_table:
            board_rows = board_table_rows(cell, *args.board_table)
        elif args.row or args.row_group:
            for table in tables:
                grids.append([r for r in logical_rows(table) if any(c.tag == "td" for c in r)])
    except (OSError, ValueError, ET.ParseError) as error:
        parser.exit(2, f"{error}\n")
    location = f"飞书修订 {revision}" if revision is not None else args.snapshot.name
    print(f"{location}　{selected}")
    paths = list(item_paths(cell, exact_result=bool(args.verify_module))) if args.path else []
    checks = []
    checked_items = set()
    for expected in args.path:
        matches = [item for item, path in paths if len(path) == len(expected)
                   and all(tidy(term) in labels for term, labels in zip(expected, path))]
        label = " → ".join(expected)
        if args.verify_module and len(matches) > 1:
            checks.append((False, f"{label}（同一路径匹配多处）"))
        else:
            checks.append((bool(matches), label))
        if len(matches) == 1 and len(expected) > 1:
            checked_items.add(matches[0])
    checks.extend(preserved)
    if args.statement:
        statements = set(standalone_statements(cell))
        for expected in args.statement:
            checks.append((tidy(expected) in statements, "独立规则　" + expected))
    if args.row:
        actual_rows = board_rows if board_rows is not None else [
            [tidy(block_text(c)) for c in row] for grid in grids for row in grid]
        for expected in args.row:
            checks.append(([tidy(term) for term in expected] in actual_rows, "同行　" + "｜".join(expected)))
        if board_rows is not None:
            checks.append((board_rows == [[tidy(v) for v in row] for row in args.row],
                           "画板表头、全部行与列的顺序"))
    for label in args.row_group:
        checks.append((any(has_merged_group(grid, tidy(label)) for grid in grids), "首列纵向合并　" + label))
    if args.board:
        checks.append((cell.find(".//whiteboard") is not None, "同格画板（图面内容须打开核对）"))
    for label in args.image:
        checks.append((image_matches(image_cell, label), "同行示例图　" + label))
    for title, text in args.section_text:
        checks.append((section_contains(root, tidy(title), tidy(text)), f"章节「{title}」　{text}"))
    for found, description in checks:
        print(("找到　" if found else "未找到　") + description)
    style_errors = ordered_rule_issues(cell) if args.ordered else []
    if args.ordered:
        for problem in style_errors:
            print("编号需处理　" + problem)
        if not style_errors:
            print("说明格编号样式通过（单句或矩阵可独立呈现）。")
    if args.module and not (args.ordered or args.unchanged_from or any(len(path) > 1 for path in args.path) or args.row or args.statement or args.row_group):
        print("本次定位了模块。核验格内业务规则请使用 --verify-module 并提供相应预期。")
    if args.path and any(not found for found, _ in checks[:len(args.path)]):
        depth = max((len(path) for _, path in paths), default=0)
        print(f"此格的原生列表最深 {depth} 层。请核对父项、结果原文和实际层级。")
    content_errors = []
    if args.verify_module:
        content_errors.extend(rule_content_issues(cell))
        content_errors.extend(rule_pair_issues(cell, covered=checked_items))
    for problem in content_errors:
        print("说明层级需处理　" + problem)
    return int(bool(style_errors or content_errors) or any(not found for found, _ in checks))


if __name__ == "__main__":
    sys.exit(main())
