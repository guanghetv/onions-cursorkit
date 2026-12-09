---
name: meegle-sprint-triage
description: 使用 Meegle 批量处理飞书项目 APP 迭代需求。Use when the user says phrases like “拖动7.113.0的任务”, “把 7.114.0 的任务拖到早会认领”, “同步迭代/故事点/早会节点”, or asks to batch update project.feishu.cn story tasks from Android 迭代分工文档. This skill reads the iteration table, confirms task count with the user, then only updates workflow node, planning_sprint, and Story Points.
---

# Meegle Sprint Triage

## 适用目标

把某个版本（如 `7.113.0`，也可能是 `7.114.0`）在 Android 迭代分工文档里的需求同步到飞书项目：

1. 当前节点拖到早会节点：`早会认领` 或同模板里的 `早会分配`。
2. `规划迭代` 填为同名迭代，如 `7.113.0`。
3. `Story Points` 改为文档表格里的 `总点数`，不是 `占用点数`。

写入前必须汇总任务数并等用户确认。未确认前只读不写。

## 默认数据源

默认读取这份 Wiki 文档：

`https://guanghe.feishu.cn/wiki/KnwSwOLIGiZZOwkJGYGc61iTnlf`

如果用户给了其他文档 URL，优先使用用户给的 URL。

## 前置检查

1. 先确认 `meegle auth status --format json` 返回 `authenticated: true`。
2. 需要读取飞书文档时，用 `lark-cli docs +fetch --doc "<url>" --as user --format json`。
3. 从 Meegle URL 取参数时先用 `meegle url decode`，不要手工截 URL。
4. APP 空间必须通过 `meegle project search --project-key ycapp --format json` 解析，使用返回的权威 `project_key`。

## 读取任务清单

1. 从文档中定位 `<版本>版本` 标题下的第一张表。
2. 表头按名称识别列：
   - `任务名称`：提取 `project.feishu.cn/.../story/detail/<id>` 链接。
   - `总点数`：作为要写入 `Story Points` 的值。
3. 只处理有需求链接且 `总点数` 非空的行。
4. 生成预览清单后，向用户确认：

```markdown
本次将处理 <N> 条 <version> 需求：
- 节点：拖到 `早会认领` / `早会分配`
- 规划迭代：`<version>`
- Story Points：使用文档 `总点数`

请确认是否开始执行。
```

用户明确确认后才能继续写入。

## 元数据识别

对 `story` 类型读取字段配置：

```bash
meegle workitem meta-fields --project-key <project_key> --work-item-type story --page-num 1 --field-query "Story" --format json
meegle workitem meta-fields --project-key <project_key> --work-item-type story --page-num 1 --field-query "规划迭代" --format json
```

当前 APP 空间常见字段：

- `Story Points`：`field_656ff5`，类型 `number`。
- `规划迭代`：`planning_sprint`，类型 `workitem_related_multi_select`。

仍要以实时 metadata 为准，不要只依赖这里的历史值。

## 查找规划迭代

`planning_sprint` 写入的是迭代工作项 ID 数组字符串。

优先方式：

1. 如果用户提供了“已手动改好”的参考需求，读取该需求的 `planning_sprint`，复用其中 ID。
2. 否则用 Meegle 查询 `sprint` 类型，按名称精确匹配版本号，如 `7.113.0`。
3. 找不到或匹配多个时，停止并问用户，不要猜。

写入格式示例：

```bash
meegle workitem update \
  --project-key <project_key> \
  --work-item-id "<story_id>" \
  --fields '{"field_key":"planning_sprint","field_value":"[7050051638]"}' \
  --format json
```

## 拖到早会节点

每条需求都先读取全部节点：

```bash
meegle workflow get-node --project-key <project_key> --work-item-id "<story_id>" --node-id-list _all --page-num 1 --format json
```

目标节点选择：

- 如果存在 `早会认领`，目标为 `早会认领`。
- 否则如果存在 `早会分配`，目标为 `早会分配`。
- 两者都不存在时，停止并把该需求列为失败，询问用户。

执行规则：

1. 如果目标节点已经是 `doing`，不做节点操作。
2. 如果目标节点是 `not_started`，确认当前 `doing` 节点，直到目标节点变为 `doing`，但不要越过目标节点。
3. 如果目标节点已经 `finished` 且当前节点在它之后，说明已超过早会节点；不要继续推进。需要回滚时先向用户说明影响并单独确认。
4. 如果流转失败提示必填排期、估分、负责人等，不要补字段，因为本技能只改三个位置；记录失败并汇总给用户。

节点确认示例：

```bash
meegle workflow transition \
  --project-key <project_key> \
  --work-item-id "<story_id>" \
  --node-id "<current_node_key>" \
  --action confirm \
  --format json
```

## 写 Story Points

把 `Story Points` 写为文档表格的 `总点数`：

```bash
meegle workitem update \
  --project-key <project_key> \
  --work-item-id "<story_id>" \
  --fields '{"field_key":"<story_points_field_key>","field_value":"<总点数>"}' \
  --format json
```

注意：

- 不使用 `占用点数`。
- 数字也按字符串传给 `field_value`，如 `"2.5"`。

## 推荐执行顺序

1. 只读解析文档，得到 `<story_id, 名称, 总点数>`。
2. 只读解析项目、字段、迭代 ID。
3. 展示任务数和任务清单，等待用户确认。
4. 写入每条任务的 `planning_sprint`。
5. 写入每条任务的 `Story Points`。
6. 将每条任务拖到早会节点。
7. 回读校验三项结果。

## 最终汇报

简洁汇报：

```markdown
已处理 <version>：<成功数>/<总数>

- 规划迭代：<成功数>/<总数>
- Story Points（总点数）：<成功数>/<总数>
- 早会节点：<成功数>/<总数>

失败/跳过：
- <story_id> <原因>
```

如果全部成功，只说全部通过即可。
