"""复算 PRD 内容评审的算术和状态。每项业务判断由审阅者提供。"""

import argparse
import json
import sys
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


WEIGHTS = {
    "目标与用户场景": 25,
    "范围与边界完整性": 20,
    "模块结构完整性": 20,
    "规则可判定性": 20,
    "可读性与引用质量": 15,
}
LEVELS = ("P0", "P1", "P2")
STATES = ("待改", "已改待复查", "复查通过")


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"JSON 中的字段重复：{key}")
        result[key] = value
    return result


def field_check(record, allowed, name):
    if not isinstance(record, dict):
        raise ValueError(f"{name}应为对象")
    extras = record.keys() - set(allowed)
    if extras:
        raise ValueError(f"{name}有未知字段：{'、'.join(sorted(extras))}")


def entries(data, name):
    value = data.get(name, [])
    if not isinstance(value, list):
        raise ValueError(f"{name}应为列表")
    return value


def coverage(data):
    covered = {}
    for state in ("已核对", "不适用", "待核实"):
        group = data.get(state, {})
        field_check(group, WEIGHTS, state)
        for dimension, reason in group.items():
            if dimension in covered:
                raise ValueError(f"{dimension}重复标明适用状态")
            if not nonempty(reason):
                raise ValueError(f"{dimension}缺少{state}的依据")
            covered[dimension] = state
    missing = WEIGHTS.keys() - covered.keys()
    if missing:
        raise ValueError(f"以下维度缺少适用状态：{'、'.join(sorted(missing))}")
    return covered


def score(data, *, current=False):
    field_check(data, ("范围", "已核对", "不适用", "待核实", "问题", "待决定"), "评分记录")
    if data.get("范围") not in ("全文", "局部"):
        raise ValueError("范围须为“全文”或“局部”")
    covered = coverage(data)
    deductions = {name: Counter() for name in WEIGHTS}
    identifiers = set()
    open_counts = Counter()
    for issue in entries(data, "问题"):
        field_check(issue, ("编号", "维度", "等级", "状态"), "问题")
        key, dimension, level, state = (issue.get(k) for k in ("编号", "维度", "等级", "状态"))
        if not nonempty(key) or key in identifiers:
            raise ValueError("问题编号为空或重复")
        if not nonempty(dimension) or dimension not in covered:
            raise ValueError(f"{key} 缺少有效的维度")
        if level not in LEVELS or state not in STATES:
            raise ValueError(f"{key} 的等级或状态无效")
        if covered[dimension] == "不适用":
            raise ValueError(f"{key} 归在不适用维度，请先明确实际范围")
        identifiers.add(key)
        if state != "复查通过":
            deductions[dimension][level] += 1
            open_counts[level] += 1

    pending = entries(data, "待决定")
    for item in pending:
        field_check(item, ("问题", "影响本轮结论", "待核维度"), "待决定项")
        if not nonempty(item.get("问题")) or type(item.get("影响本轮结论")) is not bool:
            raise ValueError("待决定项需写明问题，并用 true 或 false 标明是否影响本轮结论")
        if current and item["影响本轮结论"] and "待核维度" not in item:
            raise ValueError("影响本轮结论的决定需填写待核维度；人员、排期等交付决定可填「仅影响交付」。")
        if "待核维度" in item:
            dimension = item["待核维度"]
            if dimension == "仅影响交付":
                continue
            if not nonempty(dimension) or dimension not in WEIGHTS:
                raise ValueError("待决定项的待核维度须使用评分表中的维度名")
            if covered[dimension] != "待核实":
                raise ValueError(f"「{dimension}」受待决定项影响，请在待核实中注明缺少的决定")

    points = {}
    for dimension, weight in WEIGHTS.items():
        if covered[dimension] == "已核对":
            counts = deductions[dimension]
            remaining = weight - counts["P1"] * 8 - counts["P2"] * 3
            points[dimension] = 0 if counts["P0"] else max(0, remaining)
    earned = sum(points.values())
    checked_weight = sum(WEIGHTS[dim] for dim in points)
    unknown = data.get("待核实", {})
    percent = None
    if checked_weight and not unknown:
        raw = Decimal(earned * 100) / Decimal(checked_weight)
        percent = float(raw.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

    conclusions = []
    if open_counts["P0"]:
        conclusions.append("需修复关键问题")
    if any(item["影响本轮结论"] for item in pending):
        conclusions.append("待 PM 决定")
    if unknown:
        conclusions.append("待补证")
    if not checked_weight and not unknown:
        conclusions.append("本次无适用维度")
    if open_counts["P1"]:
        conclusions.append("有待改项")
    if not conclusions:
        conclusions.append("当前范围已核")
    if open_counts["P2"]:
        conclusions.append("有可选优化")

    return {
        "范围": data["范围"],
        "已核得分": earned,
        "已核权重": checked_weight,
        "百分数": percent,
        "分项": points,
        "未关闭": {level: open_counts[level] for level in LEVELS},
        "不适用": data.get("不适用", {}),
        "待核实": unknown,
        "待决定": pending,
        "结论": conclusions,
    }


def report(result):
    percent = result["百分数"]
    normalized = "暂不出分" if percent is None else f"{percent:g}/100"
    print(f"{result['范围']}评审　{normalized}　已核 {result['已核得分']}/{result['已核权重']}")
    print("结论　" + "，".join(result["结论"]))
    for dimension, earned in result["分项"].items():
        print(f"  {dimension}　{earned}/{WEIGHTS[dimension]}")
    for category in ("不适用", "待核实"):
        for dimension, reason in result[category].items():
            print(f"  {category}　{dimension}　{reason}")
    print("未关闭　" + "　".join(f"{level} {n}" for level, n in result["未关闭"].items()))
    for item in result["待决定"]:
        impact = "影响本轮" if item["影响本轮结论"] else "供后续处理"
        print(f"  待决定　{impact}　{item['问题']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", help="UTF-8 JSON 路径，或 - 从标准输入读取")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出复算结果")
    parser.add_argument("--current", action="store_true", help="本轮新评审，核对未决事项对应的内容维度或交付事项")
    args = parser.parse_args()
    try:
        raw = sys.stdin.read() if args.record == "-" else Path(args.record).read_text(encoding="utf-8")
        result = score(json.loads(raw, object_pairs_hook=unique_keys), current=args.current)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"无法复算：{exc}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        report(result)


if __name__ == "__main__":
    main()
