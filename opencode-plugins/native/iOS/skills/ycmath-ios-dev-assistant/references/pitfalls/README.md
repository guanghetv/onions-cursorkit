# 踩坑库（Pitfalls）

沉淀 **AI 写错 → 用户指出 / 编译失败 → 改对** 的可复用经验，避免同一类坑反复踩。

| 文档 | 用途 |
|------|------|
| [ui-pitfalls.md](ui-pitfalls.md) | SwitchUI / 布局 / 横竖屏 / 弹框 / 样式等 **UI·语法·框架** 类 |
| [biz-pitfalls.md](biz-pitfalls.md) | 路由 / CMD / 桥 / 登录 / 业务规则等 **业务域** 类 |
| [TEMPLATE.md](TEMPLATE.md) | 单条条目模板（复制后填） |

规范（`rules/`）写「该怎样」；样板间写「长什么样」；**踩坑库写「别再这样错」**。

## 写后检索与自动修复（优先）

**触发**：AI 写完代码后的编译校验 / 逻辑自检发现问题时（与交付前编译同一阶段）。

```text
编译或逻辑自检发现问题
  → pitfall-search.py --error "报错/疑点"
  → APPLY_PITFALL：按最高分条目「正确写法」改代码
  → 复编译 / 复检
  → 仍失败：用新错误再 search；NO_MATCH：常规修 + 事后入库评估
```

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-search.py \
  --error "编译错误或逻辑疑点"
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-search.py \
  --error-file /tmp/build.log
```

| 输出 | 含义 |
|------|------|
| `APPLY_PITFALL` + `fix_hint` | 必须优先按 hint 修复，禁止无视踩坑盲改 |
| `NO_MATCH` | 库中无条；常规修复，修通后走下方入库 |

即使编译绿，也要扫一眼硬性约定相关逻辑（高度公式、plist、横屏可滚等）；有疑点同样先 search。

## 何时必须评估入库（钩子）

出现以下任一情况，在**改对并确认有效后**，必须走「价值判定 → 查重 → 写入/更新」：

1. 用户指出本次生成的代码/方案有误，并给出正确方向或确认修复结果
2. 编译/运行报错由**本次 AI 写出的错误用法**引起（非整机无关依赖）
3. Agent 自检（含写后检索修复）发现对 SwitchUI / 工程惯例 / 业务规则的错误假设，并已纠正

**不要**等用户再说「记一下」——交付前自检清单含本项。

## 价值判定（有价值才加入）

| 判定 | 加入？ | 例子 |
|------|--------|------|
| 可复用的框架/API 误解 | ✅ | `"100%-a-b"` 高度解析错误 |
| 易再犯的工程惯例遗漏 | ✅ | Swift 路由忘写 `SwiftRouterClass.plist` |
| 业务规则非显而易见 | ✅ | 某接口字段含义、默认地址互斥逻辑 |
| 纯笔误 / 重命名 / 缩进 | ❌ | 变量名打错一个字母 |
| 环境/无关依赖 | ❌ | 模拟器缺 `ALXPrinter` 链接 |
| 已与现有条目实质相同 | ❌ 新开；可 → 更新旧条 | 同一高度减法再写一遍 |
| 已是 SKILL 硬性约定且无新细节 | ❌ 或仅给硬规则补一句示例 | 重复抄硬规则无案例 |

**一句话**：后人读完能少踩一次坑 → 有价值；只是本次 diff 流水账 → 无价值。

## 查重与更新

写入前：

1. 打开对应 `ui-pitfalls.md` 或 `biz-pitfalls.md`，按 **标题 / 标签 / 错误写法关键词** 扫一遍
2. 或跑：`python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-dedup.py --doc ui --query "关键词"`
3. 决策：

| 结果 | 动作 |
|------|------|
| **无相近条** | 按 TEMPLATE **新增**一条，分配新 ID |
| **同一坑、新案例更好** | **更新**旧条：修正「正确写法」、补「补充」、刷新「更新日期」 |
| **同一坑、无新信息** | **跳过**，交付时写「踩坑库已有：PIT-UI-xxx」 |
| **相关但不同根因** | **新增**，可在文中互相链接 ID |

禁止把无关小改动拆成多条水文。

## 条目 ID 规则

- UI：`PIT-UI-001`、`PIT-UI-002`…
- 业务：`PIT-BIZ-001`…
- 新 ID = 当前文件内最大序号 + 1（脚本可辅助打印建议 ID）

## 与 SKILL 硬性约定的关系

- 高频、必须遵守的 → 同时升格进 `SKILL.md`「硬性约定 / UI 注意点」
- 踩坑库保留**错误→正确对比与案例**，硬规则只保留短结论
- 升格后仍保留踩坑条目，并在条目中注明「已写入 SKILL §…」
