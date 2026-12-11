"""Match source-specified comparisons to their own table in a PRD module."""
from collections import Counter
import json
from pathlib import Path
import re

from rule_hierarchy import index_modules, leading_title, own_text, rule_items


FIELD_LABEL = re.compile(r"(?:^|[，,；;。])\s*([^，,；;。:：\s]{1,12})[：:]")
DISPLAY_ACTION = re.compile(r"(?:显示|展示|标为)\s*[「“][^」”]+[」”][，,。]\s*(?:可|允许|主按钮|按钮)")
# Ignore Chinese line wrapping, but preserve an intentional space in a label or code.
CJK = r"\u3400-\u9fff\u3000-\u303f\uff01-\uff60"
CJK_WRAP = re.compile(rf"(?<=[{CJK}])[^\S\r\n]*[\r\n]\s*(?=[{CJK}])")


def block_text(node, *, line_break=" "):
    # A list item's own words exclude its children. Their text must not supply its label.
    pieces = [node.text or ""]
    for child in node:
        if child.tag == "br":
            pieces.append(line_break)
        elif child.tag == "p":
            pieces.extend((line_break, block_text(child, line_break=line_break), line_break))
        elif child.tag not in ("ul", "ol", "table", "whiteboard"):
            pieces.append(block_text(child, line_break=line_break))
        pieces.append(child.tail or "")
    return "".join(pieces)


def tidy(value):
    return " ".join(value.split())


def comparison_value(value):
    return tidy(CJK_WRAP.sub("", value))


def rows(table):
    for child in table:
        if child.tag == "tr":
            yield child
        elif child.tag in ("thead", "tbody", "tfoot"):
            yield from child.findall("tr")


def row_values(row):
    return [tidy(block_text(cell)) for cell in row if cell.tag in ("td", "th")]


def logical_rows(table):
    # Feishu omits covered cells. Keep the original element at each covered position
    # so a repeated label can be distinguished from one vertically merged cell.
    source_rows = list(rows(table))
    grid = [{} for _ in source_rows]
    for index, row in enumerate(source_rows):
        column = 0
        for cell in row:
            if cell.tag not in ("td", "th"):
                continue
            while column in grid[index]:
                column += 1
            height = int(cell.get("rowspan", 1))
            width = int(cell.get("colspan", 1))
            if min(height, width) < 1 or index + height > len(source_rows):
                raise ValueError("表格的合并范围超出行界或跨度无效。")
            for covered in grid[index:index + height]:
                for position in range(column, column + width):
                    if position in covered:
                        raise ValueError("表格的合并范围重叠。")
                    covered[position] = cell
            column += width
    for covered in grid:
        if len(covered) != max(covered, default=-1) + 1:
            raise ValueError("表格合并后有缺列，无法核对字段和值。")
        yield [covered[column] for column in range(len(covered))]


def table_owner(cell, heading):
    """A whole-cell comparison needs no invented title; a branch may sit at any depth."""
    if heading == ".":
        return cell
    owners = [item for _, item in rule_items(cell)
              if heading in (leading_title(item), tidy(own_text(item))) or
              (heading.startswith("#") and item.get("id") == heading[1:])]
    if len(owners) != 1:
        raise ValueError(f"「{heading}」匹配到 {len(owners)} 个父项，请指定唯一业务标题或父项原文。")
    return owners[0]


def comparison_notes(modules, checked_owners):
    """Distinguish unverified content and possible lookups from confirmed source mismatches."""
    for name, cell, line in modules:
        for parent in (cell, *(item for _, item in rule_items(cell))):
            topic = leading_title(parent) if parent is not cell else ""
            location = f"{name}／{topic}" if topic else name
            if parent not in checked_owners:
                if parent.find("table") is not None:
                    yield line, f"{location}　已定位格内表，本次只核到结构。状态对照表需按本期材料核表头和各行。"
                elif parent.find("whiteboard") is not None:
                    yield line, f"{location}　已定位画板，本次只核到位置。若承载状态对照，需核原生表的各行。"
            for group in parent:
                if group.tag not in {"ol", "ul"}:
                    continue
                shapes = Counter()
                for item in group.findall("li"):
                    if any(child.tag in {"ol", "ul", "table", "whiteboard"} for child in item):
                        continue
                    words = own_text(item).strip()
                    labels = tuple(FIELD_LABEL.findall(words))
                    if len(labels) >= 2:
                        shapes[labels] += 1
                    elif DISPLAY_ACTION.search(words):
                        shapes[("显示", "可用操作")] += 1
                for labels, count in shapes.items():
                    if count < 2:
                        continue
                    yield line, f"{location}　多项重复交代「{'、'.join(labels)}」。若读者需要按情形查结果，请按本期材料就地制表、逐行核对。"


