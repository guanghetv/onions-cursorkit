---
name: hm-iteration-harmony-bug-fix
description: >-
  处理飞书项目迭代视图中的鸿蒙测试 BUG：筛选待修复、修复中和重新打开的问题，校验标题与端分类，避免重复修复，在关联需求分支上完成主工程或 @yangcong HAR 跨仓修复、验证、GitLab MR、状态流转和飞书通知。Use when the user asks to fix iteration bugs, test bugs, sprint bugs, or HarmonyOS bugs from the configured Feishu Project view.
---

# 迭代鸿蒙 BUG 修复

用户要求修复迭代内测试 BUG 时，按本流程一次处理视图中第一个可交付问题。除登录授权、根因不确定、关联需求分支缺失或验证失败外，不要求用户参与中间步骤。

## 固定范围

- 视图：[迭代 BUG 视图](https://project.feishu.cn/ycapp/issueView/UMuTxtRVR?scope=workspaces&node=1491290)
- 候选状态：`待修复`、`修复中`、`重新打开`
- 鸿蒙标题：去除前导空白后以 `【H】` 开头
- 鸿蒙端分类：选项显示值严格为 `鸿蒙HarmonyOS`
- 每次只处理视图顺序中的第一个未处理问题。
- 只创建 MR，不合并 MR、不发布 HAR。

## 前置检查

1. 执行 `command -v meegle`。不存在时停止并提示安装官方 CLI：

   ```bash
   npm install -g @lark-project/meegle
   ```

2. 执行 `meegle auth status`。未授权时使用 `meegle auth login --device-code`，等待用户完成一次授权后继续。
3. Webhook 从 `~/.config/ycmath-harmony/iteration-bug-fix.env` 的 `FEISHU_ITERATION_BUG_WEBHOOK` 读取。禁止把 Webhook、Token 或登录信息写入仓库。
4. GitLab 使用 `glab` 登录态，或 `GITLAB_TOKEN` / macOS Keychain `YCMathHarmony GitLab Token`。

## 1. 获取并选择 BUG

```bash
node ~/.cursor/skills/hm-iteration-harmony-bug-fix/scripts/meegle_bug_workflow.mjs fetch \
  --url "https://project.feishu.cn/ycapp/issueView/UMuTxtRVR?scope=workspaces&node=1491290" \
  --out /tmp/iteration_harmony_bug.json
```

脚本通过 `meegle url decode` 和 `meegle view get` 获取实时数据，并保留视图顺序。禁止读取旧报告或根据 URL 路径猜测项目、视图 ID。

对候选逐个检查：

- 标题和端分类都符合：进入重复修复检查。
- 只有一个符合：执行 `notify_iteration_bug.mjs --type field-mismatch`，通知中分别展示标题判断和端分类，然后跳过该问题。
- 两者都不符合：不是鸿蒙问题，静默跳过。

若没有可处理问题，向用户报告后停止，不创建分支或 MR。

## 2. 禁止重复修复

先恢复同一 BUG 的跨会话部分交付状态：

```bash
node ~/.cursor/skills/hm-iteration-harmony-bug-fix/scripts/gitlab_bug_state.mjs restore-partial \
  --context /tmp/iteration_harmony_bug.json
```

若输出 `restored=true`，复用已验证的 worktree、提交和 MR 状态，只继续未完成的推送、MR、状态流转或通知；禁止重新准备分支和重复修复。

对主工程及已确定需要修改的 HAR 执行：

```bash
node ~/.cursor/skills/hm-iteration-harmony-bug-fix/scripts/gitlab_bug_state.mjs check \
  --project "<GitLab project path>" \
  --bug-id "<BUG ID>" \
  --target "<关联需求分支>" \
  --repo "<本地仓库>"
```

- open MR：视为修复中，通知已有 MR 后停止。
- merged MR 的提交已进入目标分支：视为已修复，禁止再次修改；将 BUG 流转为 `已修复` 并通知。
- GitLab 查询失败：停止，禁止在共享状态不明时创建重复 MR。
- 没有 MR 也必须在目标分支复现或通过代码、测试、构建产物证明问题仍存在。已无法复现且代码路径已修复时，不创建 MR，通知“已修复/无需重复修复”。
- 无法证明问题是否存在时中断，不得猜测性修改。

## 3. 解析关联需求分支

主工程和 HAR 都必须目标到 BUG 关联需求的开发分支：

1. 优先读取 BUG 的关联需求、分支字段和关联 MR。
2. 使用 `gitlab_bug_state.mjs resolve-branch` 从字段或 MR 中解析候选分支。
3. 必须用 `git ls-remote --heads origin "<分支>"` 证明远端分支存在。
4. 无法唯一解析时发送 `branch-missing` 通知并停止。禁止回退到 `develop`、`main` 或 `master`。

每个仓库使用隔离 worktree：

```bash
~/.cursor/skills/hm-iteration-harmony-bug-fix/scripts/prepare_bug_worktree.sh \
  --context /tmp/iteration_harmony_bug.json \
  --repo "<仓库根目录>" \
  --type app \
  --target "<关联需求分支>"
```

HAR 使用 `--type har --repo-key "<registry key>"`。分支固定为 `fix/<迭代>/<BUG-ID>-<摘要>`，基于最新 `origin/<关联需求分支>`。已有仓库不干净时停止，禁止清理或覆盖。

## 4. 状态与开始通知

在已证明问题未修复、目标分支明确且 worktree 准备完成后：

```bash
node ~/.cursor/skills/hm-iteration-harmony-bug-fix/scripts/meegle_bug_workflow.mjs transition \
  --context /tmp/iteration_harmony_bug.json \
  --to "修复中"
node ~/.cursor/skills/hm-iteration-harmony-bug-fix/scripts/notify_iteration_bug.mjs \
  --type started --context /tmp/iteration_harmony_bug.json
```

状态流转必须先实时查询可用 transition。找不到目标状态或存在必填字段时停止并通知，不得直接改状态字段。

## 5. 定位与修复

- 先读 BUG 描述、复现步骤、附件、关联需求和评论，再在关联需求分支复现。
- 读取 `hm-harmony-app-guide`，并按实际改动读取命中的 `hm-yc-*` Skill。
- 只做与 BUG 根因直接相关的最小修改，禁止顺手重构、升级无关依赖或格式化无关文件。
- 仅允许修改包名以 `@yangcong/` 开头且存在于 HAR registry 的内部 HAR。第三方 HAR 只能在主工程安全规避；无法规避时中断并通知。
- 一次问题必须修改两个及以上 HAR 时中断并通知，禁止自动交付链式 HAR。

### HAR 测试版本

确定 HAR 后执行：

```bash
node ~/.cursor/skills/hm-iteration-harmony-bug-fix/scripts/har_test_version.mjs apply \
  --context /tmp/iteration_harmony_bug.json \
  --package "<实际修改的 @yangcong 包名>" \
  --package-file "<HAR worktree/oh-package.json5>"
```

- `x.y.0 -> x.y.1`
- `x.y.n -> x.y.(n+1)`
- 新版本第三位必须非 0。
- 必须沿用仓库格式更新 CHANGELOG。
- 使用同一脚本的 `update-app-dependencies` 更新主工程所有有效依赖声明；禁止提交 lock、缓存、本地路径或构建产物。

## 6. 验证

仅主工程：

```bash
~/.cursor/skills/hm-iteration-harmony-bug-fix/scripts/verify_bug_fix.sh \
  --context /tmp/iteration_harmony_bug.json --mode app
```

HAR + 主工程：

```bash
~/.cursor/skills/hm-iteration-harmony-bug-fix/scripts/verify_bug_fix.sh \
  --context /tmp/iteration_harmony_bug.json --mode cross-repo
```

跨仓验证必须完成 HAR 构建、产物校验、临时本地 HAR 注入、实际解析路径确认和主工程 Debug HAP 构建，并恢复临时依赖。验证失败不得创建 MR。

## 7. MR 与收尾

MR 描述必须包含 BUG、关联需求、复现、根因、修复、风险和验证结果。链接使用 `[文案](URL)`，不展示裸长链接。

```bash
~/.cursor/skills/hm-iteration-harmony-bug-fix/scripts/deliver_bug_fix.sh \
  --context /tmp/iteration_harmony_bug.json \
  --app-description /tmp/iteration_app_mr.md \
  --har-description /tmp/iteration_har_mr.md
```

- 仅主工程时省略 `--har-description`。
- 跨仓顺序固定为 HAR MR → 主工程 MR。
- MR 描述自动追加 `ITERATION_BUG_META`，包含项目、BUG ID、目标分支。
- 任一步失败时保留已成功提交、远端分支和 MR，将 BUG 保持为 `修复中`，发送 `partial-failure` 或 `interrupted` 通知。
- 所有必要 MR 创建成功后，将 BUG 流转为 `已修复`，再发送完成通知。
- 通知失败时重试 3 次；仍失败则交付失败，不得宣称完成。
- 清理仅删除干净且已推送的 Skill worktree；脏 worktree和未推送提交必须保留。

## 通知链接规范

所有通知使用飞书交互卡片 `lark_md`：

- `[查看 BUG](URL)`
- `[查看关联需求](URL)`
- `[查看 HAR MR](URL)`
- `[查看主工程 MR](URL)`

正文禁止出现 `BUG: https://...`、`MR: https://...` 等裸链接。字段不匹配、关联分支缺失、已修复、开始、验证中断、部分交付失败和完成都必须通知。

## 中断边界

- Meegle/GitLab 权限失败：确认一次后停止。
- 关联需求分支缺失或不唯一：通知并停止。
- 问题已修复、存在 open MR：通知并停止，禁止重复修复。
- 根因不明确、无法复现、第三方 HAR 无法规避、链式 HAR、构建或测试失败：保持 `修复中`，通知并停止。
- MR 全部成功但状态流转或完成通知失败：记录部分完成状态，禁止重复创建 MR；下次只重试未完成收尾。
