---
name: hm-huawei-crash-mr-feishu
description: >-
  华为 AppGallery Connect（AGC）线上崩溃查询与修复闭环：查询最新线上版本号及过去7天崩溃率；修复用户指定版本的Top崩溃；未指定版本时自动选择已上架最新版本；完成本地定位、隔离分支、验证、GitLab Merge Request 和飞书通知。触发词：崩溃率、线上bug、线上崩溃、AGC 崩溃、华为崩溃、修复指定版本崩溃、修改鸿蒙端线上bug。Use when user asks about HarmonyOS production crash rates or fixing Huawei AGC crashes.
---

# 华为线上崩溃全自动修复

用户说“帮我修改鸿蒙端的线上 bug”等触发词后，立即执行下面流程。AGC 自动登录失败或要求 MFA/验证码时，脚本自动打开可视化登录窗口；此时只要求用户在窗口内完成平台校验。除非无法确定根因或验证失败，否则不要要求用户参与其他中间步骤。

账号加入了多个团队。登录成功后，抓取脚本必须先进入团队「光合新知（北京）科技有限公司」，再打开应用「洋葱学园鸿蒙版」，然后才抓取崩溃并继续后续修复。禁止停留在上次访问的团队，也禁止在完成这次切换之前把项目深链接当作已经进入该应用。

## 所有执行结果必须通知飞书

本 skill 用于自动化执行，使用者只从飞书消息获取结果。因此**每次执行的最终结果都必须发送飞书**，不得只在对话或终端输出后结束。约定完成指：崩溃率查询成功并已发 `FEISHU_CRASH_WEBHOOK`、已创建必要 MR、确认过去 7 天无崩溃并已通知、确认 develop 已包含修复并已通知，或 Top 5 全部已处理/跳过并已发汇总。

飞书只在整次任务结束时发送一条。中间失败、自动重试、构建失败后继续诊断，以及系统问题或第三方 HAR 跳过后继续下一名，都不发飞书。

任务结束时必须有一条结果通知：崩溃率查询成功、已创建必要 MR、过去 7 天无崩溃、develop 已包含修复、Top 5 汇总、映射缺失、链式 HAR、同模块未合并 MR、交付部分失败，或确认不再继续后的一条中断通知。

- 已有专用通知的路径不要重复发送：`notify_crash_workflow.sh`、`notify_chain_har.sh`、`notify_all_processed.sh`，以及交付脚本在部分失败时发出的 webhook。系统问题和第三方 HAR 跳过只写 skip marker，不发这条 webhook；摘要会附在最终那一条消息里。
- 只有确定不再重试、也不再处理下一条时，才执行：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/notify_skill_blocked.sh \
  --reason "<可执行的具体原因，禁止只写失败/中断>" \
  --stage "<当前步骤，如 prepare / 根因分析 / AGC登录 / 验证>" \
  --context "<CONTEXT_FILE，若尚不存在可省略>"
```

`--reason` 必须写清发生了什么、卡在哪一步、下一步需要谁做什么。脚本非零退出本身不发飞书。还会重试或继续下一条时，不要调用通知，也不要检查通知标记。通知本身失败时按飞书重试规则处理，禁止用 `|| true` 吞掉 Agent 主动发起的最终通知。

结束任务前必须检查终端是否出现对应标记：`FEISHU_CRASH_NOTIFICATION=sent`、`FEISHU_NO_CRASH_NOTIFICATION=sent`、`FEISHU_ALL_PROCESSED_NOTIFICATION=sent`、`FEISHU_WORKFLOW_NOTIFICATION=sent`、`FEISHU_BLOCKED_NOTIFICATION=sent`，或交付脚本的 `DONE`。没有标记就不得结束；应补上这一条最终通知。Webhook 重试耗尽属于执行失败，保留非零退出和本地状态，不得宣称已通知。

## 意图路由

### 1. 查询最新版本崩溃率

当用户询问“当前最新版本的崩溃率”“最新线上版本稳定性”等信息时：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/query_latest_crash_rate.sh
```

