# 优化 rules 转 skill 的 description

## Goal

把 rules 转来的 skill 的 `description` 改成便于模型判断是否注入的精确描述（WHAT + WHEN + 触发词）。

## 已确认决策

| 决策 | 结论 | 理由 |
| --- | --- | --- |
| 范围 | 只改 rules 转来的那批 skill（约 29 个），不扫全仓其它 skill | 用户选 A |
| description 模板 | 模板 1：中文 WHAT + WHEN + 触发词；形如「能力摘要。在…或用户提到…时启用。」 | 用户选 1；对齐 fe-security / create-skill |
| alwaysApply | 同样写满 WHAT+WHEN，不因常驻注入而精简 | 用户确认；统一发现路径 |
| 生成 rule | skill 与生成的 `rules/*.mdc` 共用同一长 description；不改 packaging 双轨 | 用户选 A；简单 |

## Requirements

1. 每个 rules 转来的 `SKILL.md` 的 `description` 含 WHAT（能力/约束）与 WHEN（场景 + 触发词）。
2. 第三人称、中文；专有名词与代码标识保留英文。
3. 不改 skill 正文规范条款；只改 frontmatter `description`（必要时用 `>-` 折行）。
4. 改完后 `python3 packaging/cli.py sync --all && check --all`，保证生成的 `.mdc` description 与 skill 一致。

## Acceptance Criteria

- [x] 约 29 个 rules 源 skill 的 description 均为 WHAT+WHEN 形态。
- [x] `sync --all` / `check --all` 通过。
- [x] 抽样 `security-compliance`、`doc-writing-zh`、`go-coding-style`、`dev-workflow` 可读且含触发词。

## Out of Scope

- 非 rules 转来的既有 skill（如 `fe-security`、编排类 workflow）。
- packaging 增加 `ruleDescription` 双轨字段。
