---
name: rule-dev-workflow
description: "本项目使用 Superpowers + OpenSpec 融合的前端研发工作流。当涉及前端需求开发、组件实现、联调、提测时自动应用。. Prefer when working on files matching: - \"**/*.vue\" - \"**/*.js\" - \"**/*.ts\" - \"**/*.tsx\" - \"**/*.jsx\" - \"**/*.css\" - \"**/*.scss\" - \"**/*.less\" - \"openspec/**"
---

# ⛔ 写入门禁（本 Rule 被 glob 触发时强制生效）

**以下两条门禁在你要写入匹配文件时自动激活，不可跳过。**

## 门禁 1：写入 `openspec/changes/**` 前

你正在触碰 OpenSpec 变更目录。写入前**必须**同时满足以下三项，否则**立即停止写入**并告知用户原因：

1. 本对话中已**正式 Read 并遵循** `superpowers:brainstorming` 技能流程（"做了实质性澄清"≠"正式调用"——必须 Read SKILL.md 并按其流程执行）
2. 前端灰区讨论已完成，或已声明跳过并给出跳过理由（见 `dev-workflow` 步骤 1e 跳过条件）
3. 用户已用自然语言**明确放行**进入落盘阶段

## 门禁 2：修改业务代码（`.vue/.ts/.tsx/.jsx/.js/.css/.scss/.less`）前

你正在触碰前端业务代码。修改前**必须**同时满足以下三项，否则**立即停止修改**并告知用户原因：

1. `openspec/changes/<change-id>/tasks.md` 已存在——若不存在，说明 OpenSpec 制品未完成，须先走完 proposal → specs → tasks
2. 用户已在对话中**确认** tasks 内容
3. 当前 task 遵循 TDD——测试代码须先于实现代码写入（纯配置/样式微调除外）

---

# 前端研发工作流（全局意识）

## 流程阶段

本项目研发流程面向**前端**，分为**线性阶段**和**事件驱动阶段**：

1. **设计探索**：扫描当前仓库 → 采集需求（**workspace-aware**：优先检测 `/dev-start` 传递的需求层上下文，有则直接使用产品 spec 的 MODULE 内容跳过来源询问；无则走多源采集：飞书链接用 **feishu-mcp** 读文档；GitLab 上的 Spec 文档用 **pull-spec 机制**读取内容；**涉及接口改动时从飞书正文提取 YApi 链接并 pull-yapi 只读**（或用户直给链接/ID；不写入变更目录）；截图/纯文字/本地文件统一承接——来源可单一或多个组合，合并后整理为需求事实；MCP 或 token 不可用时须**明确提示**）→ 有设计稿则 **Figma MCP 优先**，样式须**严格遵守设计稿**；局部改版时只动约定范围，页面其余区域稿码不一致须**二次确认**、禁止擅自全页改 → `superpowers:brainstorming` 澄清确认 → 产出前端视角的 API 契约（有 YApi 时以 YApi 字段为主）
2. **OpenSpec 落盘**：使用 `design-to-opsx` 技能，将设计写入 `openspec/changes/` 目录
3. **任务规划**：使用 OpenSpec 创建 `tasks.md`，按组件/页面/功能模块拆分，头部声明 TDD 执行约束
4. **T1 前端开发**：按 task 执行 TDD（写测试→验证失败→最小实现→验证通过），按 Figma 设计稿实现 UI；完成有意义的 task 后**仅在用户明确同意后再提交** Git：先 **`git add .`** → **提交前代码审查（必须）**：若已安装 **aicr-local** 则**必须**优先 **`/cr`**，无法执行 `/cr` 时**按 `aicr-local` 技能**审查暂存区；**未安装 aicr-local** 时由 **Agent 自行对暂存区做同等代码审查**（不得跳过）→ 再优先 **commit Command**（如 `/commit`），否则终端 `git commit`
5. **事件驱动**（T1 后，顺序不定，均可选）：
   - 后端 spec 到达 → `pull-spec`（workspace-aware：工作区内自动发现 / GitLab API / 用户粘贴）→ 切换真实 API → 全量重跑前端 TDD
   - YApi 到达 / re-check / 对齐 YApi / 贴飞书或 YApi 链 → **`re-check`**（默认，内含 pull-yapi 落盘）→ scope 内改代码 + TDD；仅落盘 → `pull-yapi` only（不改业务代码）
   - 测试 spec 到达 → `pull-spec`（workspace-aware：可从 specs 仓库自动读取）→ 写入 `openspec/changes/<change-id>/qa-*.md`（按 MODULE 切片）并做差异分析；可**询问**用户是否马上做 e2e，**须用户确认**后才进入 `e2e-verify`
