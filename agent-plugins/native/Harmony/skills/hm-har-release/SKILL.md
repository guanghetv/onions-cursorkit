---
name: hm-har-release
description: >-
  Use when the user runs /hm-har-release <库> [Tag], or wants a
  HarmonyOS HAR 正式包 via Jenkins har-release. Also use for HAR 发版,
  ohpm 正式发包, TAG_NAME, TAG_V1.6.0, 创建 tag, 最新 tag, latest tag,
  ycmath_har_release, 添加一个库, onboard, 新库接入.
  Slash form: /hm-har-release ycweb TAG_V1.6.0
  (missing Tag is created from master/main). Omit Tag → latest official Tag.
  New library: /hm-har-release 添加一个库 proxyserver <gitlab url> [Tag]
  Debug packages use /hm-har-debug instead (do not mix).
  Not for local DevEco build/run.
---

# HarmonyOS HAR 组件库发版

对齐 `android_ci` 分支 `yc_harmony` 的 Jenkinsfile，经 Jenkins 触发打包。流水线细节：[pipeline.md](references/pipeline.md)；操作步骤：[workflows.md](references/workflows.md)。

**边界**：打包、`hvigorw assembleHar`、`ohpm publish` 只在 Jenkins 执行。指定 Tag 且远程没有时，本 skill 会在 GitLab **master/main** 上对齐版本并创建 Tag，再触发任务。

**原则**：默认 **dry-run**。`--execute` 才会改 GitLab / 库表 / Jenkinsfile 并 POST Jenkins。正式包与调试包不要混用。

**鉴权**：Jenkins 用 `config/jenkins.json` 或 `JENKINS_OH_USER` / `JENKINS_OH_TOKEN`。查/建 Tag、改 Jenkinsfile、补发版文件需要 GitLab：`config/gitlab.json` 或 `GITLAB_PRIVATE_TOKEN` / `YC_GITLAB_TOKEN`（写入要能 push）。

## 斜杠命令（优先按这个解析）

```text
/hm-har-release  <库名>  <Tag>     → 正式包；没有该 Tag 则基于 master/main 创建
/hm-har-release  <库名>            → 正式包，GitLab 已有的最新合法正式 Tag
/hm-har-release  添加一个库  <库名>  <GitLab地址>  [Tag]
                                 → 新库接入 + 缺文件引导；无 Tag 且远程无 Tag 则打第一包 TAG_V{version}
/hm-har-debug    <库名>  <分支>    → 调试包 har-debug
```

**Example:**

```text
/hm-har-release ycweb TAG_V1.9.0
/hm-har-release ycweb
/hm-har-release 添加一个库 proxyserver https://gitlab.yc345.tv/harmony/sdk/ycproxyserver.git TAG_V1.0.0
/hm-har-debug ycweb feat/testskill
```

指定 Tag 必须和要创建/使用的名字完全一致（常用 `TAG_V1.9.0`，不要改成 `1.9.0`）。省略 Tag **只**表示「已有最新正式 Tag」，不会新建（**新库接入且远程一个 Tag 都没有**除外，见下）。调试包用 **hm-har-debug**。

## 指定 Tag 且远程没有时（必须按这个做）

1. 先确认 `master`，没有再试 `main`。都没有 → 停
2. 从 Tag 解析版本（`TAG_V1.9.0` → `1.9.0`，第三位必须是 0）
3. 若主干缺 `build.config`：按根目录带 `oh-package.json5` 的模块推断 `BUILD_MODULE`（排除 `entry` / `AppScope`）并创建
4. 若主干 `oh-package.json5` / `README.md` / `CHANGELOG.md` 还不是该版本或缺失：在主干提交对齐（缺 README/CHANGELOG 则按模板创建）
5. 在该主干 HEAD 上创建用户给出的 Tag 名
6. 再触发 Jenkins `TAG_NAME`；`MASTER_CHECK` 默认「是」
7. 回复必须写出：是否新建 Tag、base_branch、旧/新版本、queue URL

