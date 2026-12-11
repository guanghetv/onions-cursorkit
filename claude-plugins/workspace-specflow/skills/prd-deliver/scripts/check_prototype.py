"""Compare the prototype in a Feishu design section with the approved artifact."""
import argparse
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from check_delivery import HEADING, body_blocks, embedded_html, heading_label, text_of
from check_scene import read_document


def section_blocks(root, title):
    blocks = list(body_blocks(root))
    indices = [i for i, node in enumerate(blocks)
               if HEADING.fullmatch(node.tag) and heading_label(node) == title.replace(" ", "")]
    if len(indices) != 1:
        raise ValueError(f"需要能唯一定位的「{title}」章节，找到 {len(indices)} 处。")
    index = indices[0]
    level = int(blocks[index].tag[1])
    section = []
    for node in blocks[index + 1:]:
        if HEADING.fullmatch(node.tag) and int(node.tag[1]) <= level:
            break
        section.append(node)
    return section


def normalized_html(html):
    return html.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


def verify(snapshot, source, link, section, version, block_id):
    root, document = read_document(snapshot)
    if (any(n.tag in {"fragment", "excerpt"} for n in root.iter())
            or document.get("has_more") or document.get("truncated")):
        raise ValueError("原型核对需要飞书全文回读及随稿资源。")
    blocks = section_blocks(root, section)
    if version and not re.search(r"(?<![A-Za-z0-9])" + re.escape(version) + r"(?![A-Za-z0-9])",
                                 "\n".join(text_of(b) for b in blocks)):
        raise ValueError(f"设计稿章节未标明本次确认的版本 {version}。")
    if source:
        widgets = [n for b in blocks for n in b.iter("html5-block")
                   if block_id is None or n.get("id") == block_id]
        if len(widgets) != 1:
            raise ValueError("请定位唯一的随稿交互原型，多份原型用 --block-id 指定实际块。")
        if normalized_html(embedded_html(widgets[0], document, snapshot)) != normalized_html(source.read_text(encoding="utf-8-sig")):
            raise ValueError("随稿原型内容与已确认的交付文件不同。")
    else:
        if urlsplit(link).scheme not in {"http", "https"} or not urlsplit(link).netloc:
            raise ValueError("请指定 PM 确认的完整原型网址。")
        if block_id is not None:
            blocks = [n for b in blocks for n in b.iter() if n.get("id") == block_id]
        if not any(n.get("href") == link for b in blocks for n in b.iter("a")):
            raise ValueError("在指定设计稿位置未找到已确认的原型链接。")
    return document.get("revision_id")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--file", type=Path, help="PM 确认的自包含交付文件")
    sources.add_argument("--link", help="PM 确认的固定版本网址，仍需实际打开并体验")
    parser.add_argument("--section", default="UI 设计稿")
    parser.add_argument("--version", help="核对章节标出的版本")
    parser.add_argument("--block-id", help="有多份原型时指定实际使用的块")
    args = parser.parse_args()
    rev = verify(args.snapshot, args.file, args.link, args.section, args.version, args.block_id)
    print(f"已核对{f'修订 {rev} 的' if rev is not None else ''}设计稿{'文件内容' if args.file else '链接地址'}。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ET.ParseError) as error:
        sys.exit(str(error))
