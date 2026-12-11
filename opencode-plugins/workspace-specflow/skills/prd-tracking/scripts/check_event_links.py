"""Compare the scene and event pairs in a feature list and a BI event export."""
import argparse
import csv
import json
import re
import sys
from pathlib import Path


ANCHOR = re.compile(r"<!--\s*TRACKING-SYNC-ANCHOR\s+id=([^\s<>\"']+)\s*-->")


def identifier(value, location):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{location}缺少标识。")
    value = value.strip()
    if value in {"—", "-", "待定", "待确认", "TODO", "TBD"} or "{" in value or "}" in value:
        raise ValueError(f"{location}仍是占位符「{value}」。")
    return value


def markdown_lines(content):
    # Fenced examples can contain both tables and anchors. Keep a boundary even
    # for an empty fence so it cannot accidentally join a table to a later anchor.
    fence = ""
    for line in content.splitlines():
        line = line.strip()
        marker = re.match(r"^(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            yield "```"
        elif marker:
            fence = marker[1]
            yield "```"
        else:
            yield line
    if fence:
        raise ValueError("功能清单有未闭合的代码块。")


def cells(line):
    if not line.startswith("|") or not line.endswith("|"):
        return []
    values = re.split(r"(?<!\\)\|", line[1:-1])
    return [value.strip().strip("`").strip() for value in values]


def feature_tables(path, scene_column, event_column):
    lines = list(markdown_lines(path.read_text(encoding="utf-8-sig")))
    pairs, anchors, without_event = set(), set(), set()
    index = 0
    while index < len(lines):
        header = cells(lines[index])
        if lines[index].startswith("<!--") and "TRACKING-SYNC-ANCHOR" in lines[index]:
            raise ValueError(f"第 {index + 1} 行的场景标记缺少对应事件表，或标记格式有误。")
        index += 1
        columns = [i for i, field in enumerate(header) if field in {"埋点名称", event_column}]
        if not columns:
            continue
        if len(columns) != 1 or header.count(scene_column) > 1:
            raise ValueError(f"第 {index} 行的场景列或事件列有重名。")
        start = index
        separator = cells(lines[index]) if index < len(lines) else []
        if len(header) != len(separator) or not all(re.fullmatch(r":?-{3,}:?", s) for s in separator):
            raise ValueError(f"第 {start} 行的事件表缺少 Markdown 表头分隔行。")
        index += 1
        rows = []
        while index < len(lines) and lines[index].startswith("|"):
            row = cells(lines[index])
            if len(row) != len(header):
                raise ValueError(f"第 {index + 1} 行的列数与事件表头不符。")
            rows.append(row)
            index += 1
        if not rows:
            raise ValueError(f"第 {start} 行的事件表没有内容。")
        if scene_column in header:
            scenes = [identifier(row[header.index(scene_column)], f"第 {start + 2 + j} 行的场景") for j, row in enumerate(rows)]
        else:
            while index < len(lines) and not lines[index]:
                index += 1
            anchor = ANCHOR.fullmatch(lines[index]) if index < len(lines) else None
            if not anchor:
                raise ValueError(f"第 {start} 行的事件表下方缺少 TRACKING-SYNC-ANCHOR 场景标记。")
            scene = identifier(anchor[1], f"第 {index + 1} 行的场景")
            if scene in anchors:
                raise ValueError(f"场景标记「{scene}」重复，请核对它属于哪一张事件表。")
            anchors.add(scene)
            scenes = [scene] * len(rows)
            index += 1
        for j, (scene, row) in enumerate(zip(scenes, rows)):
            key = row[columns[0]]
            if key == "—" and any(v.startswith(("无单独事件", "无独立事件", "复用")) for v in row):
                without_event.add(scene)
                continue
            pairs.add((scene, identifier(key, f"第 {start + 2 + j} 行的事件")))
    if without_event & {scene for scene, _ in pairs}:
        raise ValueError("同一场景同时列了事件和「无单独事件／复用」，请明确需要核对的归属。")
    return pairs, without_event


def export_pairs(path, scene_column, event_column):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix.lower() == ".csv":
            reader = csv.DictReader(stream, strict=True)
            fields = reader.fieldnames or []
            if fields.count(scene_column) != 1 or fields.count(event_column) != 1:
                raise ValueError(f"CSV 需要唯一的「{scene_column}」和「{event_column}」列。")
            rows = list(reader)
        elif path.suffix.lower() == ".json":
            data = json.load(stream)
            rows = data.get("events") if isinstance(data, dict) else data
            if not isinstance(rows, list):
                raise ValueError("JSON 需要事件行数组，或含 events 数组的对象。")
        else:
            raise ValueError("事件归属表支持 CSV 或 JSON 导出。")
    pairs = set()
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or None in row:
            raise ValueError(f"导出的第 {i} 条记录格式不完整。")
        scene = identifier(row.get(scene_column), f"第 {i} 条记录的场景")
        event = identifier(row.get(event_column), f"第 {i} 条记录的事件")
        pairs.add((scene, event))
    return pairs


def main():
    parser = argparse.ArgumentParser(description="逐场景核对功能清单与 BI 事件表，只读本地文件。")
    parser.add_argument("feature_list", type=Path, help="功能清单 Markdown，或已列出场景和事件的 CSV/JSON")
    parser.add_argument("events", type=Path, help="同一版本、同一范围的 BI 事件表 CSV/JSON")
    parser.add_argument("--scene-column", default="feature_anchor", help="表中已有的场景列名")
    parser.add_argument("--event-column", default="event_key", help="表中已有的事件列名")
    args = parser.parse_args()
    columns = (args.scene_column, args.event_column)
    try:
        if args.feature_list.samefile(args.events):
            raise ValueError("请选择功能清单和 BI 事件表两份来源。")
        if args.scene_column == args.event_column:
            raise ValueError("场景和事件需要各自的列。")
        without_event = set()
        if args.feature_list.suffix.lower() == ".md":
            expected, without_event = feature_tables(args.feature_list, *columns)
        else:
            expected = export_pairs(args.feature_list, *columns)
        actual = export_pairs(args.events, *columns)
        if not expected or not actual:
            raise ValueError("一侧没有可核对的场景与事件，无法判断归属。")
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"无法核对。{error}\n")
    if without_event:
        print("清单标明无单独事件或另处复用的场景　" + "、".join(sorted(without_event)))
    for scene, event in sorted(expected - actual):
        print(f"事件表缺少　{scene}　{event}")
    for scene, event in sorted(actual - expected):
        print(f"事件表多出　{scene}　{event}")
    if expected != actual:
        return 1
    print(f"归属一致，共 {len(expected)} 对场景与事件。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
