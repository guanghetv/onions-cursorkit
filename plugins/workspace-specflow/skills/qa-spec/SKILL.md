---
name: qa-spec
description: >-
  Use when user mentions: 测试spec/qa-spec/测试用例/生成测试/写测试文档/导出xmind。
  没有版本、审阅未过或正文漂移时仍生成，并在结果里提示风险。
  没有 spec_version 的旧需求读 prd.md。已有 feature list 的需求读飞书快照，不读已删除的 prd.md。
---

# /qa-spec — 需求详情 → 测试 spec（+ 可选 XMind 导出）

## 前置条件

- 没有 `spec_version` 的旧需求：输入是该需求的 `prd.md`，或用户给出的飞书需求文档链接。基线仍是 `prd.baseline` 和旧快照。
- 已有 `spec_version`：不读 `prd.md`。目录里如果还留着这个文件，忽略它。输入是 `spec/vN/feishu-snapshot.md` 和绑定的飞书文档。`N` 等于 `metadata.spec_version`。
- 没有版本、审阅未过、旧目录一致性未过、正文已漂移，都**不阻断**生成
- 这些情况必须在结果开头写明风险。不要建议去跑已删除的 `/prd-publish` 或 `/prd-check`

## 流程

### Step 0: 确保 specs 仓库最新

提示用户在 specs 仓库目录执行 `git pull`。可通过 `git status` 检测是否 behind remote，若 behind 则**必须先提示 pull**。已有 `spec_version` 时，仓库里的最新版本是飞书快照，不是 `prd.md`。

### Step 0.5: 风险提示（不阻断）

先看 `metadata.spec_version`，再读飞书 `revision_id`（有链接或已绑定时用 `lark-cli docs +fetch`）。

**已有 `spec_version`：**

- 快照路径是 `spec/vN/feishu-snapshot.md`。快照里的 `feishu_revision` 是这一版的基线。文件开头没有该字段时，不把当前飞书正文当成已记版本。
- 快照不存在：提示版本记录不完整，仍按当前飞书正文生成
- 飞书当前 `revision_id` 不等于快照的 `feishu_revision`：提示已漂移。按快照生成，并说明飞书上还有没记入版本的改动
- `review.last_result` 为空：提示这一版还没有审阅结论，仍继续生成
- `review.last_result` 写明有未关闭的 P0：提示审阅未过，仍继续生成
- 不使用 `consistency.status` 和 `prd.baseline` 判断新需求

**没有 `spec_version` 的旧需求：**

- `prd.status` 不是 `confirmed`：提示尚未有基线，用例可能超前
- `consistency.status` 为 `fail`：提示旧目录的一致性结论未通过，仍继续生成
- `consistency.status` 缺失或为 `unknown`：提示旧目录还没有一致性结论，仍继续生成
- 没有 `prd.baseline.revision_id`：提示尚未有基线，仍按当前可读正文生成
- 飞书当前 `revision_id` 不等于 `prd.baseline.revision_id`，或当前 `prd.md` 正文与基线快照不一致：提示已漂移。有快照则按快照生成；没有快照则按当前正文生成。只多出版本表那一行不算不一致

### Step 1: 定位需求

**自动模式**：扫描 `requirements/` 下测试 spec 仍为 pending 的需求，包含尚未第一次发布的。每条都生成，并在结果开头写风险。
**手动模式**：用户直接指定路径或飞书链接。未确认、一致性失败、漂移都不跳过。

### Step 2: 读取需求正文

按需求是不是已经有 `spec_version` 选择正文。详情在子文档时，主文档和子文档一起读。

**已有 `spec_version`，命中一条就停：**

1. 快照存在，且飞书当前 `revision_id` 等于快照的 `feishu_revision`：读 `lark-cli docs +fetch` 的当前正文。没有现成链接时用 `metadata.feishu.doc_token`。
2. 已漂移且快照存在：读 `spec/vN/feishu-snapshot.md`，并提示飞书正文已超前。
3. 没有快照：读当前飞书正文。提示可能含还没记入版本的改动。不改读残留的 `prd.md`。

**没有 `spec_version` 的旧需求，命中一条就停：**

1. 已有基线且未漂移：读当前 `prd.md`。用户同时给出飞书链接时，改读 `lark-cli docs +fetch` 的当前正文。未漂移只认两件事：飞书当前 `revision_id` 等于 `prd.baseline.revision_id`，且 `prd.md` 正文与基线快照一致。只多出版本表那一行不算不一致。
2. 已漂移且有基线快照：读快照，并提示正文已超前。旧快照仍按 `prd.baseline.snapshot`，否则 `snapshots/` 里最新的 `prd-v9-*.md`，再否则最新的 `prd-v5-*.md`。
3. 尚未有基线，或没有快照：读当前能读到的正文。有 `prd.md` 读 `prd.md`；用户只给了飞书链接就读该链接。提示可能含尚未记版本的改动。

从需求详情的规则、状态、异常提取可测点。没有独立验收章也可以生成。

**⛔ 输入隔离（决策 D5）**：禁止读取 `openspec/changes/` 下任何开发产出。输入来源：上述正文 + 原型（如有）。

### Step 3: 扫描前后端现状（业务层面）

从 `workspace-repos.json` 解析仓库路径，扫描关键结构，识别可测试的业务行为、操作路径、多端覆盖场景、边界情况。

### Step 4: Brainstorming

调用 `superpowers:brainstorming`，引导测试同学设计测试策略：核心场景、边界与异常、多端覆盖、数据兼容性、特殊约束。

