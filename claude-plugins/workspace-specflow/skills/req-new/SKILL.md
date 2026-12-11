---
name: req-new
description: >-
  新建需求、建一个需求、req-new、初始化需求目录时使用。
  或提供需求想法、飞书需求文档链接并想创建需求目录。
---

# /req-new — 初始化需求目录

## 前置条件

- 当前项目是 specs 仓库（含 `requirements/` 目录）
- 用户提供需求初步想法或飞书需求文档链接

## 流程

### Step 1: 获取飞书文档

若用户提供飞书链接，优先通过 `lark-cli` 读取文档并提取标题与概要。

- 若 `lark-cli` 不可用：降级使用 `feishu-mcp`（如可用）
- 若两者都不可用：提示建议安装 `lark-cli`
- 若用户未提供飞书链接：直接基于用户输入的需求想法继续初始化

### Step 2: 生成目录信息

自动生成：

- **name**：需求名本身。飞书标题或用户输入归纳后，先去掉末尾可选空格和 `PRD` / `prd`，再去掉成对的 `【】`。`【订单退款】PRD` 得到 `订单退款`。不要只剥整个字符串最外层的一个字符。飞书标题与 `name` 用同一句；目录名按下面的清洗规则，可以更短
- **目录名**：清洗后中文（见下方规则）
- **id**：英文关键词 kebab-case slug（从标题提取英文关键词，**创建后不变**）
- **module**：业务模块名（扫描已有 `metadata.yaml` 自动识别，或用户指定）

**中文目录名规则**：

1. 从 `name` 清洗：去除 `\ / : * ? " < > |`、首尾空白
2. 最长 30 字（超出截断）
3. 扫描 `requirements/` 消歧：
   - 无冲突 → 直接用
   - 有冲突 → 追加 `-2`、`-3` …
   - 序号至 `-9` 仍冲突 → 追加 `-MMDD`（如 `订单退款-0612`）
4. **不使用随机数**

**id slug 规则**：

- 从中文标题生成**英文关键词** slug（非拼音），如「订单退款流程优化」→ `order-refund-flow-opt`
- 仅小写字母、数字、连字符；创建后禁止修改

### Step 3: 用户确认

展示并允许修正：

- 中文目录名：`requirements/<目录名>/`
- `id` slug
- `name`、`module`

用户确认后进入 Step 4。

### Step 4: 创建目录和文件

按 `references/templates.md` 创建：

- `requirements/<中文目录名>/`
- `metadata.yaml`（`prd.status=pending`，`prd.baseline` 为空；含 `feishu.*` / `consistency.*` 占位；不写 v5/v9 稿次）
- `prd.md`（`references/templates.md` 的空骨架。标题等于 `name`。版本表只有表头。概述用用户原话写一段。不预置人员与排期、埋点、风险、文末工程信息和空的资源行）
- `snapshots/.gitkeep`
- `prototypes/.gitkeep`
- `test/test-spec.md`

### Step 4.5: 创建飞书文档（强制）

目录创建成功后，按 `../../references/feishu-write.md` 用 `lark-cli docs +create --as user --doc-format xml` 创建空飞书文档。标题等于 `name`。正文与 `prd.md` 空骨架一致。不写文末「文档状态」，不标红，不记版本行。

按该文件「同一文档的 wiki 与 docx」回写 `doc_url` / `doc_token` / `wiki_token`，并同步 `feishu_doc`。`last_synced_stage=skeleton`。`spec_version` 留空。

若 `lark-cli` 不可用或创建失败：明确报错，不得假装已绑定。用户在 Step 1 已提供飞书链接且希望接管已有文档时，须用户确认后再绑定，不要静默覆盖他人文档。

### Step 5: 提示下一步

默认下一步是 `prd-discovery` 确认范围。行为会变化的正文还要确认原型，再进入 `prd-write`。

## 约束

- 目录名中文、可读；`id` 英文 slug 稳定（废除原 D14「目录 kebab-case」）
- 空骨架由 Agent 代写，产品不单独维护一份初稿
- 不记录 feishu_task（D17）、不记录 created_by（D18）
- 初始化必须留下可用飞书绑定或显式失败提示