- 只执行只读查询，不创建分支、不修改代码、不创建 MR。
- 使用官方 Publishing API 确定已上架最新商用版本。
- 读取 AGC 控制台在过去 7 天展示的“崩溃率”原始指标。
- 向用户回答版本号、崩溃率和统计时间范围。
- 查询成功后，将版本号、统计范围和崩溃率发送到 `FEISHU_CRASH_WEBHOOK`。该通知不得使用 `FEISHU_WEBHOOK_URL`。
- 查询失败（含 AGC 登录超时、无法证明线上版本）时，由脚本向 `FEISHU_WEBHOOK_URL` 发送中断原因，不得只在对话里结束。
- 飞书崩溃率通知固定使用“洋葱学园-鸿蒙端线上崩溃率统计”模板，依次展示版本号、构建值、崩溃率和统计范围。

### 2. 修复指定版本的线上崩溃

当用户明确提供版本号时，必须原样传入：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/prepare_crash_fix.sh \
  --version "<用户指定版本>"
```

禁止自动改成最新版本。若该版本不存在，发送中断通知；若过去 7 天没有崩溃问题，必须确认脚本输出 `FEISHU_NO_CRASH_NOTIFICATION=sent` 后再报告，不创建空 MR。

### 3. 自动修复最新版本的线上崩溃

当用户要求修复线上崩溃但未指定版本时：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/prepare_crash_fix.sh
```

脚本先通过官方 Publishing API 获取已上架最新商用版本，再抓取该版本过去 7 天的 Top 5 崩溃问题，并按排名选择首个未完成交付的问题。

## 修复固定策略

