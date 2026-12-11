---
name: workspace-awareness
description: "当前工作区是一个 specs 仓库（含 requirements/ 和 workspace-repos.json），启用 workspace-specflow 多角色协作工作流。. Prefer when working on files matching: - \"requirements/**\" - \"**/workspace-repos.json"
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
| `/req-new` | 产品 | 初始化需求目录和空飞书文档 |
| `/prd-discovery` | 产品 | 确认本期范围 |
| `/prd-deliver` | 产品 | 做、改原型；还没有 feature list 时按块同步飞书 |
| `/prd-write` | 产品 | 写需求。有清单后直接改飞书 |
| `/prd-feature-list` | 产品 | 同号清单、快照、版本行，并通知需求群 |
| `/prd-review` | 产品 | 审需求 |
| `/product-requirement-risk-gate` | 产品 | 法务预检，结果不进飞书 |
| `/prd-tracking` | 产品 | 写埋点。没有内容则不写这一章 |
| `/prd-knowledge` | 产品 | 查现有实现 |
| `/prd-prototype-review` | 产品 | 走查已有原型 |
| `/req-status` | 任何人 | 看进度，并给出下一条产品技能；同时列出测试状态 |
| `/qa-spec` | 测试 | 从需求详情生成测试 spec。未发布或漂移时仍生成并提示 |
| `/qa-sync-xmind` | 测试 | test-spec.md ↔ XMind |
| `/qa-execute` | 测试 | test/*.md → Case Flow 快速模式上传 |

产品没有点名技能时读 `rules/product-routing.mdc`。章节和阶段读 `references/v3-overrides.md`。

## 需求目录命名

- **目录名**：清洗后中文（如 `requirements/订单退款流程优化/`），便于文件管理器查找
- **metadata.id**：英文关键词 kebab-case slug（如 `order-refund-flow-opt`），创建后不变，供 openspec/脚本引用
- **重名消歧**：`-2`、`-3`… 或 `-MMDD`；不用随机数
- **既有英文目录**（如 `contract-subject-tree/`）保留，与新中文目录共存

## 前置：确保 specs 仓库最新

读取 `requirements/` 前提示 `git pull`。behind remote 时**必须先提示 pull**。

## 产品阶段

行为会变化的正文先确认范围，再确认原型。还没有 feature list 时，飞书手改先拉回覆盖 `prd.md`，再由 `prd-deliver` 按块写回。已有 feature list 后直接改飞书。细则在 `references/v3-overrides.md`。

`/fs-doc` 只处理排版和措辞。token 已经绑在某个需求上时，不用它改需求正文。

## 关键约束

- **必须遵守** `rules/agent-hard-rules.mdc`：写作禁令、禁止擅自删除飞书评论、查询现有实现时先调用 CodeWiki `search_wiki`。该文件 `alwaysApply: true`。
- **必须遵守** `rules/product-routing.mdc` 与 `references/v3-overrides.md`。

- 需求层文件只在 `requirements/` 下操作
- `/qa-spec` 禁止读取 `openspec/changes/`。测试技能保持原入口
- **开发禁止修改 requirements/ 下的文件**
- 没有 `spec_version` 的旧需求继续读 `prd.md` 和 `test/test-spec.md`。已有 `spec/vN` 时读 `feishu-snapshot.md` 和飞书文档，需求目录里不再有 `prd.md`
- 飞书文档已有内容时禁止整篇 overwrite

## 流程阶段

1. **需求发起**：`/req-new` 建目录、`prd.md` 骨架和空飞书文档
2. **确认范围**：`/prd-discovery`
3. **原型**：`/prd-deliver`。团队 specs 里的页面实现再读 `pm-proto`
4. **写文档**：还没有 feature list 时 `/prd-write` 只改 `prd.md`，`/prd-deliver` 按块同步飞书，不记版本
5. **记版本**：`/prd-feature-list` 写下同号清单、飞书快照和版本行，删除 `prd.md`，再发群通知
6. **测试 spec**：`/qa-spec` 可与开发并行。门禁只提示。本技能不改测试入口
7. **Case Flow 执行（可选）**：`/qa-execute`
8. **进度**：`/req-status`

## 需求定位

- 扫描 `requirements/` 下子目录的 `metadata.yaml`
- 列表显示：`name（id: slug）` 或中文目录名
- 已有 feature list 后再改需求，走 `prd-write` 直接改飞书。版本要等下一次 `prd-feature-list`
- 没有 `spec_version` 时，`/qa-spec` 仍读 `prd.md` 或飞书文档。已有 `spec_version` 时读 `spec/vN/feishu-snapshot.md` 和当前飞书文档，不读 `prd.md`

## 权限模型

| 角色 | requirements/<req>/ 读 | requirements/<req>/ 写 | 代码仓库 |
|------|----------------------|----------------------|---------|
| 产品 | prd.md, metadata.yaml | prd.md, prototypes/, metadata.yaml, snapshots/（确认时） | 只读 |
| 测试 | prd.md | test/test-spec.md, metadata.yaml | 只读 |
| 开发 | prd.md, test/test-spec.md | 不修改 `requirements/` 下文件 | 读写 |