def board_table_rows(cell, heading, directory, *, normalize=tidy):
    return read_board_table(table_owner(cell, heading), heading, directory, normalize=normalize)


def read_board_table(owner, heading, directory, *, normalize):
    boards = owner.findall("whiteboard")
    if len(boards) != 1:
        raise ValueError(f"「{heading}」下需有一张直属可编辑画板，实际 {len(boards)} 张。")
    token = boards[0].get("token", "")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", token):
        raise ValueError(f"「{heading}」的画板缺少可核对的 token。")
    path = Path(directory) / f"{token}.json"
    if not path.is_file():
        raise ValueError(f"缺少画板 {token} 的节点回读，请导出至 {path}。")
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    try:
        tables = [node["table"] for node in raw["nodes"] if node.get("type") == "table"]
        if len(tables) != 1:
            raise ValueError(f"「{heading}」的画板需能定位一张原生表格，实际 {len(tables)} 张。")
        table = tables[0]
        height, width = table["meta"]["row_num"], table["meta"]["col_num"]
        values = {}
        for entry in table["cells"]:
            position = entry["row_index"], entry["col_index"]
            if position in values:
                raise ValueError("画板表格回读中有重复的行列坐标。")
            values[position] = normalize(entry["text"]["text"])
        if height < 1 or width < 1 or len(values) != height * width:
            raise ValueError("画板单元格与行列数不符，请用实际行列完整的对照表回读。")
        return [[values[row, col] for col in range(1, width + 1)] for row in range(1, height + 1)]
    except (AttributeError, KeyError, TypeError) as error:
        raise ValueError(f"无法读取「{heading}」的原生画板表格行列。") from error


def review_table_rows(modules, requests, *, board_directory=None, notes=None):
    """The first requested row is the header. Preserve multiplicity, allowing data rows to reorder."""
    if not requests and notes is None:
        return
    indexed = index_modules(modules)
    lines = {cell: line for _, cell, line in modules}
    expected_tables = {}
    checked_owners = set()
    for module, heading, *columns in requests:
        expected_tables.setdefault((module, heading), []).append([comparison_value(value) for value in columns])

    for (module, heading), expected in expected_tables.items():
        label = module if heading == "." else f"{module}／{heading}"
        cells = indexed.get(module, [])
        if len(cells) != 1:
            yield None, f"「{module}」匹配到 {len(cells)} 个模块，请用唯一模块名或其定位标识。"
            continue
        cell = cells[0]
        try:
            header, *data = expected
            if not data or len(header) < 2 or not all(header) or any(len(r) != len(header) for r in data):
                raise ValueError("请给出表头和数据行，每行列数应与表头一致。")
            owner = table_owner(cell, heading)
            checked_owners.add(owner)
            if board_directory is None:
                tables = owner.findall("table")
                if len(tables) != 1:
                    raise ValueError(f"该处需有一张直属格内对照表，实际 {len(tables)} 张。")
                actual = [[comparison_value(block_text(c, line_break="\n")) for c in row]
                          for row in logical_rows(tables[0])]
            else:
                actual = read_board_table(owner, heading, board_directory, normalize=comparison_value)
            if not actual or actual[0] != header:
                raise ValueError("表头需对应「" + "｜".join(header) + "」。")
            expected_counts = Counter(tuple(row) for row in data)
            actual_counts = Counter(tuple(row) for row in actual[1:])
            for description, counts in (("缺少", expected_counts - actual_counts),
                                        ("多出", actual_counts - expected_counts)):
                for row, count in counts.items():
                    suffix = f" × {count}" if count > 1 else ""
                    yield lines[cell], f"{label}　{description}一行「{'｜'.join(row)}」{suffix}。"
        except (OSError, ValueError) as error:
            yield lines[cell], f"{label}　{error}"
    if notes is not None:
        notes.extend(comparison_notes(modules, checked_owners))


def add_table_argument(parser):
    parser.add_argument("--table-row", nargs="+", action="append", default=[],
                        metavar="值", help="模块、直属业务标题（整格用 .）、各列。按组先给表头，再逐行给本期预期。")


def validate_table_arguments(parser, requests):
    if any(len(row) < 4 or not row[0].strip() or not row[1].strip() for row in requests):
        parser.error("--table-row 需要模块、归属和至少两列。")
