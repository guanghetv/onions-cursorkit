---
name: hm-harmony-perf-memory-scan
description: >-
  静态扫描鸿蒙主工程 develop 与自研 SDK main/master 的性能、资源未释放和内存泄漏问题，高置信项在隔离 worktree 中最小修复后按仓推送分支、创建 GitLab MR，并通过飞书机器人通知结果。Use when the user asks for HarmonyOS performance scan, memory leak scan, resource leak, time complexity, SDK/HAR perf audit, or 性能扫描/内存泄漏扫描.
---

# 鸿蒙性能与内存扫描

用户要求性能扫描、内存泄漏扫描、资源未释放检查、时间复杂度审查或扫描自研 SDK/HAR 时，立即按本流程执行。不改用户当前工作区。不合并 MR、不发 HAR。默认不扫 `demo`。

脚本根目录记为 `SKILL_DIR`（本 Skill 所在目录）。GitLab 主域：`https://gitlab.yc345.tv`。鉴权使用 `glab` 登录态或 `GITLAB_TOKEN` / Keychain `YCMathHarmony GitLab Token`。

## 强制约束

1. 主工程基线是 `origin/develop`；SDK 基线是远端已有的 `main`，否则 `master`。禁止用当前脏工作区或 `oh_modules` 代替源码。
2. 脚本启发式命中只是线索。必须读上下文后才改代码。只自动修高置信、局部可证明的问题（配对释放、生命周期注销等）。架构级复杂度写入 MR 描述，不猜着重构。
3. 最小改动。禁止顺手格式化或改无关文件。SDK 一旦有代码修复，必须按正式版同步升版本，这不是顺手升级。
4. 只提交真实代码修复和与之配套的版本号、CHANGELOG、README 当前版本声明、仓内依赖与主工程依赖声明。报告只写在 MR 描述和飞书里，不把报告文件提交进业务仓。
5. 无代码修复则不给该 SDK 升版、不创建空 MR。该仓发现列入飞书「待人工」。主工程没有代码修复、但要跟上已升版 SDK 时，仍提交依赖对齐并创建 app MR。
6. 已有标题或源分支前缀 `perf-scan/` 的 **open MR** 视为进行中，该仓跳过。
7. 任何无法按约定继续的原因，必须先发飞书再停止。通知失败禁止 `|| true` 吞掉。

详细规则见 [references/scan-rules.md](references/scan-rules.md)。仓映射见 [references/repo-map.json](references/repo-map.json)。

## 流程

### 1. 准备隔离 worktree

```bash
"${SKILL_DIR}/scripts/prepare_scan_worktrees.sh" \
  --workspace "<当前工程根目录>" \
  --out /tmp/perf-memory-scan-context.json
```

成功后读取 `CONTEXT_FILE`（JSON）。每个条目含 `key`、`kind`（`app`/`sdk`）、`projectPath`、`targetBranch`、`worktree`、`repo`、`baselineSha`。某个 SDK 克隆失败或缓存仓不干净时该条 `status=skipped`，不得对该仓 `reset --hard`。

若准备阶段整体失败（主工程无 `develop`、鉴权缺失等），执行：

```bash
"${SKILL_DIR}/scripts/feishu_notify.sh" --blocked \
  --stage "prepare" \
  --reason "<发生了什么、卡在哪、下一步谁做什么>"
```

确认输出含 `FEISHU_PERF_MEMORY_SCAN_NOTIFICATION=sent` 后停止。

### 2. 启发式扫描

对 `status=ready` 的每个 `worktree`：

```bash
python3 "${SKILL_DIR}/scripts/scan_heuristics.py" "<worktree>" \
  --out "/tmp/perf-memory-scan-<key>.json"
```

扫描 `.ets/.ts/.js/.cpp/.c/.h`，忽略测试、mock、`oh_modules`、`node_modules`、`build`。类别：

- 资源未释放：`setInterval`/`setTimeout`、Animator、PixelMap、播放器、Native create/destroy 不成对
- 内存泄漏：`.on` 无 `.off`、匿名回调无法 off、闭包持有组件
- 时间/UI 复杂度：深层嵌套循环、`build()` 内重计算/`JSON.parse`、大数据量 `ForEach`

### 3. 复核与修复

在对应 `worktree` 内阅读线索与源码。只改高置信问题。改完后在该 worktree 确认 `git diff` 仅含相关修复。

