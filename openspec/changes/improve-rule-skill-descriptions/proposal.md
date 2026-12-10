# improve-rule-skill-descriptions

## Why

rules 转成 skill 后，`description` 仍是短 WHAT，缺少 WHEN 与触发词，模型难以判断是否注入。

## What Changes

- 仅改 rules 源 skill（约 29 个）的 `description` 为中文 WHAT+WHEN+触发词。
- `alwaysApply` 同样写满；生成的 `.mdc` 共用同一长描述。
- 不改 skill 正文，不改 packaging 双轨。

## Capabilities

### New Capabilities

- `rule-skill-descriptions`：rules 源 skill 的 description 发现质量要求。

### Modified Capabilities

- 无

## Impact

- `plugins/**/skills/**/SKILL.md`（rules 源）与 sync 后的 `plugins/**/rules/*.mdc`、各端投影。

## 已确认决策

| 决策点 | 结论 | 来源 |
|--------|------|------|
| 范围 | 只改 rules 转来的 skill | 用户 A |
| 模板 | 中文 WHAT+WHEN+触发词 | 用户 1 |
| alwaysApply | 同样写满 | 用户确认 |
| 生成 rule | 与 skill 同一长 description | 用户 A |

## 验收

- 29 个 description 含「时启用」类 WHEN。
- `sync --all` / `check --all` 通过。
