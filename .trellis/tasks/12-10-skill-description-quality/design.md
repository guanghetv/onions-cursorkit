# Design: rules 源 skill description 优化

## 模板

```yaml
description: >-
  <能力与约束摘要>。在 <编辑/实现/审查某类文件或话题>，
  或用户提到 <触发词> 时启用。
```

- 第三人称、中文；标识符保留英文。
- `alwaysApply` 与按需 skill 同一标准。
- 生成的 `.mdc` 原样带上同一 description（现有 sync，不改 packaging）。

## 执行

1. 枚举带 `alwaysApply` / `globs` / `ruleBody` 的 skill。
2. 按插件分批重写 description。
3. `sync --all` + `check --all`。