- 登录成功后先切换团队再进入应用：默认团队为「光合新知（北京）科技有限公司」，默认应用为「洋葱学园鸿蒙版」。脚本打开右上角账号菜单完成切换，再到「我的项目」按应用名进入；只有按名称进入失败时，才回退到已固化的项目地址。可用 `AGC_TEAM_NAME`、`AGC_APP_NAME` 覆盖。切换或查找失败时停止抓取，不得使用切换前页面上的崩溃数据。
- AGC 项目地址已固化在抓取脚本中，仅作为进入目标应用失败后的回退地址。
- 崩溃列表与堆栈必须由 Playwright 在本次任务中实时打开 AGC 页面获取。抓取器应动态分析本次页面的 XHR/fetch 响应结构；接口未直接暴露堆栈时，再分析当前详情页 DOM 与内嵌页面数据。
- 每次抓取必须生成唯一 `runId` 和独立报告文件，禁用浏览器 HTTP 缓存，并在开始前删除同路径旧报告。登录 Profile 只允许复用认证会话，不得把其中的网页缓存、旧 `/tmp` 报告、历史 debug JSON 或上次任务的 context 当作崩溃分析证据。
- 报告必须包含本次 `fetchedAt`、`runStartedAt`、`runId`、`captureMode=live-playwright` 和真实执行成功的 `browserCacheDisabled=true`；`prepare_crash_fix.sh` 必须调用 `validate_crash_report.mjs` 强制校验，任一字段缺失、时间早于当前任务或版本不匹配时删除报告并停止，禁止回退读取旧文件。
- 堆栈必须标记 `stackSource`，仅接受 `live-network-response` 或 `live-page-dom`。实时页面未暴露完整堆栈时停止，不得使用历史同标题堆栈补齐。
- 查询范围：过去 7 天。
- 未指定版本时，通过官方 AGC Publishing API 查询已上架最新商用版本；无法证明版本时必须失败，禁止猜测。
- 线上崩溃的代码、配置和依赖分析基线必须是主工程 `TAG_V<线上版本>`。该 tag 不存在时立即停止；禁止使用当前工作区、`origin/develop`、构建缓存或 `oh_modules` 中的版本代替线上源码。
- 修复基线仍为最新 `origin/develop`：先在只读线上源码 worktree 定位线上根因和实际依赖，再对比 `origin/develop` 判断问题是否已修复，只有仍需处理时才在 develop 修复 worktree 修改代码。禁止直接从线上 tag 创建提交或 MR。
- 拉取 Top 5，默认处理 Top 1；问题、分支和本地状态的稳定 key 使用 `issueId + observedVersion`，不得包含会漂移的标题或堆栈。GitLab MR 查询必须遍历全部分页；相同问题存在 open MR 时视为“修复中”；存在 merged MR 且 MR 记录的线上版本与当前线上版本一致，或该 MR 的合并提交已进入 `origin/develop` 但尚未进入当前线上版本 tag 时，视为“已修复待发版”。以上情况均依次跳过并处理下一名。
- 新 MR 描述必须写入隐藏的 `AGC_CRASH_META`，包含 `issueId` 和 `observedVersion`。历史 MR 没有该元数据时，允许使用完整崩溃标题和影响版本进行兼容匹配。
- 当前线上版本升级后，旧版本的 merged MR 只有在其合并提交仍未进入当前线上版本 tag 时才能跳过；若修复已随当前线上版本发布，则必须重新分析该问题，禁止永久跳过。
- GitLab 共享状态是完成状态的唯一权威来源；本机 `agc-processed/<issueHash>.mr-url` 或 `.json` 仅在没有执行 GitLab 查询的兼容流程中使用，禁止覆盖 GitLab 返回的 `unprocessed`/closed 状态。`agc-skipped/<skipKey>.json` 只记录同一线上版本中已跳过的第三方 HAR 无法规避问题或 HarmonyOS 系统问题，用于继续检查下一名，不得将其表述为已修复。部分失败记录不得视为完成，继续按原阻断规则等待人工处理。
- GitLab 共享状态查询失败时停止执行并发送飞书中断通知，禁止在无法确认是否已处理的情况下创建重复分支或 MR。
- 第三方 HAR 无法规避或调用栈可证明为 HarmonyOS 系统问题时，只写入版本级 skip marker，不单独发飞书，然后重新执行同一版本的 `prepare_crash_fix.sh` 继续下一名；不得因为单个问题不可修而终止整个 Top 5 检查。跳过摘要由最终那一条飞书带上。
- 若 Top 5 全部处于“修复中”“已修复待发版”、已通知跳过或存在本地完成 marker，必须通过 `FEISHU_WEBHOOK_URL` 发送一条汇总消息后停止，不创建新的分支、worktree 或 MR。消息使用飞书卡片 JSON 2.0 原生 `table` 组件（禁止 Markdown `|` 表格，`lark_md` 不支持渲染）；先解释本次不再修复的原因，再附上 Top 5 表格。表格固定包含“排名、崩溃摘要、次数、状态”，状态须说明“修复中”“已修复待发版”“已处理”或具体跳过原因，并尽可能附上对应 MR 链接。
- 每个崩溃单独分支和 MR，目标分支固定为 `develop`。
- 使用独立 Git worktree，禁止覆盖用户当前工作区，禁止 `git reset` 或 `git clean` 主检出。创建本次修复 worktree 前，若同一崩溃的 skill 分支尚未推送到远端，`prepare_crash_fix.sh` / `prepare_har_fix.sh` 会强制删除这次的 skill worktree 和本地分支，未提交改动一并丢弃。远端已有该分支时不删除，并停止。成功交付或完成系统/第三方问题 skip 后，必须调用 `cleanup_crash_worktrees.mjs`：仅删除干净的 Skill worktree，并仅在分支已推送或与目标分支相同时删除本地分支。
- 只允许修改包名以 `@yangcong/` 开头的 HAR 源码；其他 HAR 均视为第三方依赖，禁止克隆、修改或创建 HAR MR。
- 没有完整堆栈、无法定位根因或验证失败时禁止提交 MR。

## 执行流程

### 1. 准备报告和隔离分支

根据上面的意图路由执行对应 `prepare_crash_fix.sh` 命令。若输出 `NO_UNPROCESSED_ISSUE=true`：

