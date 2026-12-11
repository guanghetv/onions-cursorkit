"""Find visible signs of flattened rules in a module description cell."""
import re


# UI copy may itself contain conditions, punctuation or the word "例如".
QUOTED = re.compile(r'“[^”]*”|「[^」]*」|『[^』]*』|"[^"\n]*"|`[^`\n]*`')
EXAMPLE = re.compile(r"(?:^|(?<=[。！？；;，,（(：:\s]))(?:例如|比如|举例|譬如|"
                     r"(?:示例|例子|例)(?=[\s：:，,、。]|$)|以[^。，；,;]{1,40}?为例)")
WHEN = re.compile(r"(?:^|(?<=[，,]))\s*(?!(?:此时|这时|届时|同时)[，,])[^，,。；;]{1,40}(?:时|情况下)[，,]")
CONDITION = re.compile(r"^(?:如果|若(?!干)|否则|无论|只有|尚未|已经|重复|一旦)")
SEPARATORS = re.compile(r"[。！？；;!?\n]+")
OPAQUE = {"table", "blockquote", "pre", "code", "whiteboard", "img", "html5-block"}


def text_issues(text, has_parent):
    words = QUOTED.sub("□", text).strip()
    example = EXAMPLE.search(words)
    if example:
        if example.start() == 0:
            if not has_parent:
                yield "示例与主规则平级，请放到它解释的具体规则下。"
            return
        yield "示例混在规则正文中，请放到这条规则的子项，或删去复述。"
    sentences = [s.strip() for s in SEPARATORS.split(words) if s.strip()]
    # Distinct conditional sentences, or a new condition after two other statements.
    # A single action followed by its result can stay in one point.
    decisions = [i for i, s in enumerate(sentences) if CONDITION.match(s) or WHEN.search(s)]
    if len(decisions) >= 2 or any(i >= 2 for i in decisions) or any(len(WHEN.findall(s)) >= 2 for s in sentences):
        yield "同一项内连续出现不同判断，请把独立规则或条件分开。"


def own_text(node):
    """Exclude the words of children and literal UI blocks from the current rule."""
    parts = [node.text or ""]
    for child in node:
        if child.tag == "br":
            parts.append("\n")
        elif child.tag not in OPAQUE and child.tag not in {"ol", "ul", "li"}:
            if child.tag == "p":
                parts.extend(("\n", own_text(child), "\n"))
            else:
                parts.append(own_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def leading_title(item):
    """Read only a leading bold label. Bold UI copy later in a rule is not its title."""
    first = item
    while first.tag in {"li", "p", "span"} and not (first.text or "").strip() and len(first):
        first = first[0]
    if first.tag in {"b", "strong"}:
        return "".join(first.itertext()).strip()
    return ""


def group_title_issues(cell):
    items = [item for group in cell if group.tag in {"ol", "ul"} for item in group.findall("li")]
    if len(items) < 2:
        return
    for index, item in enumerate(items, 1):
        children = [sub for group in item if group.tag in {"ol", "ul"} for sub in group.findall("li")]
        has_matrix = any(node.tag in {"table", "whiteboard"} for node in item)
        if len(children) < 2 and not has_matrix:
            # A short page fact may have one clarification, as in a PM's hand-edited row.
            continue
        title = leading_title(item)
        if not title:
            yield f"第 {index} 项「{own_text(item).strip()[:24]}」有一组细则，请在项首用加粗业务小标题标明这组讲什么。"
        elif re.search(r"[。；;\n]|[！？!?].+", QUOTED.sub("□", title)):
            yield f"第 {index} 项把完整说明加粗成了标题。保留业务短标题，把操作或结果放在下面。"


def rule_content_issues(cell):
    def inspect(node, path):
        words = own_text(node).strip()
        for issue in text_issues(words, len(path) > 1):
            label = ".".join(map(str, path)) if path else "说明正文"
            excerpt = " ".join(words.split())[:28]
            yield f"{label}「{excerpt}」　{issue}"
        for group in node:
            if group.tag in ("ol", "ul"):
                for i, item in enumerate(group.findall("li"), 1):
                    yield from inspect(item, (*path, i))

    return [*inspect(cell, ()), *group_title_issues(cell)]


def rule_items(container, parent=None):
    """List items with their direct owner, excluding matrices and quoted UI blocks."""
    for group in container:
        if group.tag in ("ol", "ul"):
            for item in group.findall("li"):
                yield parent, item
                yield from rule_items(item, item)


def rule_pair_issues(cell, pairs=(), covered=()):
    items = list(rule_items(cell))
    words = {item: " ".join(own_text(item).split()) for _, item in items}
    checked = set(covered)

    def locate(term):
        term = " ".join(term.split())
        exact = [item for item, text in words.items() if text == term]
        return exact or [item for item, text in words.items() if term and term in text]

    for parent_term, child_term in pairs:
        parents = locate(parent_term)
        if len(parents) != 1:
            yield f"父项「{parent_term}」匹配 {len(parents)} 处，需能唯一定位该规则的原词。"
            continue
        children = set(locate(child_term))
        direct = [item for owner, item in items if owner is parents[0] and item in children]
        if len(direct) == 1:
            checked.add(direct[0])
        elif direct:
            yield f"「{parent_term}」下有多个子项匹配「{child_term}」，请用能区分它们的原词。"
        else:
            yield f"未在「{parent_term}」的直接子项找到「{child_term}」。"

    for owner, item in items:
        # Top-level examples are already reported by rule_content_issues.
        if owner is not None and item not in checked and EXAMPLE.match(QUOTED.sub("□", words[item])):
            yield f"示例「{words[item][:48]}」的直属规则待核。"


def index_modules(modules):
    """Address a module by its name, block ID, or local source line."""
    by_key = {}
    for name, cell, line in modules:
        keys = {name} | {"#" + node.get("id") for node in cell.iter() if node.get("id")}
        if line is not None:
            keys.add(f"#{line}")
        for key in keys:
            by_key.setdefault(key, []).append(cell)
    return by_key


def review_module_pairs(modules, pairs, *, all_modules):
    by_key = index_modules(modules)
    expected = {}
    for key, parent, child in pairs:
        matches = by_key.get(key, [])
        if len(matches) != 1:
            yield None, f"「{key}」匹配 {len(matches)} 行。请用唯一模块名、飞书 #说明块ID 或本地 #行号定位。"
            continue
        expected.setdefault(matches[0], []).append((parent, child))
    for name, cell, line in modules:
        if all_modules or cell in expected:
            for issue in rule_pair_issues(cell, expected.get(cell, ())):
                yield line, f"{name}　{issue}"
