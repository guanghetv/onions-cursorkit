"""Verify a Feishu PRD readback and the customer copy in its linked prototypes."""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from check_scene import (image_matches, logical_rows, ordered_rule_issues, read_document, rows,
                         row_values, rule_content_issues, tidy)
from comparison_tables import add_table_argument, review_table_rows, validate_table_arguments
from rule_hierarchy import review_module_pairs


HEADERS = ["模块名", "示例图", "需求说明"]
COPY_LABELS = {"弹窗提示文案", "弹窗文案", "提示文案", "通知文案"}
EMPTY = {"", "—", "-", "/", "待补", "待补充", "待填写", "待确认", "待定", "tbd", "todo"}
BACKGROUND = re.compile(r"需求概述|(?:需求|业务|项目|产品)?背景(?:[与和及、/].+|说明)?")
TRACKING = re.compile(r"(?:数据|需求)?埋点(?:说明|需求|方案|设计|结论|统计|与.+)?|数据采集(?:说明|需求|方案|结论)?")
HEADING = re.compile(r"h[1-9]")
TEMPLATE_CHAPTERS = ("需求概述", "需求详情", "埋点需求")
REQUIRED_CHAPTERS = ("需求概述", "需求详情")
QUOTED = r"[「“]([^」”]+)[」”]"


def text_of(node):
    return tidy("".join(node.itertext()))


def has_body(block):
    if block.tag == "table":
        return any(has_body(cell) for cell in block.iter("td"))
    return text_of(block).strip("。:： ").lower() not in EMPTY


def body_blocks(parent):
    for child in parent:
        if child.tag in {"doc", "document", "body", "section"}:
            yield from body_blocks(child)
        else:
            yield child


def heading_label(block):
    title = text_of(block)
    return re.sub(r"^(?:第[一二三四五六七八九十\d]+章\s*|[（(]?[一二三四五六七八九十\d]+[.、）)]\s*)", "", title).replace(" ", "")


def section_has_body(blocks, index):
    level = int(blocks[index].tag[1])
    for block in blocks[index + 1:]:
        if HEADING.fullmatch(block.tag):
            if int(block.tag[1]) <= level:
                break
        elif (block.tag == "p" and text_of(block) == "项目工程信息"
              or block.tag in {"callout", "blockquote"} and text_of(block).lstrip("📦 ").startswith("项目工程信息")):
            break
        elif has_body(block):
            return True
    return False


def check_sections(root, args):
    blocks = list(body_blocks(root))
    headings = [(i, block, heading_label(block)) for i, block in enumerate(blocks) if HEADING.fullmatch(block.tag)]
    labels = {name for _, _, name in headings}
    custom_titles = args.background_title is not None or args.tracking_title is not None
    standard_titles = labels.intersection(TEMPLATE_CHAPTERS)
    legacy_titles = any(BACKGROUND.fullmatch(name) or TRACKING.fullmatch(name)
                        for name in labels.difference(TEMPLATE_CHAPTERS))
    template = args.template or (not custom_titles and bool(standard_titles)
                                 and (not legacy_titles or labels.issuperset(TEMPLATE_CHAPTERS)))
    if template:
        chapters = [(i, block, name) for i, block, name in headings if name in TEMPLATE_CHAPTERS]
        names = tuple(name for _, _, name in chapters)
        levels = {block.tag for _, block, _ in chapters}
        expected = REQUIRED_CHAPTERS + (("埋点需求",) if "埋点需求" in names else ())
        if names != expected or len(levels) != 1:
            return template, ["请将「需求概述」「需求详情」写成同级章节。有埋点内容时再加同级的「埋点需求」，放在需求详情之后。没有埋点内容时不要写这一章"]
        return template, [f"「{name}」缺少有效正文" for i, _, name in chapters if not section_has_body(blocks, i)]

    errors = []
    background_matches = [i for i, block, name in headings
                          if (text_of(block) == args.background_title if args.background_title is not None
                              else BACKGROUND.fullmatch(name))]
    if background_matches and not any(section_has_body(blocks, i) for i in background_matches):
        errors.append("需求背景缺少有效正文")
    tracking_matches = [i for i, block, name in headings
                        if (text_of(block) == args.tracking_title if args.tracking_title is not None
                            else TRACKING.fullmatch(name))]
    if tracking_matches and not any(section_has_body(blocks, i) for i in tracking_matches):
        errors.append("已写出的埋点章节缺少有效正文。没有埋点内容时不要写这一章")
    return template, errors