- 同时输出 `ALL_TOP_5_PROCESSED` 时，脚本必须已经输出 `FEISHU_ALL_PROCESSED_NOTIFICATION=sent`，并通过 `notify_all_processed.sh` 发送原因说明和 Top 5 汇总表；若通知失败则重试通知，不得静默跳过。确认发送成功后向用户报告并停止。
- 输出 `NO_CRASH_ISSUES=true` 时，说明过去 7 天没有崩溃问题；必须同时确认 `FEISHU_NO_CRASH_NOTIFICATION=sent`，再向用户报告并停止。
- 校验失败、缺 tag、堆栈缺失或 GitLab 查询失败时，脚本不会自动发飞书。若还会重试则继续；确定不再继续时，补一条 `notify_skill_blocked.sh` 后再停止。
- 两种情况都禁止读取旧 context 或继续创建分支、worktree 和 MR。

否则读取输出的 `CONTEXT_FILE`、`REPORT_FILE`、`ONLINE_SOURCE_PATH`、`WORKTREE_PATH` 和 `ISSUE_RANK`。`ONLINE_SOURCE_PATH` 必须是 detached 在 `TAG_V<线上版本>` 的只读源码 worktree，`WORKTREE_PATH` 必须基于最新 `origin/develop`；`REPORT_FILE` 的目标问题及 `CONTEXT_FILE` 必须包含可直接打开的 `agcDetailUrl`。

脚本已通过 `validate_crash_report.mjs` 校验 `REPORT_FILE.source`：`runId` 非空、`captureMode` 为 `live-playwright`、浏览器禁用缓存真实成功、请求版本匹配，且 `runStartedAt`/`fetchedAt` 属于本次命令执行时间。校验失败时必须删除该报告并停止，禁止尝试 `/tmp/agc_top_issues.json`、`.cache` 或其他历史报告。

### 2. 分析和修复首个未处理的 Top 问题

- 读取 `CONTEXT_FILE.issueRank` 确认实际排名，再使用 `REPORT_FILE` 中对应问题的 `stack` 为主证据定位代码；禁止固定读取 `issues[0]`。
- 首轮代码、配置、依赖声明和调用链检索必须在 `ONLINE_SOURCE_PATH` 进行，以还原崩溃版本；不得用 `WORKTREE_PATH` 的内容描述线上状态。
- 在线上根因明确后，再在 `WORKTREE_PATH` 检索对应代码并与线上 tag 对比：若 develop 已修复，证明修复提交与版本关系后，执行 `notify_crash_workflow.sh --type already-fixed`，在 `--reason` 中写明修复提交及其尚未进入线上 tag 的证据，在 `--solution` 中写明等待发版或版本观察建议；确认 `FEISHU_WORKFLOW_NOTIFICATION=sent` 后停止，不得只在对话中报告。若仍存在，再做最小修复。
- 检索适用的 `~/.cursor/skills/hm-yc-*` 时使用主仓库 Skill，但业务证据必须分别标注来自线上 tag 还是当前 develop。
- 根据堆栈、`oh-package.json5` 和实际源码判断问题属于主工程、本地模块还是外部 HAR，并确认 HAR 的真实包名。只有 `@yangcong/` 包允许从 `har-repositories.json` 解析并修改源码，禁止猜测 GitLab 地址。
- 禁止仅凭崩溃标题猜测修复。
- 禁止顺手重构、升级依赖或修改无关格式。
- 修复后执行 DevEco Studio 的 `assembleHap` Debug 构建；失败则继续诊断和修复，不得跳过。

### 2.1 单 HAR 跨仓修复

仅当根因要求修改一个外部 HAR 时执行：