Tag **已经存在**则不再改文件、不重建 Tag，直接构建。

## 新库接入（必须按这个做）

用户说「添加一个库」或给了 GitLab 地址时，**不要停在未知库名**。顺序：

1. 解析 clone 地址 → `gitlab_path`（`https://gitlab.yc345.tv/harmony/sdk/ycproxyserver.git` → `harmony/sdk/ycproxyserver`）
2. 写入本 skill 与并列 `hm-har-debug` 的 `config/libraries.json`（官方名、path、别名含仓库末段）
3. 改 GitLab `android/android_ci` 分支 `yc_harmony` 的 `ycmath_har_release.jenkinsfile` 与 `ycmath_har_debug.jenkinsfile`：`REGISTRY_SELECT` + `getHarmonyGitlabProjectPath`
4. 组件仓缺 `build.config` / 模块 `README.md` / `CHANGELOG.md` 时按上面「指定 Tag」步骤补齐
5. 指定了 Tag：按指定 Tag 创建。没指定且远程 **零 Tag**：第一包 `TAG_V` + 主干 `oh-package.json5` 版本（第三位必须是 0）。远程已有 Tag：不要偷偷新建，走最新正式 Tag
6. `--execute` 前展示计划（catalog / jenkins files / bootstrap files / first tag）

接入 **不会** 改 `ycbridge` / `ycpreferences` / `ycrustlib` 的 `release_mapped`（正式包仍无映射的不要当成已修好）。

## 命令路由

| 用户说法 | pipeline | Jenkins | 脚本参数 |
|----------|----------|---------|----------|
| `/hm-har-release ycweb TAG_V1.9.0` | `release` | `har-release` | `--registry ycweb --tag TAG_V1.9.0` |
| `/hm-har-release ycweb` | `release` | `har-release` | `--registry ycweb --latest-tag` |
| `/hm-har-release 添加一个库 proxyserver https://gitlab.yc345.tv/harmony/sdk/ycproxyserver.git` | `release` | `har-release` | `--onboard --registry proxyserver --gitlab-url …`（无 Tag 则第一包） |
| `/hm-har-debug …` | 改走 **hm-har-debug** | `har-debug` | 不要用本目录脚本 |

## 门禁

1. `--execute` / `--status` 需要 Jenkins 账号；创建 Tag / 改 Jenkinsfile 需要 GitLab 写权限
2. 正式包 Tag 必须是三段 `x.y.0`
3. `ycbridge` / `ycpreferences` / `ycrustlib` 正式包 Jenkinsfile **没有 Git 映射**，直接拒绝
4. 未知库名：没有 GitLab 地址 → 列清单并停；有地址 → 走新库接入
5. `--execute` 前展示计划（含是否创建 Tag、是否写库表、是否改 Jenkinsfile）

## 脚本

```bash
python3 scripts/har_release.py --registry ycweb --tag TAG_V1.9.0
python3 scripts/har_release.py --registry ycweb --tag TAG_V1.9.0 --execute
python3 scripts/har_release.py --registry ycweb --latest-tag
python3 scripts/har_release.py --onboard --registry proxyserver --gitlab-url https://gitlab.yc345.tv/harmony/sdk/ycproxyserver.git
python3 scripts/har_release.py --onboard --registry proxyserver --gitlab-url https://gitlab.yc345.tv/harmony/sdk/ycproxyserver.git --tag TAG_V1.0.0 --execute
```

## 回复模板

```text
har-release [dry-run|execute]
  registry: …
  gitlab: …
  tag: TAG_V1.0.0  (first)
  master_check: 是
  base_branch: main
  version: 1.0.0 -> 1.0.0
  files: build.config, proxyserver/README.md, proxyserver/CHANGELOG.md
  onboard_catalog: write
  onboard_jenkins: ycmath_har_release.jenkinsfile, ycmath_har_debug.jenkinsfile
  job_url: …
```