def labelled_blocks(cell, labels):
    """Keep the label's own children, or following siblings up to the next label."""
    for parent in cell.iter():
        children = list(parent)
        for index, block in enumerate(children):
            if block.tag not in {"li", "p"}:
                continue
            lead = (block.text or "").strip()
            if not lead and len(block) and block[0].tag in {"b", "strong", "span", "p"}:
                lead = text_of(block[0])
            if re.split(r"[：:]", lead, maxsplit=1)[0].strip() not in labels:
                continue
            yield block
            if block.tag == "p":
                for sibling in children[index + 1:]:
                    if sibling.tag not in {"blockquote", "ol", "ul"}:
                        break
                    yield sibling


def button_labels(blocks):
    labels = []
    for block in blocks:
        for item in block.iter():
            if item.tag not in {"li", "p"}:
                continue
            own = (item.text or "") + "".join(
                ("".join(node.itertext()) if node.tag in {"b", "strong", "span", "a"} else "") + (node.tail or "")
                for node in item)
            labels.extend(re.findall(r"(?:^\s*|点击\s*|点按\s*|轻点\s*|按钮[：:为]?\s*)" + QUOTED, own))
    return list(dict.fromkeys(labels))


@dataclass
class View:
    state: str
    lines: list
    buttons: list


def expected_views(copy, interaction):
    quotes = [node for block in copy for node in block.iter("blockquote")]
    buttons = button_labels(interaction)
    if len(quotes) == 1:
        lines = [text_of(node) for node in quotes[0] if text_of(node)]
        if not lines and text_of(quotes[0]):
            lines = [text_of(quotes[0])]
    elif not quotes:
        # Also accept the workbench's compact convention 标题「…」，正文「…」.
        inline = " ".join(text_of(block) for block in copy)
        lines = re.findall(r"(?:标题|正文|分组)[：:]?\s*" + QUOTED, inline)
        buttons.extend(re.findall(r"按钮[：:]?\s*" + QUOTED, inline))
    else:
        raise ValueError("有多组逐字文案，请在对应原型逐个状态核对")
    if not lines:
        raise ValueError("未定位到本行逐字文案，请对照本行标注及实际界面")
    buttons = list(dict.fromkeys(buttons))
    views = [View("默认", lines, buttons)]
    # A shared title/body may be followed by a state-specific replacement.
    variants = [item for block in copy for group in block if group.tag in {"ul", "ol"}
                for item in group.findall("li")]
    for item in variants:
        item_text = text_of(item)
        match = re.fullmatch(r"(.+?)[，：:]\s*(?:仅)?将(首段|标题)替换为\s*" + QUOTED + r"[。.]?", item_text)
        if not match:
            # Inline labels can be numbered children of the default copy section.
            if (not quotes and not any(child.tag in {"ul", "ol"} for child in item)
                    and re.match(r"^(?:标题|正文|分组|(?:关闭|页签)?按钮)[：:]?\s*" + QUOTED, item_text)):
                continue
            raise ValueError("有单列的状态文案，请在对应原型逐个状态核对")
        state, field, value = match.groups()
        index = 0 if field == "标题" else 1
        if index >= len(lines):
            raise ValueError("状态文案指定的段落在本行不存在")
        variant = lines.copy()
        variant[index] = value
        views.append(View(state, variant, buttons))
    return views


def linked_source(cell, root, document, observed_sources):
    widgets = {b.get("id"): b for b in root.iter("html5-block") if b.get("id")}
    sources = {}
    for node in cell.iter():
        if node.tag == "html5-block":
            sources["#" + (node.get("id") or node.get("data-ref", ""))] = node
        elif node.tag == "a" and node.get("href"):
            href = node.get("href")
            link = urlsplit(href)
            key = unquote(link.fragment)
            doc_id = document.get("document_id")
            relative_anchor = not link.scheme and not link.netloc and not link.path
            host = (link.hostname or "").lower()
            same_doc = relative_anchor or (doc_id and link.scheme == "https"
                and host.endswith((".feishu.cn", ".larksuite.com"))
                and link.path.rstrip("/") == "/docx/" + doc_id)
            if key in widgets and same_doc:
                sources["#" + key] = widgets[key]
            elif "原型" in text_of(node) or href in observed_sources:
                sources[href] = None
    if len(sources) != 1:
        raise ValueError("本行未定位到唯一的原型入口")
    return next(iter(sources.items()))


