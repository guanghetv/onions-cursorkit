---
name: hm-har-debug
description: >-
  Use when the user runs /hm-har-debug <库> [分支], or wants a
  HarmonyOS HAR 调试包 via Jenkins har-debug. Also use for HAR 调试包,
  测试包, BRANCH_NAME, 最新 commit, 升版, feat/testskill, ycmath_har_debug.
  Slash form: /hm-har-debug ycweb feat/testskill
  or /hm-har-debug ycweb (omit branch → latest commit, bump version, then pack).
  Official packages use /hm-har-release instead (do not mix).
  Not for local DevEco build/run.
---

# HarmonyOS HAR 调试包

对齐 `ycmath_har_debug.jenkinsfile`，经 Jenkins **har-debug** 按分支打包。流水线：[references/pipeline.md](references/pipeline.md)；步骤：[references/workflows.md](references/workflows.md)。

脚本、库表、鉴权都在**本 skill 目录**（不要写死本机路径）：

- `scripts/har_debug.py`
- `config/libraries.json`
- `config/jenkins.json`、`config/gitlab.json`（从对应 `.example` 复制）

定位：`SKILL_ROOT` = 本 `SKILL.md` 所在目录。

**原则**：默认 **dry-run**。`--execute` 才会改 GitLab 并 POST Jenkins。

## 斜杠命令

```text
/hm-har-debug  <库名>  <分支>     → 指定分支打包（不改版本文件）
/hm-har-debug  <库名>            → 最新 commit → 升版 → har-debug
```

**Example:**

```text
/hm-har-debug ycweb feat/testskill
/hm-har-debug ycweb testskill
/hm-har-debug ycweb
```

指定分支时：先按原文，没有再试 `feat/<原文>`。第三段是**分支**不是 Tag。正式包用 **hm-har-release**。

## 省略分支时（必须按这个做）

1. GitLab 按 `updated_desc` 取最近更新的分支，即最新 commit 所在分支
2. 若是 `master` / `main`：从该 commit 建（或对齐）`feat/har-debug`，**不要**把调试号提交到主干
3. 读 `build.config` 的 `BUILD_MODULE`
4. 各模块 `oh-package.json5` 第三位 +1（`1.8.0` → `1.8.1`）；同步同仓兄弟依赖
5. 改模块 `README.md` 的 `## 最新版本：`，以及 `CHANGELOG.md` 顶部插入该版本；有则改根目录 README
6. `--execute` 时 commit 到工作分支，再触发 Jenkins `BRANCH_NAME`
7. 回复必须写出：来源分支、工作分支、commit、旧/新版本、queue URL

没有 GitLab token、没有 `BUILD_MODULE`、模块 version 不一致 → 停，不要猜。

## 门禁

1. 调试包 `oh-package.json5` 第三位不能是 0（CI 会拒）
2. `ycbridge` 等可走 debug
3. 指定 `--branch` 时不要顺手升版；省略分支才升版

## 脚本

```bash
python3 scripts/har_debug.py --list-libraries
python3 scripts/har_debug.py --registry ycweb --branch feat/testskill
python3 scripts/har_debug.py --registry ycweb --auto
python3 scripts/har_debug.py --registry ycweb --auto --execute
```

省略 `--branch` 且 `pipeline=debug` 等同 `--auto`。

## 回复模板

```text
har-debug [dry-run|execute]
  registry: …
  gitlab: …
  branch: feat/har-debug
  latest_branch: master
  latest_commit: …
  version: 1.8.0 -> 1.8.1
  files: …
  job_url: …
```