6. **Browser 交叉验证**（`e2e-verify`）：**先**清单化 TDD/静态结论（无单元测试时如实说明）→ **spec 优先级**：测试 spec 最高，前后端 spec 辅助；与测试 spec 冲突须在 `e2e-report.md` **显著提示** → **二次确认**后用 **Cursor 内置浏览器**（`cursor-ide-browser` / `browser_*`）做 UI 自动化，**不使用** `mcp.json` 中自配的 **chrome-devtools-mcp**；缺账号/页面时引导用户在内置浏览器里**手动登录并跳到验收页**后再由 Agent 接管（见 `e2e-verify`）
7. **归档**：`openspec archive`（仅当 `e2e-report.md` 中 **`## 验收结论`** 允许归档时执行，见下「E2E 与归档」）

## 状态推断

不使用独立状态文件，通过变更目录产物推断当前阶段：
- 无变更目录 → 设计探索
- 有 `proposal.md` 无 `tasks.md` → 任务规划
- `tasks.md` 有未勾选项 → T1 前端开发
- `tasks.md` 全部勾选 → 等待事件驱动或 Browser 验证
- 有 `e2e-report.md` 且 **`## 验收结论`** 为**通过**（阻塞项无），或 **不通过**但已**记录用户同意带已知问题归档** → **可**进入归档（阶段 5）
- 有 `e2e-report.md` 但验收结论为**不通过**且**未**同意带债 → 仍处于 E2E 关闭前（须修复/重跑），**不**提示 `openspec archive`

## E2E 与归档（宽松版）

- 以 `e2e-report.md` 的 **`## 验收结论`** 为唯一归档门禁，不以「是否有报告文件」单独判断。
- **默认**：结论为通过且无阻塞项后再归档。
- **宽松**：结论仍为不通过时，仅当用户**明确同意**带已知问题归档，且报告中已写明同意与摘要时，方可提示 `openspec archive`。

## 关键约束

- **前端视角**：API 契约描述前端期望的接口，T1 开发基于 mock，联调前不依赖真实后端
- **单一真相源**：设计产出物只进 `openspec/changes/*/`，**不**写 `docs/superpowers/specs/`
- **TDD 纪律**：tasks.md 头部声明约束，执行时必须遵循红绿循环
- **设计还原**：有 Figma 设计稿时须按设计稿的视觉规格实现 UI；**局部需求**时只实现约定范围，其余区域稿与代码不一致时**不得擅自全量修改**，须与用户确认
- **需求多源 + workspace-aware**：优先检测 `/dev-start` 需求层上下文；无则多源采集：飞书用 **feishu-mcp**；GitLab Spec 用 **pull-spec 机制**（阶段 1 仅读取、不写入变更目录）；YApi 用 **pull-yapi**（阶段 1 仅用户给链接/ID 时只读）；截图/文字/文件统一承接——来源可单一或组合，合并后整理；MCP 或 token 不可用时明确提示，勿静默跳过
- **commit 粒度与权限**：每个有意义的 task 完成后**可**提交，但须**先经用户确认**；确认后顺序为 `git add .` → **必须完成提交前代码审查**（有 aicr-local 则必须 `/cr` 或该技能流程；无则 Agent 自审暂存区）→ 优先 commit 专用 Command，无则终端提交
- **测试分层**：L1 契约(mock) → L2 行为(Scenario) → L3 联调(真实API) → L4 交叉(Browser)
- **openspec CLI**：由用户在终端执行，Agent 负责文件内容编写

## 变更定位

操作前先定位目标变更：仅 1 个变更目录时自动选定；多个时列出让用户选择；用户在触发语中提到 change-id 时直接使用。

## 事件触发

T1 后的事件由用户**一句话触发**，AI 扫描变更目录产物后自主执行完整链路：
- "后端spec到了/后端接口文档来了/API文档到了 `<链接>`" / "后端 spec 到了"（无链接亦可，workspace-native 自动发现）→ pull-spec + 切换真实API + 全量重跑前端 TDD
- "YApi接口到了/re-check/对齐YApi/继续对齐接口" + 链接 → **re-check**（默认）；「只拉YApi/只落盘」→ pull-yapi only
- "测试spec到了/测试用例来了/QA文档到了 `<链接>`" / "测试 spec 到了"（无链接亦可）→ pull-spec + 差异分析；可提示是否立即 e2e，**确认后**才 e2e-verify
- "跑自动化验证/跑e2e/浏览器验证一下/验证一下这个需求" → e2e-verify（清单 → 确认 → 浏览器自动化；qa 为主，冲突写报告）
- "用这个spec跑e2e `<链接/路径>`" → e2e-verify 延迟模式（代码已提交、无活跃变更时，用户手动指定 spec）