def embedded_html(widget, document, snapshot):
    if widget is None:
        raise ValueError("请在本行链接打开原型，提供实际可见文案")
    resources = document.get("reference_map")
    entries = resources.get("html5-block") if isinstance(resources, dict) else None
    record = entries.get(widget.get("data-ref")) if isinstance(entries, dict) else None
    if not isinstance(record, dict):
        raise ValueError("原型资源未随全文回读，请保留 +fetch 的资源目录")
    if isinstance(record.get("data"), str) and record["data"].strip():
        return record["data"]
    ref = record.get("path", "")
    if not isinstance(ref, str) or not ref.startswith("@"):
        raise ValueError("原型资源未随全文回读，请保留 +fetch 的资源目录")
    base = snapshot.parent.resolve()
    file = (base / ref[1:]).resolve()
    if base not in file.parents or not file.is_file():
        raise ValueError("回读目录内找不到这一版的原型文件")
    return file.read_text(encoding="utf-8-sig")


def render(html, states):
    command = ["node", str(Path(__file__).with_name("render_copy.cjs"))]
    result = subprocess.run(command, input=json.dumps({"html": html, "states": states}),
                            text=True, capture_output=True, timeout=20 + 6 * len(states))
    if result.returncode:
        raise ValueError(result.stderr.strip() or "浏览器未完成原型回读")
    return json.loads(result.stdout)


def compare(view, actual):
    if actual.get("error"):
        return actual["error"]
    messages = []
    for label, expected, key in (("标题、分组或正文", view.lines, "lines"), ("按钮", view.buttons, "buttons")):
        values = actual.get(key)
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            return "缺少实际显示的" + label
        observed = list(map(tidy, values))
        if observed != expected:
            index = next((i for i, (a, b) in enumerate(zip(expected, observed)) if a != b),
                         min(len(expected), len(observed)))
            want = expected[index] if index < len(expected) else "（无）"
            got = observed[index] if index < len(observed) else "（无）"
            messages.append(f"{label}第 {index + 1} 项，正文「{want}」，原型「{got}」")
    return "；".join(messages)


def read_observations(path, document):
    if not path:
        return []
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if (not isinstance(data, dict) or not document.get("document_id") or document.get("revision_id") is None
            or data.get("document_id") != document["document_id"]
            or str(data.get("revision_id")) != str(document["revision_id"])):
        raise ValueError("浏览器记录与飞书全文的文档或修订号不一致")
    views = data.get("views")
    if not isinstance(views, list) or not views:
        raise ValueError("浏览器记录需要至少一个可见状态")
    for view in views:
        if (not isinstance(view, dict) or
                not all(isinstance(view.get(k), str) and view[k].strip() for k in ("module", "source", "state"))):
            raise ValueError("浏览器记录中的每个状态须对应模块、入口与状态名")
    return views


def detail_tables(root):
    """Only inspect module tables in the details chapter, including its subsections."""
    level = None
    for block in body_blocks(root):
        if HEADING.fullmatch(block.tag):
            depth = int(block.tag[1])
            if heading_label(block) == "需求详情":
                level = depth
            elif level is not None and depth <= level:
                level = None
        elif level is not None and block.tag == "table":
            yield block