1. 使用 `scripts/har_registry.mjs resolve` 确认 HAR 映射；未映射时通过 `notify_crash_workflow.sh --type mapping-missing` 通知飞书，不修改代码。
2. 使用 `ONLINE_SOURCE_PATH` 扫描线上 tag 的全部 `oh-package.json5`，确定线上崩溃版本实际使用的 HAR；再使用 `WORKTREE_PATH` 扫描当前 develop 依赖，并核对 HAR 目标分支。`prepare_har_fix.sh` 必须输出 `ONLINE_HAR_VERSION` 和 `CURRENT_DEVELOP_HAR_VERSION`，二者不得由 `oh_modules`、lock 缓存或 HAR 本地仓库推断。若新版 HAR 已包含修复，只修改主工程依赖或适配代码，不创建重复 HAR MR；无法证明版本关系时调用 `notify_skill_blocked.sh` 后停止。
3. 执行 `scripts/prepare_har_fix.sh --repo-key "<key>" --module-scope "<HAR path>" --app-module-scope "<App path>"`。HAR 本地路径必须按主工程根目录配置为同级相对路径（如 `../NetWork`）；目录不存在时自动从 `gitUrl` 克隆到该位置。已有仓库必须先检查工作区，存在 staged、unstaged 或 untracked 文件时立即停止（脚本会发飞书中断通知），并在当前 Cursor 对话中列出仓库路径、阻断原因和未提交文件，禁止清理或覆盖。工作区干净后必须 fetch 远端目标主分支，并从最新 `origin/<targetBranch>` 创建修复分支和 worktree。脚本还会同时检查 HAR 和主工程同模块未合并 MR；存在冲突时自动通知飞书并停止。其他模块的 MR 不阻断。
4. 在 HAR worktree 做最小修复，并按下列规则更新版本和文档：
   - Skill 只生成正式版。普通 Bug/功能修改：`x.y.z → x.(y+1).0`，例如 `2.4.5`、`2.4.0` 都生成 `2.5.0`。
   - 对外 API 或大版本变化：`x.y.z → (x+1).0.0`。
   - 执行 `scripts/har_version.mjs apply` 更新版本并写入 context。
   - 必须更新 CHANGELOG，格式严格沿用仓库现有写法。
   - 无对外 API 变化时 README 只更新版本号；有公共导出、类型或方法签名变化时同步更新 API 与示例。无法判断 API 影响时调用 `notify_skill_blocked.sh` 后停止，不自行选择版本级别。
5. 使用 `scripts/har_version.mjs update-app-dependencies` 动态扫描当前主工程 worktree 中全部 `oh-package.json5`，更新该 HAR 的全部有效依赖声明，包括根 `oh-package.json5` 的 `overrides`、直接依赖及相关模块声明；禁止维护固定依赖文件清单，扫描不到依赖时调用 `notify_skill_blocked.sh` 后停止。不得提交 lock、缓存、本地绝对路径或构建产物。
6. 执行 `scripts/verify_har_integration.sh`。它必须完成 HAR 构建、产物 checksum、清理依赖缓存、临时本地 HAR 注入、实际解析路径确认和主工程 Debug HAP 构建，并恢复临时依赖。HAR 与主工程必须全部通过。

若一次修复必须同时修改两个及以上相互依赖的 HAR，视为链式 HAR：使用 `scripts/notify_chain_har.sh` 将涉及仓库、原因分析和建议修改顺序发送飞书，然后停止；不得修改代码或创建 MR。调用栈经过多个 HAR、但实际只需修改一个 HAR 时继续正常修复。

### 2.2 第三方 HAR 规避

当根因位于包名不以 `@yangcong/` 开头的 HAR 时：

1. 禁止修改第三方 HAR 源码、创建其分支或 MR。先在主工程或直接调用该 HAR 的宿主模块寻找可验证的规避方案，例如调用前参数校验、空值与边界保护、生命周期/并发状态约束、失败降级，或在确认兼容后调整主工程依赖版本。
2. 规避必须针对堆栈证明的触发条件，禁止用全局捕获异常、静默吞错或无依据关闭功能掩盖问题。只修改主工程并通过 Debug HAP 构建和对应场景验证后，按单主工程流程创建 MR。
3. 若主工程/宿主工程无法安全规避、第三方修复不可验证或必须修改第三方源码，停止当前问题的修改和交付，执行：

```bash
scripts/notify_crash_workflow.sh \
  --type external-har \
  --context "<CONTEXT_FILE>" \
  --reason "<第三方包名、根因、触发条件及无法在宿主侧规避的原因>" \
  --solution "<建议升级/替换版本、向维护方反馈、临时降级策略及验证思路>"
```

