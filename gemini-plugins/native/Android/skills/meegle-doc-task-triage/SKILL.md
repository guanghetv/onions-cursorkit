---
name: meegle-doc-task-triage
description: 使用 Meegle 批量处理飞书项目 APP 迭代需求。Use when the user says phrases like “拖动迭代任务：7.114.0”, “拖动 7.114.0 的任务”, “按 7.114.0 拖板子”, “读取这个文档里的总点数任务并拖到早会”, or asks to batch update project.feishu.cn story tasks from a Feishu Docx document. This skill requires the user to provide a Docx URL, reads task links followed by “总点数：”, derives the planning sprint from the document title such as “7.114.0（07.29-08.11）”, confirms the sprint and task count with the user, then updates planning_sprint, Story Points, workflow node, and sends the operated board list plus total points through a Feishu bot webhook.
---

# Meegle Doc Task Triage

## 适用目标

把用户本次提供的飞书 Docx 文档中标记了 `总点数：` 的飞书需求同步到飞书项目：

1. 当前节点拖到早会节点：`早会认领` 或同模板里的 `早会分配`。
2. `规划迭代` 优先从文档标题解析，如标题 `7.114.0（07.29-08.11）` 解析出 `7.114.0`，就写入 `7.114.0` 对应迭代。
3. `Story Points` 改为任务后 `总点数：` 后面的数字。
4. 处理完成并回读校验后，通过飞书机器人 Webhook 发送消息卡片：Markdown 蓝色有序列表、每条「可点标题 + 点数」、总计点数，并 @周文超、@岳帅。

写入 Meegle 前必须等用户确认。未确认前只读不写、不发消息。

## 文档来源

不存在默认文档地址。用户每次必须提供本次要处理的飞书 Docx URL。

如果用户没有提供文档 URL，停止并询问用户要处理哪份文档，不要沿用历史地址或猜测地址。

默认发送结果到飞书机器人 Webhook：

`https://open.feishu.cn/open-apis/bot/v2/hook/7fcef747-a6fa-4211-a50e-765affe0b1c5`

如果用户给了其他机器人 Webhook，优先使用用户给的值。

## 前置检查

1. 先确认 `meegle auth status --format json` 返回 `authenticated: true`。
2. 需要读取飞书文档时，用 `lark-cli docs +fetch --doc "<url>" --as user --format json`。
3. 从 Meegle URL 取参数时先用 `meegle url decode`，不要手工截 URL。
4. APP 空间必须通过 `meegle project search --project-key ycapp --format json` 解析，使用返回的权威 `project_key`。

## 读取任务清单

1. 读取文档后先取文档标题，例如 `7.114.0（07.29-08.11）`。
2. 从标题中解析规划迭代版本：取标题开头符合 `x.y.z` 的版本号，例如 `7.114.0（07.29-08.11）` 解析为 `7.114.0`。
3. 如果标题无法解析版本号，或用户输入的版本与标题解析出的版本不一致，停止并向用户确认，不要猜。
4. 从文档全文中提取 `project.feishu.cn/.../story/detail/<id>` 需求链接。
5. 只处理任务链接后方同一段落、同一列表项或紧邻文本中出现 `总点数：<数字>` 的任务。
6. `总点数` 支持整数和小数，例如 `总点数：3`、`总点数: 2.5`。
7. 不处理没有 `总点数：` 标记的飞书任务。
8. 同一个 `story_id` 重复出现时只处理一次；如果同一任务出现多个不同总点数，停止并向用户确认。
9. 生成预览清单后，必须同时向用户确认文档标题、规划迭代和任务数量：

```markdown
本次将处理 <N> 条 <version> 需求：
- 文档标题：`<doc_title>`
- 节点：拖到 `早会认领` / `早会分配`
- 规划迭代：`<version>`
- Story Points：使用任务后 `总点数：` 的值
- 总计点数：<sum>

任务列表：
1. <任务标题>（总点数：<points>）
2. <任务标题>（总点数：<points>）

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
2. 否则用 Meegle 查询 `sprint` 类型，按名称精确匹配版本号，如 `7.114.0`。
3. 找不到或匹配多个时，停止并问用户，不要猜。

写入格式示例：

```bash
meegle workitem update \
  --project-key <project_key> \
  --work-item-id "<story_id>" \
  --fields '{"field_key":"planning_sprint","field_value":"[7050051638]"}' \
  --format json
```

## 写 Story Points

把 `Story Points` 写为任务后 `总点数：` 的值：

```bash
meegle workitem update \
  --project-key <project_key> \
  --work-item-id "<story_id>" \
  --fields '{"field_key":"<story_points_field_key>","field_value":"<总点数>"}' \
  --format json