def copy_rows(tables, target, *, require_module_header=False):
    for table in tables:
        table_rows = iter(rows(table))
        header = row_values(next(table_rows, ()))
        if header != HEADERS:
            if (require_module_header and "需求说明" in header and
                    ("模块名" in header or any(s.startswith("示例图") for s in header))):
                raise ValueError("需求详情的页面模块表应按「模块名｜示例图｜需求说明」三列排列。")
            if (not target and len(set(header).intersection(HEADERS)) >= 2
                    and next(labelled_blocks(table, COPY_LABELS), None) is not None):
                raise ValueError("页面需求详情表需按「模块名｜示例图｜需求说明」三列核对")
            continue
        grid = logical_rows(table)
        next(grid)
        for raw, row in zip(table_rows, grid):
            if all(cell.tag == "th" for cell in raw):
                continue
            if len(row) != 3 or len(set(row)) != 3:
                if require_module_header or ((not target or row and text_of(row[0]) == target)
                        and next(labelled_blocks(raw, COPY_LABELS), None) is not None):
                    raise ValueError("详情表有一行无法对应模块、示例图和说明")
                continue
            if row[2] in raw and row[2].tag == "td":
                yield text_of(row[0]), row[1], row[2]


def check_detail_rows(root, keep_style, expected_pages, rule_pairs=(), *, template,
                      table_rows=(), board_directory=None):
    errors = []
    matches = Counter()
    requested = keep_style | expected_pages
    modules = []
    for name, image_cell, description in copy_rows(detail_tables(root), None, require_module_header=template):
        modules.append((name, description, None))
        row_keys = {name}
        if requested:
            row_keys.update("#" + node.get("id") for node in description.iter() if node.get("id"))
        matches.update(requested.intersection(row_keys))
        if expected_pages.intersection(row_keys) and not image_matches(image_cell):
            errors.append(f"{name}　示例图格中缺少带图片来源的原生图片。")
        if template and not keep_style.intersection(row_keys):
            errors.extend(f"{name}　{problem}" for problem in ordered_rule_issues(description))
        errors.extend(f"{name}　{problem}" for problem in rule_content_issues(description))
    errors.extend(problem for _, problem in review_module_pairs(modules, rule_pairs, all_modules=True))
    notes = []
    errors.extend(problem for _, problem in
                  review_table_rows(modules, table_rows, board_directory=board_directory, notes=notes))
    for key in sorted(requested):
        if matches[key] == 0:
            errors.append(f"「{key}」未匹配需求详情三列表中的模块。")
        elif matches[key] > 1:
            errors.append(f"「{key}」对应多行，请用 #说明格块ID 指明要核对的行。")
    return errors, [note for _, note in notes]


def check_copy(name, image_cell, description, copy, root, document, snapshot, observations):
    observed = [v for v in observations if v["module"] == name]
    source, widget = linked_source(image_cell, root, document, {v["source"] for v in observed})
    views = expected_views(copy, list(labelled_blocks(description, {"交互"})))
    states = [v.state for v in views]
    if observed:
        if any(v["source"] != source for v in observed):
            raise ValueError("浏览器记录的原型入口与本行链接不一致")
        if Counter(v.get("state") for v in observed) != Counter(states):
            raise ValueError("浏览器记录的状态与本行文案不一致")
        actual = {v["state"]: v for v in observed}
    else:
        actual = render(embedded_html(widget, document, snapshot), states)
    errors = []
    for view in views:
        problem = compare(view, actual.get(view.state, {}))
        if problem:
            errors.append(f"{name}／{view.state}　{problem}")
    return errors