脚本必须输出 `SKIP_RECORDED=true` 并在 `agc-skipped` 写入当前 `issueId + observedVersion` 的 skip marker，且不得出现 `FEISHU_WORKFLOW_NOTIFICATION=sent`。不得创建 MR、不得写入 `agc-processed` 完成 marker。随后使用 `CONTEXT_FILE.version` 原样重新执行 `prepare_crash_fix.sh --version "<version>"`，从 Top 5 中选择下一名。调用栈同时经过 `@yangcong/` HAR 与第三方 HAR 时，以实际需要修改的源码为准；只需修改一个 `@yangcong/` HAR 时继续自动修复，必须修改第三方 HAR 时执行本节。

### 2.3 HarmonyOS 系统问题跳过

当 AGC 标记 `faultDemarcation=SYSTEM`，且完整异常线程均为 `/system/`、系统 NAPI 或系统 WebView 代码，没有主工程、`@yangcong/` HAR 或可验证的应用触发栈帧时：

1. 禁止修改应用代码猜测性规避，执行 `notify_crash_workflow.sh --type system-issue`，在 `--reason` 中写明系统模块、异常类型及“完整调用栈无应用帧”的证据，在 `--solution` 中给出向华为反馈和版本观察建议。
2. 必须确认 `SKIP_RECORDED=true`，且没有 `FEISHU_WORKFLOW_NOTIFICATION=sent`。该记录只代表“已跳过”，不得宣称已修复，也不要为此单独发飞书。
3. 使用当前 `CONTEXT_FILE.version` 原样重新执行 `prepare_crash_fix.sh --version "<version>"`，继续处理下一名，直到选出可修问题或 Top 5 全部处理/跳过。

若系统调用栈中存在主工程或可定位的应用触发帧，不得直接跳过；先验证是否能在应用生命周期、参数或并发状态上安全规避。

### 3. 生成 MR 描述

将 MR 描述写入 `/tmp/agc_mr_description.md`，必须包含：

- AGC 问题标题、影响版本、崩溃次数和关键堆栈
- 根因
- 修复内容
- 风险评估
- 实际执行的验证命令和结果

交付脚本会自动在 MR 描述末尾追加隐藏的 `AGC_CRASH_META`，禁止手工删除或修改；该元数据用于团队成员下次执行时识别 open/merged MR，避免未发版期间重复修复。

### 4. 提交、推送、创建 MR 并通知飞书

仅修改主工程且验证完成后执行：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/deliver_crash_fix.sh \
  /tmp/agc_crash_fix_context.json \
  /tmp/agc_mr_description.md
```

交付脚本默认执行 DevEco Studio 自带的 `hvigorw assembleHap -p product=default -p buildMode=debug --no-daemon`。只有默认路径不可用时才允许通过 `AGC_VERIFY_COMMAND` 覆盖。

该脚本必须成功输出 `MR_URL` 和 `DONE`；否则继续排查失败原因，不得宣称任务完成。单仓 commit、push、MR 创建或成功通知任一步失败时，必须写 `agc-attempts/<issueHash>.partial.json`，记录远端分支、提交和已创建 MR，禁止留下无状态的远端分支。

单仓交付只允许暂存实际源码改动；必须拒绝 `local.properties`、`oh-package-lock.json5`、`oh_modules`、`build`、`.hvigor`、HAP/HAR 产物和敏感文件，禁止直接使用无过滤的 `git add -A`。

飞书消息必须同时包含 MR 链接和“打开 AGC 崩溃详情”按钮。`feishu_webhook_post.sh` 会自动识别并移除正文中的 `AGC崩溃详情: <URL>` 或 `AGC崩溃详情：<URL>` 行，改用交互卡片按钮承载链接，禁止在最终消息正文中展示完整 AGC URL。

单 HAR + 主工程验证完成后，为两个仓库分别生成 MR 描述，然后执行：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/deliver_cross_repo_fix.sh \
  --context /tmp/agc_crash_fix_context.json \
  --har-description /tmp/agc_har_mr_description.md \
  --app-description /tmp/agc_app_mr_description.md
```