### Step 5: AI 生成测试 spec

**生成原则**：
1. 覆盖这次读到的需求详情里的功能点，按"页面从上到下、从左到右"划分，不遗漏
2. 仅围绕真实功能点生成，不添加无关用例
3. 预期结果只保留一个成立条件
4. 需求详情不写 `MODULE-N`。测试说明沿用自己的 `## MODULE-MS-01` 标题，便于既有 XMind 和 Case Flow 解析；这个编号只出现在 `test/test-spec.md`，不写回飞书。旧测试说明里已有的 MODULE 标题继续沿用（决策 D22）
5. 测试步骤描述业务操作（决策 D24）
6. **场景不使用编号**，仅使用描述性标题（决策 QA-D9），便于 XMind 编辑后 round-trip 同步

**参考资料**：读取 `references/test-writing-guide.md` 获取十大类功能书写要求（输入类、选择类、点击类、展示类、切换类、表格类、计算类、反馈类、时间日期类、文件导入导出类），按功能点类型补充对应的测试场景。

**输出格式**：

```markdown
# 测试用例：<需求标题>

> 来源产品 spec: <实际读取的 prd.md、spec/vN/feishu-snapshot.md 或飞书链接>
> 确认时间: YYYY-MM-DD

## MODULE-MS-01: <模块名称>

### 场景: <正常流程描述>
**测试类型**: 功能测试
**覆盖端**: 运营后台
**前置条件**:
- 条件1
**操作步骤**:
1. 步骤1
**预期结果**:
- 结果1

### 场景: <边界情况描述>
**测试类型**: 边界测试
...
```

测试类型优先级：功能测试 > 边界测试 > 其他按需。
场景标题必须唯一且有描述性，作为 XMind round-trip 时的匹配标识。

### Step 6: 逐段 review

按 MODULE 逐个展示测试场景，测试同学可补充修改。

### Step 7: 覆盖率校验

AI 对照需求详情里的规则、状态和异常：✅ 已覆盖（标注场景标题）/ ❌ 未覆盖（需补充或标记不适用）。不因为没有验收 checklist 判失败。

### Step 8: 确认 & 写入

写入 `test/test-spec.md`。

**已有 `spec_version` 时**，同时满足下面三条，才把 `metadata.test_spec.status` 写成 `confirmed`：

- `spec/vN/feishu-snapshot.md` 存在，且快照有 `feishu_revision`
- 本轮正文来源对应该快照，且飞书当前 `revision_id` 等于该 `feishu_revision`
- `review.last_result` 有结论，并且没有未关闭的 P0

**没有 `spec_version` 的旧需求**，同时满足下面三条，才写成 `confirmed`：

- `prd.status` 为 `confirmed`
- 本轮正文来源是已有基线且未漂移
- `consistency.status` 为 `pass` 或 `warn`

有一条不满足：文件照写，`test_spec.status` 写成 `pending`。还没有版本或正文已漂移时，结果里说明要等对应的 feature list 版本或旧基线对齐后，再确认用例。旧目录的 `consistency.status` 为 `fail`、缺失或 `unknown` 时，说明这一版还不能确认用例。不要指向 `/prd-publish` 或 `/prd-check`。

### Step 9: XMind 导出（可选）

询问是否生成 XMind 文件用于导入飞书项目或在 XMind 中编辑。如果确认，执行 `/qa-sync-xmind export` 流程：

1. 读取 `test/test-spec.md`
2. 按映射规则转换（**参考** qa-sync-xmind 技能的 `references/xmind-mapping.md`）
3. 探测 MCP 工作目录，调用 `create_xmind` 生成到 MCP 工作目录（**不复制到项目目录**）
4. 自动用 `open -a "XMind"` 打开文件
5. 提示：
   - 飞书导入：进入飞书项目 → 测试用例 → 导入 XMind 用例 → 选择"自由模式"，从 MCP 工作目录选取文件
   - XMind 编辑后回写：编辑保存后执行 `/qa-sync-xmind import` 同步回 `test-spec.md`

**注意**：项目目录中不保存 `.xmind` 文件，`test-spec.md` 是唯一真相源。

### Step 10: Case Flow 上传（可选）

询问是否将用例上传至 Case Flow 快速模式执行。如果确认，提示用户执行 **`/qa-execute`**（或在本步直接调用 qa-execute 技能流程）：

1. 读取 `test/test-spec.md`（或当前打开的 `test/*.md`）
2. 自动识别格式：`test-spec` 转换为 6 级嵌套列表，或 Case Flow 嵌套列表直传
3. 上传成功后输出 Session 接力 ID，引导用户在 `https://ai-case-flow.yc345.tv/quick` 底部粘贴进入

**典型顺序**：`/qa-spec` → （可选 `/qa-sync-xmind`）→ **`/qa-execute`**

## 依赖

- `superpowers:brainstorming`（Step 4）
- `mcp-xmind`（Step 9，可选）— MCP Server: `@41px/mcp-xmind`
- Python 3.9+、`curl`（Step 10，可选）— 用于 `/qa-execute` 上传 Case Flow

## 约束

- 输入隔离：绝不读取开发 spec 或 change 目录（决策 D5）
- 需求详情以模块名定位，不新增 `MODULE-N`。测试说明里的 `MODULE-MS` 标题不回写需求正文（决策 D22）
- test-spec.md 是唯一真相源，XMind 是派生产物（决策 QA-D1）