def main():
    parser = argparse.ArgumentParser(
        description="核对飞书 PRD 的章节与原型可见文案",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=('外链原型的浏览器记录示例（每个实际状态一项）\n'
                '{"document_id":"文档ID","revision_id":12,"views":['
                '{"module":"通知弹窗","source":"本行原型网址","state":"默认",'
                '"lines":["标题","第一段","分组标题","第二段"],"buttons":["知道了"]}]}\n'
                '同一文档里的 HTML 原型入口可写成 #块ID。'))
    parser.add_argument("snapshot", type=Path, help="飞书全文回读 JSON 或 DocxXML")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--template", action="store_true", help="明确按团队三章及列表编号核对，也适用于尚未整理好旧目录的稿件")
    scope.add_argument("--copy-only", metavar="模块名", help="只对该行的可见文案")
    parser.add_argument("--background-title", help="使用非常规背景标题时指定原文")
    parser.add_argument("--tracking-title", help="使用非常规埋点标题时指定原文")
    parser.add_argument("--observed", type=Path, help="本次在实际原型采集的可见文本 JSON")
    parser.add_argument("--keep-list-style", metavar="模块名或#块ID", action="append", default=[],
                        help="保留 PM 指定模块的列表样式，同名行用 #说明格块ID，可重复")
    parser.add_argument("--page-module", metavar="模块名或#块ID", action="append", default=[],
                        help="按本期范围或原型指定须在详情三列表配图的页面模块；同名行用 #说明格块ID，可重复")
    parser.add_argument("--rule-pair", nargs=3, action="append", default=[], metavar=("模块", "父项", "子项"),
                        help="用本期材料确定归属，各取可定位的原词。每个明示例子核一次，也可核未写「例」的分支或结果。")
    add_table_argument(parser)
    args = parser.parse_args()
    validate_table_arguments(parser, args.table_row)
    if args.copy_only and (args.keep_list_style or args.page_module or args.rule_pair or args.table_row):
        parser.error("--copy-only 只查指定文案。查说明格的编号、配图或父子关系请使用整稿检查。")
    if args.template and (args.background_title is not None or args.tracking_title is not None):
        parser.error("--template 使用团队章节名。旧目录可用 --background-title 或 --tracking-title 指定标题。")
    if any(not term.strip() for pair in args.rule_pair for term in pair):
        parser.error("--rule-pair 的模块、父项和子项都要填写。")
    errors = []
    notes = []
    modules = []
    try:
        root, document = read_document(args.snapshot)
        if not args.copy_only:
            if (any(node.tag in {"fragment", "excerpt"} for node in root.iter())
                    or document.get("has_more") is True or document.get("truncated") is True):
                raise ValueError("整稿检查需要全文回读")
            template, section_errors = check_sections(root, args)
            errors.extend(section_errors)
            detail_errors, notes = check_detail_rows(root, set(args.keep_list_style), set(args.page_module),
                                                     args.rule_pair, template=template, table_rows=args.table_row,
                                                     board_directory=args.snapshot.parent)
            errors.extend(detail_errors)
        observations = read_observations(args.observed, document)
        for name, image_cell, description in copy_rows(root.iter("table"), args.copy_only):
            if args.copy_only and name != args.copy_only:
                continue
            copy = list(labelled_blocks(description, COPY_LABELS))
            if not copy and "弹窗" in name and description.find(".//blockquote") is not None:
                copy = [description]
            if not copy:
                continue
            modules.append(name)
            try:
                errors.extend(check_copy(name, image_cell, description, copy, root, document, args.snapshot, observations))
            except (OSError, ValueError, subprocess.TimeoutExpired) as error:
                errors.append(f"{name}　待核对：{error}")
        for name in sorted({v["module"] for v in observations}):
            if modules.count(name) != 1:
                errors.append(f"浏览器记录中的「{name}」无法对应本次核对的唯一模块行")
        if args.copy_only and len(modules) != 1:
            errors.append(f"「{args.copy_only}」匹配到 {len(modules)} 行带文案的模块，需定位唯一一行")
    except (OSError, ValueError, ET.ParseError) as error:
        parser.exit(2, f"{error}\n")
    if args.copy_only:
        scope_label = "局部文案"
    elif template:
        scope_label = "整稿（章节、说明格标题与层级、指定父子关系与对照表）"
    else:
        scope_label = "旧目录（背景、埋点及「需求详情」中识别到的模块行）"
    status = "需处理" if errors else "通过"
    if notes and not errors:
        status = "结构通过，选表待复核"
    print(f"{status}　飞书修订 {document.get('revision_id', '未提供')}　{scope_label}，{len(modules)} 行标注的文案。")
    for note in notes:
        print(f"选表复核　{note}")
    if not args.copy_only and not errors:
        table_count = len({tuple(row[:2]) for row in args.table_row})
        print(f"本次对照 {len(args.rule_pair)} 组指定的父子关系、{table_count} 张业务对照表。其他业务判断按实际审阅范围记录。")
    if args.keep_list_style:
        print("按指定样式另核的模块：" + "、".join(dict.fromkeys(args.keep_list_style)))
    if args.page_module:
        print("要求同行原生配图的模块：" + "、".join(dict.fromkeys(args.page_module)))
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