跳过（不改代码）的情况写入该仓「待人工」列表：误报、需要架构改写、证据不足。

修复前先查 open MR：

```bash
"${SKILL_DIR}/scripts/gitlab_list_open_perf_mr.sh" --repo "<worktree 或 cache repo>"
```

输出 `SKIP_OPEN_MR=true` 时该仓跳过，记录已有 MR URL。

### 4. 提交、推送、创建 MR

先交付有代码修复的 SDK，最后交付主工程。SDK 没有代码改动时不交付。主工程没有代码改动、但 context 里已有 `versionBumps` 时，仍交付依赖对齐。

```bash
"${SKILL_DIR}/scripts/deliver_perf_scan.sh" \
  --context /tmp/perf-memory-scan-context.json \
  --key "<repo-key>" \
  --findings "/tmp/perf-memory-scan-<key>.json" \
  --fixed-notes "<已修条目要点，可多行>" \
  --manual-notes "<待人工条目，可空>"
```

SDK 有代码改动时，`deliver_perf_scan.sh` 在提交前执行 `scripts/bump_formal_versions.mjs bump`：

- 正式版：`x.y.z` → `x.(y+1).0`（第二位 +1，第三位归 0）。不升 major。
- 同仓包名以 `@yangcong/` 开头的 HAR 一起升到同一版本（取当前最高版本再升）。只改了一个 module，其余 module 也升。
- 同步：各 module `oh-package.json5` 的 `version`、这些 module 互相引用的依赖版本、已有 `CHANGELOG.md`、module 与仓根 `README.md` 里声明当前版本的那一行。
- README 保持原写法，只替换与该 module 旧版本一致的声明：`最新版本：x.y.z`、`当前版本：x.y.z`、`当前版本：tag_x.y.z`、开头单独的 `# x.y.z`、顶部 `RELEASE:x.y.z`。正文里的历史版本号不整篇替换。没有 README 或没有这类声明时不新建文件。
- 不改 `demo` / `ademo` / `entry`、非 `@yangcong/` 包、`oh-package-lock.json5`、主工程自身的 `version`。

升版结果写入 context 的 `versionBumps`。交付主工程时脚本执行 `apply-app`，把这些包在主工程全部 `oh-package.json5` 的 `dependencies` / `overrides` / 模块依赖里改成新版本。`file:` / `http` / `git` 依赖不替换。

脚本其余行为：

- 源分支：`perf-scan/YYYYMMDD-<repo-key>`
- 目标分支：context 中的 `targetBranch`
- 提交：`fix(<范围>): 修复扫描发现的性能/泄漏问题`
- MR 标题：`fix(perf-scan): <仓名> 高置信性能与泄漏修复`
- 优先 `glab mr create`，否则 GitLab API
- 打印 `MR_URL=...`

禁止在用户工作区 checkout 这些分支。

### 5. 飞书通知

全部仓处理完后发一条汇总（必须执行，不得只在对话结束）：

```bash
"${SKILL_DIR}/scripts/feishu_notify.sh" --summary-file /tmp/perf-memory-scan-summary.json
```

`summary` JSON 由 Agent 根据各仓结果写出，字段：

- `mrs`: `[{ "key", "mrUrl", "fixedCount" }]`
- `manual`: `[{ "key", "count", "note" }]`
- `skipped`: `[{ "key", "reason", "mrUrl?" }]`
- `blocked` 可省略（中断走 `--blocked`）

无任何 MR 且无待人工时，通知「本次未发现可交付问题」。

中断（推送失败、创建 MR 失败等）：

```bash
"${SKILL_DIR}/scripts/feishu_notify.sh" --blocked \
  --stage "<当前步骤>" \
  --reason "<可执行的具体原因>"
```

Webhook 必须本机注入：环境变量 `FEISHU_PERF_MEMORY_SCAN_WEBHOOK`，或 `~/.config/ycmath-harmony/perf-memory-scan.env`（可用 `PERF_MEMORY_SCAN_CONFIG` 换路径）。禁止把 Webhook 写入仓库。

停止前检查终端是否出现 `FEISHU_PERF_MEMORY_SCAN_NOTIFICATION=sent`。没有就补发。

## 明确不做

- 不扫描 `harmony/publish_demo`，除非用户点名
- 不跑 DevEco 全量构建作为默认门槛
- 不修改第三方 HAR（非 `references/repo-map.json` 中的仓）