- 交付顺序固定为 HAR MR → 主工程 MR；主工程 MR 必须注明依赖 HAR MR 和目标正式版本。
- Skill 的职责到创建 MR 和飞书通知为止；HAR 审核、人工构建发布及后续合并由人工或其他 Skill 接管。
- 任一 MR 创建失败时不得回滚、删除成功 MR或自行重试；发送飞书说明成功 MR、失败阶段、错误、分支和人工建议，不写完成 marker。
- 部分失败只写 `agc-attempts/<issueHash>.partial.json` 非完成状态；下次执行重新抓取分析后，再次发送成功 MR 和失败阶段并停止，等待人工处理。
- 若没有部分失败记录、但同模块仍存在未合并 MR，则按 MR 阻断规则通知并停止。
- 只有所有必要 MR 均成功创建后才写多 MR processed marker。链式 HAR、映射缺失、MR 阻断、验证失败和部分失败均不得标记完成。
- 所有飞书 Webhook 默认重试 3 次；重试耗尽必须以失败退出并保留本地状态，禁止使用 `|| true` 静默吞掉通知失败。

## 凭证

脚本自动读取 `~/.config/ycmath-harmony/huawei-crash.env`。`FEISHU_WEBHOOK_URL` 用于 MR 通知、流程暂停/跳过通知和执行中断通知；`FEISHU_CRASH_WEBHOOK` 只用于崩溃率查询成功通知。该文件必须保持 `600` 权限且位于仓库外；环境变量和 macOS Keychain 仍作为兼容方式。禁止把账号、密码、Token、Webhook 或 Playwright 登录会话写入仓库。

## 失败边界

- 网络、浏览器路径、依赖解析等技术故障：自动诊断并重试。
- AGC 自动登录失败或要求 MFA/验证码：自动打开可视化登录窗口，等待用户完成校验，保存会话后自动重试原任务；不得要求用户另行执行登录命令。
- 登录后无法进入团队「光合新知（北京）科技有限公司」，或进入该团队后找不到应用「洋葱学园鸿蒙版」：停止抓取。确定不再继续时，通过 `notify_skill_blocked.sh` 发送一条原因后再停止。
- 用户关闭登录窗口、10 分钟内未完成校验，或交互登录后仍未认证：通过 `notify_skill_blocked.sh` 发送原因后，明确报告该唯一阻断。
- 第三方 HAR 无法规避或纯 HarmonyOS 系统问题：写版本级 skip marker 后继续 Top 5 下一名，不单独发飞书。
- HAR 映射缺失、链式 HAR、同模块未合并 MR 或部分 MR 失败：通过 `FEISHU_WEBHOOK_URL` 通知原因、AGC 链接和人工建议后停止，不创建不符合边界的 MR。联合构建失败先继续诊断，只有确定修不好时才发这一条中断通知。
- 堆栈不足、根因不确定、测试失败、缺线上 tag、报告校验失败、GitLab 状态未知、用户 HAR 仓库不干净或其他无法继续的原因：不创建 MR。确定不再继续时，通过 `notify_skill_blocked.sh` 发送一条原因后再停止。
- 技术故障先自动重试。重试耗尽并决定停止后，再发送这一条中断 webhook，禁止只在对话里结束。

## Multica 任务收尾

本 skill 在 Multica 中执行（含自动化任务创建的 issue）时：

- 任务执行结束后，**必须**把当前 Multica issue 状态设为 `done`（已完成泳道），**禁止**停留在 `in_review`（审核中）。
- 无论结果是查询成功、已创建 MR、Top5 全部已处理/跳过、或因边界条件正常停止并完成报告，收尾时都执行：

```bash
multica issue status <当前issue-id> done
```

- 仅当任务被明确阻断、需人工介入且未完成 skill 约定产出时，才可使用 `blocked`；不要使用 `in_review`。
- GitLab MR 的代码审核与合并仍由人工处理；这不影响 Multica issue 收尾为 `done`。
