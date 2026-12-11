"""Render a trusted local PRD, preserving tables, nested lists, and relative images."""
import argparse
from html import escape
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from typing import NamedTuple

STYLE = """
:root{font:16px/1.65 "Source Sans 3","PingFang SC","Microsoft YaHei",sans-serif;color:#1d2b31;background:#f4f5f1}
*{box-sizing:border-box}body{margin:0}main{max-width:1160px;margin:28px auto;padding:36px clamp(18px,4vw,64px);background:white}
h1,h2,h3{line-height:1.35}h1{margin:0 0 1rem}h2{margin:2rem 0 .65rem;color:#153f3e}
table{border-collapse:collapse;width:100%;margin:.6rem 0 1rem}th,td{border:1px solid #c6d0cf;text-align:left;vertical-align:top;padding:10px 12px;overflow-wrap:anywhere}th{background:#edf3f1}
table.module{table-layout:fixed}table.module>thead>tr>th:first-child:nth-last-child(3){width:14%}table.module>thead>tr>th:nth-child(2):nth-last-child(2){width:38%}table.module>thead>tr>th:first-child:nth-last-child(2){width:37%}
td table{font-size:.95em}td :first-child{margin-top:0}td li{margin:.18em 0}ul,ol{padding-left:1.4em}
figure{margin:0}figcaption{font-size:.87em;color:#4a605d;margin-top:.35em}img,svg{max-width:100%;height:auto}p{margin:.45em 0 .85em}a{color:#096a66}blockquote{margin:1rem 0;padding:.3rem 1rem;border-left:3px solid #75a6a2}pre{white-space:pre-wrap}
@media(max-width:660px){main{margin:0;padding:18px 12px}main>table{display:block;overflow-x:auto}table.module{display:table}th,td{padding:6px}}
@media print{:root{background:white}main{margin:0;padding:0}h2,h3{break-after:avoid}thead{display:table-header-group}}
"""


class ListItemIndent(NamedTuple):
    marker: int
    content: int
    rendered: int


class CompactListIndentation:
    """Keep compact Markdown children under their parent in Python-Markdown."""

    item = re.compile(r"( *)(?:[-+*]|[0-9]+\.)( +)(?=\S)")

    def run(self, lines):
        parents = []
        for index, line in enumerate(lines):
            if not line.strip():
                continue
            indent = len(line) - len(line.lstrip(" "))
            item = self.item.match(line)
            while parents and indent < parents[-1].content:
                parents.pop()

            if not parents:
                if item and indent < 4:
                    parents.append(ListItemIndent(indent, item.end(), indent))
                continue
            parent = parents[-1]
            # Four spaces beyond the item text can introduce literal code.
            if item and parent.content <= indent < parent.content + 4:
                rendered = max(parent.rendered + 4, indent + parent.rendered - parent.marker)
                parents.append(ListItemIndent(indent, item.end(), rendered))
                lines[index] = " " * (rendered - indent) + line
            elif indent >= parent.content and parent.rendered != parent.marker:
                # Paragraphs and literal blocks follow the item they belong to.
                lines[index] = " " * max(0, parent.rendered + 4 - parent.content) + line
        return lines


def render(source):
    try:
        import markdown
    except ImportError as error:
        raise ValueError("本预览需要 Python-Markdown。请使用已安装 markdown 的 Python，或用现有 Markdown 阅读器打开源稿。") from error
    content = source.read_text(encoding="utf-8")
    heading = re.search(r"^# +(.+)$", content, flags=re.MULTILINE)
    title = escape(heading.group(1).strip() if heading else source.stem)
    renderer = markdown.Markdown(extensions=["extra", "sane_lists", "toc"], output_format="html5")
    # Fenced examples and raw HTML have already been stashed by the built-in preprocessors.
    renderer.preprocessors.register(CompactListIndentation(), "nested_list_indents", 15)
    body = renderer.convert(content)
    return (f'<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title}</title><style>{STYLE}</style></head>'
            f'<body><main>{body}</main></body></html>\n')


def main():
    parser = argparse.ArgumentParser(description="将本地可信 PRD 转成同目录阅读页，保留图片相对路径")
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    source = args.source.expanduser().absolute()
    if source.suffix.lower() != ".md":
        raise ValueError("输入须为 .md 源稿。")
    output = source.with_suffix(".html")
    html = render(source)
    exists = output.exists()
    if output.is_symlink() or (exists and not output.read_text(encoding="utf-8").startswith("<!-- prd-deliver preview -->\n")):
        raise ValueError(f"同名 HTML 已存在且独立维护，未覆盖。请先给源稿或阅读页另取文件名：{output}")
    temporary = None
    try:
        with NamedTemporaryFile("w", suffix=".tmp", dir=output.parent, encoding="utf-8", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write("<!-- prd-deliver preview -->\n" + html)
        if exists:
            temporary.replace(output)
        else:
            # Create atomically if another process has not claimed the new name.
            os.link(temporary, output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print(output)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
