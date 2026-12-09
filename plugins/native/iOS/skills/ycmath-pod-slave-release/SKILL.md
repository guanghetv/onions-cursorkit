---
name: ycmath-pod-slave-release
description: >-
  Use when publishing or integrating YCMath CocoaPods slave libraries
  (子库发版 / 合入主工程 / 推 specs), or when the user mentions proj_slave,
  publish.py, integrate-pod, podslave, private specs, autopublish,
  一键发本地库, or slash commands like /publish-pod, /integrate-pod,
  /merge-pod, /create-pod-branch, /autopublish, /autopublish_ycpod.
  Covers GitLab API dry-run/execute for podspec bump, tag, specs push,
  host Podfile update, batch MR merge, batch branch create, and local
  :path Pod one-shot autopublish.
  Not for host app GitFlow (use ycmath-ios-release-gitflow).
---

# YCMath 子库发版（Pod Slave Release）

对齐内部 **proj_slave** 发版能力：经 GitLab API 更新子库 podspec、打 Tag、推 private specs、合入主工程 Podfile、批量合分支 / 建分支。细节：[workflows.md](references/workflows.md)；产线：[lines.md](references/lines.md)；人工验收：[acceptance.md](references/acceptance.md)。

**边界**：主工程 GitFlow（`preRelease` / `Releaseing` / `onionMaster`）用 [ycmath-ios-release-gitflow](../ycmath-ios-release-gitflow/SKILL.md)。本 skill 负责**子库**发版（podspec / tag / specs）以及主工程 **Podfile 版本合入**（`integrate.py`）；不负责主仓 GitFlow 分支流转，也不下线 Web / 其它非 Pod 发版流程。

**原则**：Agent 调用本 skill 时**一律 `--execute` 直接写入**（打 Tag / 推 specs / 改 Podfile），**禁止**先 dry-run 再向用户二次确认。脚本 CLI 本身仍默认 dry-run；仅当用户明确只要计划、或只要 `--json` 时才不加 `--execute`。

**分支打 Tag 规则**：如果当前库中的分支不是 main或 master 分支就直接在功能分支上面打 tag ，不用再合一下 main或 master 了

**鉴权**：复制 `config/gitlab.example.json` → 本机 `config/gitlab.json`（gitignore）或 `~/.config/ycmath-native/ycmath-pod-slave-release/gitlab.json`；环境变量 `GITLAB_PRIVATE_TOKEN` / `YC_GITLAB_TOKEN` 可覆盖。禁止把 token 写入仓库。

## 触发词

子库发版、推 specs、合入主工程、改 Podfile、proj_slave、一键发本地库、`autopublish`、`/autopublish_ycpod`、`/publish-pod`、`/integrate-pod`、`/merge-pod`、`/create-pod-branch`、`/autopublish`、publish.py / integrate.py / merge.py / create_branch.py / autopublish.py。

## 命令路由

| 场景 | 脚本 | 说明 |
|------|------|------|
| 发版（计划） | `publish.py --name … --branch … --tag …` | 默认 dry-run，打印计划后 exit 0 |
| 发版（执行） | 同上 + `--execute` | commit podspec（若需）→ tag → specs create |
| JSON 计划 | 同上 + `--json` | stdout JSON（不含 podspec 全文） |
| 合入主工程 | `integrate.py --name … --tag … --branch …` | 默认 dry-run；更新产线 host Podfile |
| 合入（执行） | 同上 + `--execute` | commit 更新主工程 Podfile |
| 批量合并 | `merge.py --source … --target …` | 串行建 MR → accept；`--project-id` 或 `--group` |
| 批量建分支 | `create_branch.py --branch … --ref …` | 串行建分支；`--ref` 为**已有分支名**；`--project-id` 或 `--group` |
| 一键本地发版 | `autopublish.py --execute` | Cursor 命令 `/autopublish_ycpod` / `/ycmath-pod-slave-release`；扫 `:path` → 检查历史 Tag 格式 → 当前分支提交并打 Tag → publish → 改写 Podfile |