```

注意：

- 不使用文档里其它点数字段或推断值。
- 数字也按字符串传给 `field_value`，如 `"2.5"`。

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

## 发送机器人消息

完成后必须先回读校验 Meegle 三项结果：`planning_sprint`、`Story Points`、早会节点。

只统计成功处理并校验通过的任务，发送**消息卡片**（`msg_type: interactive`，Card 2.0）。不要再用 `post` 手写 `1.` `2.` 纯文本序号。

消息结构要求：

1. 卡片标题：`<version>迭代任务更新列表`
2. 正文先写：`**总计点数：<成功任务总点数>**`
3. 任务列表用 Markdown **有序列表**（飞书原生蓝色序号），每项格式为：标题可点链接 + 空格 + 点数
4. 标题含 `[需求]` 等方括号时，必须用 HTML 链接，避免 Markdown `[text](url)` 解析错乱
5. 文末 @周文超、@岳帅

单条任务 Markdown 示例：

```markdown
1. <a href="https://project.feishu.cn/ycapp/story/detail/<story_id>"><任务标题></a> <点数>
```

完整正文示例：

```markdown
**总计点数：78**

1. <a href="https://project.feishu.cn/ycapp/story/detail/7072490816">[需求]【播放器】视频播放器响应式改造（7.115.0）-只看干货</a> 4
2. <a href="https://project.feishu.cn/ycapp/story/detail/7072564574">[需求]【播放器】选片段-支持新竖屏框架（UI，功能）7.115.0</a> 4
19. <a href="https://project.feishu.cn/ycapp/story/detail/7072579988">[需求]【鸿蒙】播放器抽到库中</a> 3

<at id=ou_0490ee9a9ad83e32df56d1b5081b205f></at> <at id=ou_2eb309a4f227a7fd07861841ba5d2806></at>
```

如果部分任务失败，只把成功任务计入总点数和列表，同时在最终汇报里单独列出失败/跳过项。

发送方式：

```bash
curl -sS -X POST "<webhook_url>" \
  -H "Content-Type: application/json" \
  -d '{
    "msg_type": "interactive",
    "card": {
      "schema": "2.0",
      "config": {"width_mode": "default"},
      "header": {
        "title": {"tag": "plain_text", "content": "<version>迭代任务更新列表"},
        "template": "blue"
      },
      "body": {
        "direction": "vertical",
        "padding": "12px 12px 12px 12px",
        "elements": [
          {
            "tag": "markdown",
            "content": "**总计点数：<成功任务总点数>**\n\n1. <a href=\"https://project.feishu.cn/ycapp/story/detail/<story_id>\"><任务标题></a> <点数>\n2. <a href=\"https://project.feishu.cn/ycapp/story/detail/<story_id>\"><任务标题></a> <点数>\n\n<at id=ou_0490ee9a9ad83e32df56d1b5081b205f></at> <at id=ou_2eb309a4f227a7fd07861841ba5d2806></at>"
          }
        ]
      }
    }
  }'
```

注意：

- 使用机器人 Webhook，不走用户飞书授权。
- 必须用卡片 Markdown 有序列表渲染蓝色序号；禁止在 `post` 里手写 `"1. "` 文本序号。
- 每条任务必须是「可点标题 + 点数」同一行；点数取该任务成功写入/校验通过的 Story Points（即文档 `总点数`）。
- 任务标题必须可跳转到 `https://project.feishu.cn/ycapp/story/detail/<story_id>`；不要只发纯文案或单独贴 URL。
- 标题含方括号时优先 `<a href="...">标题</a>`，不要用 `[标题](url)`。
- @人用卡片 Markdown：`<at id=ou_0490ee9a9ad83e32df56d1b5081b205f></at>`（周文超）、`<at id=ou_2eb309a4f227a7fd07861841ba5d2806></at>`（岳帅）。
- 发送失败时不要重试刷屏；记录错误并汇报。
- Webhook URL 视为敏感信息，不要在最终汇报中完整展开。

## 推荐执行顺序

1. 确认用户本次提供了飞书 Docx URL；没有 URL 就先问用户。
2. 只读解析文档标题，得到规划迭代版本，例如 `7.114.0（07.29-08.11）` -> `7.114.0`。
3. 只读解析文档任务，得到 `<story_id, 名称, 总点数>`。
4. 只读解析项目、字段、迭代 ID。
5. 展示文档标题、规划迭代、任务数量、点数合计和任务清单，等待用户确认。
6. 写入每条任务的 `planning_sprint`。
7. 写入每条任务的 `Story Points`。
8. 将每条任务拖到早会节点。
9. 回读校验三项结果。
10. 通过机器人 Webhook 发送卡片消息（蓝色有序列表 + 可点标题 + 点数 + 总计点数）。
11. 汇报执行结果和消息发送结果。

## 最终汇报

简洁汇报：

```markdown
已处理 <version>：<成功数>/<总数>

- 规划迭代：<成功数>/<总数>
- Story Points（总点数）：<成功数>/<总数>
- 早会节点：<成功数>/<总数>
- 总计点数：<成功任务总点数>
- 机器人消息：已发送 / 未发送（原因）

失败/跳过：
- <story_id> <原因>
```

如果全部成功，只说全部通过，并说明机器人消息已发送。
