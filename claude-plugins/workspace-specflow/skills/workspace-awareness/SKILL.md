---
name: workspace-awareness
description: >-
  识别 specs 仓库（requirements/ 与 workspace-repos.json）并启用多角色协作工作流。在编辑 requirements 或 workspace-repos.json，或用户提到 specs 仓库、需求层、workspace-specflow 时启用。
globs:
  - "requirements/**"
  - "**/workspace-repos.json"
---

# Workspace Specflow 多角色协作工作流（全局意识）

## 识别

当前项目含有 `requirements/` 目录和 `workspace-repos.json`，是一个 **specs 仓库**（需求层）。

## 分层说明

- **需求仓库（当前）**：需求管理、持续更新的 prd.md 与飞书需求文档、测试 spec、进度追踪。依赖 Superpowers。
- **代码仓库（其他）**：技术设计、TDD 开发、验证、归档。

当前仓库始终作为需求真相源，代码仓库按需求语义和 MODULE 边界理解并执行。

## 可用技能

| 命令 | 角色 | 用途 |
|------|------|------|
| `/req-new` | 任何人 | 初始化需求目录（中文目录名 + 英文 id slug；写作规范骨架） |
| `/pm-proto` | 产品 | 原型只留核心流程和交互 |
| `/pm-spec` | 产品 | 多轮只改本地 `prd.md`。每一轮先提示三端差异。写完后二次确认，再引导 `/prd-publish`。不在这一步设 `confirmed` |
| `/prd-risk` | 产品 | 产品需求风险预检。发布时按新鲜度自动跑，也可手动重跑 |
| `/prd-feishu-sync` | 产品 | 创建、回收、状态、换绑。用户说同步到飞书时改走 `/prd-publish`。push 只在发布第 4 步执行 |
| `/prd-check` | 产品 | 一次检查内容、对齐和可读性。结果回写飞书文末「文档状态」。旧命令 `/prd-consistency-check` 走这里 |
| `/prd-publish` | 产品 | 本地文档已经写完，用户第二次确认发布，或单独说「同步到飞书」时走这里。预检 → push → `/prd-check` → 基线。找到群后 POST 需求更新通知 webhook，由葱明发群，并引导提交代码。无群或 POST 失败则跳过，基线仍有效。本机不发飞书消息 |
| `/qa-spec` | 测试 | 从需求详情生成测试 spec。未发布或漂移时仍生成并提示 |
| `/qa-sync-xmind` | 测试 | test-spec.md ↔ XMind |
| `/qa-execute` | 测试 | test/*.md → Case Flow 快速模式上传 |
| `/req-status` | 任何人 | 查看是否已确认、基线 revision 与测试状态 |

## 需求目录命名

- **目录名**：清洗后中文（如 `requirements/订单退款流程优化/`），便于文件管理器查找
- **metadata.id**：英文关键词 kebab-case slug（如 `order-refund-flow-opt`），创建后不变，供 openspec/脚本引用
- **重名消歧**：`-2`、`-3`… 或 `-MMDD`；不用随机数
- **既有英文目录**（如 `contract-subject-tree/`）保留，与新中文目录共存

## 前置：确保 specs 仓库最新

读取 `requirements/` 前提示 `git pull`。behind remote 时**必须先提示 pull**。

## 产品流程脑暴门禁（`/pm-proto`、`/pm-spec`）

写入 `prototypes/` 或结构化改写 `prd.md` **之前**，必须：

1. Read 并遵循 `superpowers:brainstorming`
2. 与用户完成灰区确认（一次一问）
3. 用户明确放行

## 三端对齐门禁

原型、飞书需求文档、`prd.md` 任一端先改时，写入另外两端之前必须：

1. **Read** `references/three-way-sync.md`（相对本插件根目录；在 specs 仓库会话里按已安装的 `workspace-specflow` 插件路径定位）
2. 用 `lark-cli docs +fetch` 读绑定飞书文档；同时读本地 `prd.md` 与原型。聊天里粘贴的飞书正文或链接只当线索，不能代替这次 fetch
3. 展示哪一端更新、影响哪些模块、另外两端建议怎么写回
4. 用户明确确认前，不改另外两端，也不用本地旧稿 `push` 盖掉飞书手改

命中任一条就要走上面的门禁，不要求用户先说出命令名：

- 用户贴了飞书链接或正文，要求更新 `prd.md`、原型，或「同步回来 / 按飞书改本地」
- 飞书或原型有当前 `prd.md` 没有的内容（细则见 `three-way-sync.md`「草稿超前，还是另一端多了内容」）。本地只是还没推上去时不因此停下
- `/prd-feishu-sync pull` / `reconcile`
- `/pm-spec`、`/pm-proto`、`/prd-publish`、`/prd-check` 开始时（细则以各自技能和 `three-way-sync.md` 为准）
- 用户贴了飞书链接，要求更新需求、改范围，或说这条先不做了

链接先按「同一文档的 wiki 与 docx」解开。`obj_token` 等于某个需求的 `doc_token`，或 `node_token` 等于该需求的 `wiki_token`，或等于该需求展示地址里的 token，就是这篇绑定文档。对上之后按用户这句话分流，不要求用户再说命令名：

| 用户在说什么 | 走哪条 |
|---|---|
| 同步回来、按飞书改本地、飞书里我已经改过了 | 拉回。第一次确认后只写本地。写完二次确认，再引导 `/prd-publish`。拉回本身不跑 `/prd-check`，不钉基线 |
| 更新需求、改范围、这条先不做了，并带上这篇绑定文档 | 新的产品决定。第一次确认后写入本地 `prd.md`，然后停住做二次确认。第二次同意后才执行 `/prd-publish` |

`/fs-doc` 只处理排版和措辞。token 已经绑在某个需求上时，不用它改需求正文。

只在拉回和 reconcile 写回本地之后：`metadata.consistency.status=unknown`；若写了本地契约，飞书文末「文档状态」重置为未校验态（emoji `📎`、`background-color="light-blue"`、`border-color="blue"`、校验行「未校验」），不写成通过。不在这一步跑 `/prd-check`，不写基线。发布仍由 `/prd-publish` 第 6 步跑 `/prd-check`。

## 关键约束

- **必须遵守** `rules/agent-hard-rules.mdc`：写作禁令、禁止擅自删除飞书评论、查询现有实现时先调用 CodeWiki `search_wiki`。该文件 `alwaysApply: true`。
- **必须遵守** 上文「三端对齐门禁」与 `references/three-way-sync.md`。

- 需求层文件只在 `requirements/` 下操作
- `/qa-spec` 禁止读取 `openspec/changes/`
- prd.md 以《产品组 PRD 写作规范》为准。`/req-new` 只建需求概述、版本表、背景与目标、需求详情。关键关注、回归范围、Feature List、关联材料、数据观察有内容才加。飞书文末只有一块「文档状态」
- **开发禁止修改 requirements/ 下的文件**
- 基线快照：`snapshots/prd-baseline-*.md`。旧的 `prd-v5-*.md`、`prd-v9-*.md` 只在没有新基线时回落读取
- 版本表新行、基线快照、`prd.baseline.revision_id`、把「文档状态」写成通过，只在 `/prd-publish` 没有 critical 之后写入。细则见 `rules/agent-hard-rules.mdc`
- 开发在代码仓库按 fe-specflow / be-specflow / onion-sdd 启动。未漂移时读 `prd.md`。飞书序号不等于 `prd.baseline.revision_id`，或 `prd.md` 正文与基线快照不一致时，读快照。只多出版本表行不算不一致。不再提供 `/dev-start`
- 飞书文档已有内容时禁止整篇 overwrite。背景与目标可以保留。已有旧稿不得为补洞重排关键关注/回归，也不得把它们后面的章节整段前移。新文档不补「一、」到「七、」

## 流程阶段

1. **需求发起**：`/req-new` → 中文目录 + 文档骨架 + **`/prd-feishu-sync create`**
2. **原型**：`/pm-proto`。只留核心流程和交互
3. **写文档**：`/pm-spec` 可多轮，每一轮先按 `references/three-way-sync.md` 提示原型、飞书和 `prd.md` 的差异，默认只改本地。工作区改完或从飞书拉回后停住，二次确认并引导 `/prd-publish`。不设稿次，不在这一步 `confirmed`
4. **发布基线**：`/prd-publish`。本地已经写完，并且用户第二次确认发布，或单独说「同步到飞书」时，才进入这一步。必要时先 `/prd-risk`，再 push，再 `/prd-check`。没有 critical 才写基线，`warn` 可以。第一次成功把 `prd.status=confirmed`，之后只前进快照、版本表和 `revision_id`。版本表从 `1` 起，每次加 `1`。飞书没读完，或有一句手改和本地不同，先停。每次发布都重新找卡。只有一个可发送群时直接 POST；多个可发送群时按项目卡名称让产品多选，每个选中的群各 POST 一次。找卡时知识库地址和 docx 地址按同一份文档匹配。无群、不选、解析失败或提交失败则跳过，基线仍有效
5. **测试 spec**：`/qa-spec` 可与开发并行。门禁只提示
6. **Case Flow 执行（可选）**：`/qa-execute`
7. **开发**：已确认且未漂移时读 `prd.md`；已漂移时读基线快照
8. **进度追踪**：`/req-status`

## 需求定位

- 扫描 `requirements/` 下子目录的 `metadata.yaml`
- 列表显示：`name（id: slug）` 或中文目录名
- `/pm-spec` 可编写未发布和已发布的需求。已发布后再改，基线要等下一次 `/prd-publish`
- 除 `/qa-spec` 外，下游要求需求已确认且未漂移。漂移包括飞书序号变化，也包括本地 `prd.md` 正文偏离快照

## 权限模型

| 角色 | requirements/<req>/ 读 | requirements/<req>/ 写 | 代码仓库 |
|------|----------------------|----------------------|---------|
| 产品 | prd.md, metadata.yaml | prd.md, prototypes/, metadata.yaml, snapshots/（确认时） | 只读 |
| 测试 | prd.md | test/test-spec.md, metadata.yaml | 只读 |
| 开发 | prd.md, test/test-spec.md | 不修改 `requirements/` 下文件 | 读写 |