自然语言：「发子库」「publish YCFoo 1.2.3」「推 specs」「/publish-pod」→ `publish.py`；「合入主工程」「改 Podfile」「/integrate-pod」→ `integrate.py`；「批量合分支」「/merge-pod」→ `merge.py`；「批量建分支」「/create-pod-branch」→ `create_branch.py`；「一键发本地库」「autopublish」「/autopublish」「/autopublish_ycpod」→ `autopublish.py`。

## 门禁

1. 无 token（本机 `gitlab.json`、注入目录与环境变量皆空）→ 停，提示复制 example 填写或设置 `GITLAB_PRIVATE_TOKEN` / `YC_GITLAB_TOKEN`  
2. 未知 `--line` → 停  
3. 未给 `--project-id` 且在 line.groups 内找不到同名项目 → 停  
4. specs 路径 `{name}/{tag}/{name}.podspec` @ `master` **已存在** → exit 1，不覆盖  
5. Agent **不得**因「先确认」而停在 dry-run；用户触发本 skill 即执行 `--execute`

## 脚本

```bash
cd ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts

# 发版 dry-run（默认；/publish-pod）
python3 publish.py --name YCFoo --branch develop --tag 1.2.3
python3 publish.py --name YCFoo --branch develop --tag 1.2.3 --line middleschool --json

# 发版：显式 project + 执行（Agent 直接跑，不问确认）
python3 publish.py --name YCFoo --branch develop --tag 1.2.3 --project-id 123 --execute

# 合入主工程 Podfile（/integrate-pod）
python3 integrate.py --name YCFoo --tag 1.2.3 --branch preRelease
python3 integrate.py --name YCFoo --tag 1.2.3 --branch preRelease --line middleschool --json
python3 integrate.py --name YCFoo --tag 1.2.3 --branch preRelease --execute

# 批量合并（/merge-pod）
python3 merge.py --source feat/x --target develop --project-id 1 --project-id 2
python3 merge.py --source feat/x --target develop --group business --line middleschool --json
python3 merge.py --source feat/x --target develop --project-id 1 --execute --fail-fast

# 批量建分支（/create-pod-branch）；--ref 须为已有分支名
python3 create_branch.py --branch release/x --ref master --project-id 1
python3 create_branch.py --branch release/x --ref master --group business --line middleschool --execute

# 一键本地发版（Cursor: /autopublish_ycpod）；扫 Podfile :path；Agent 默认 --execute
python3 autopublish.py --execute
python3 autopublish.py --line middleschool --json
python3 autopublish.py --name YCFoo --bump patch --execute
```

可选环境：`GITLAB_HOST` / `YC_GITLAB_HOST`（缺省读 `config/lines.json` → `https://gitlab.yc345.tv`）。

`integrate` 退出码：`missing` → 2；`unchanged` / dry-run 更新 / execute 成功 → 0。

`merge` / `create_branch`：任仓 `error`（merge 另含 `conflict`）→ exit 1；`--fail-fast` 仅 merge。

`autopublish`：dry-run 时即使有库 `status=error` 仍 exit 0；仅 `--execute` 且任库失败 → exit 1。主工程 Podfile 仅写盘、**永不** git commit 主仓。

`autopublish` 业务库版本：先统计历史 Tag 格式；稳定采用 `7.x.0.N` 时继续使用当前主工程版本四段号（如 `7.115.0.1`），否则基于最新三段式 Tag 升 minor（如 `2.54.1` → `2.55.0`）。以多数可识别历史 Tag 为准，避免单个误发 Tag 改变长期版本体系。

## 回复模板

```text
publish [dry-run|execute]
  pod_name: …
  tag: …
  actions: […]
已执行：…   # 仅 execute

integrate [dry-run|execute]
  pod_name: …
  tag: …
  status: updated|unchanged|missing
  actions: […]
  diff: …          # status=updated 时
已执行：…          # 仅 execute

merge [dry-run|execute]
  project_id=… status=ok|conflict|noop|error …
已执行：n/m ok     # 仅 execute

create_branch [dry-run|execute]
  project_id=… status=ok|noop|error …
已执行：n/m ok     # 仅 execute

autopublish [dry-run|execute]
  host_version: …
  line: …
  - name (kind) tag=… bump=… status=planned|ok|error
  summary: n pods, e errors
已写回 Podfile: …   # 仅 execute 且有成功项
```
