# hm-har-debug

HarmonyOS HAR **调试包** Cursor skill：通过 Jenkins 任务 `har-debug` 按 Git **分支** 发布 **ohpm**。本机 **不** 跑 DevEco、`hvigorw assembleHar` 或 `ohpm publish`。

正式包请用独立 skill [`hm-har-release`](../hm-har-release/README.md)，不要用 Tag 去打本任务，也不要用分支去打 `har-release`。

| 项 | 值 |
|----|----|
| 斜杠命令 | `/hm-har-debug` |
| Jenkins | 与正式包同 View：https://jenkins-oh.yc345.tv/view/构建SDK/ 下的 `har-debug` |
| Jenkinsfile | GitLab `android/android_ci` 分支 `yc_harmony` 的 `ycmath_har_debug.jenkinsfile` |
| 检出 | 先拉 `main`/`master`，再 `checkout origin/${BRANCH_NAME}` |
| 版本 | `oh-package.json5` 第三位 **不能** 是 `0` |

交互约定以 [SKILL.md](SKILL.md) 为准；Jenkinsfile 细节见 [references/pipeline.md](references/pipeline.md)。

---

## 做什么

按 **分支** 交给 `har-debug`。

- **指定分支**：按原文找远程分支；没有可再试 `feat/<原文>`。**不改版本文件**。
- **省略分支**：GitLab `branches?sort=updated_desc` 的第一项视为最新 commit 所在分支。若是 `master`/`main`，从该 commit 对齐工作分支 `feat/har-debug`（**不把调试号提交到主干**），各模块 version **第三位 +1**，改 README / CHANGELOG / `oh-package.json5`（含同仓兄弟依赖），再触发 Jenkins。

脚本与 `config/` 相对本目录 `SKILL.md`，**不要写死本机绝对路径**。

---

## 斜杠命令

```text
/hm-har-debug  ycweb  feat/testskill
/hm-har-debug  ycweb  testskill     # 没有则试 feat/testskill
/hm-har-debug  ycweb               # 最新 commit → 升版 → 打包
```

Agent 默认先 **dry-run** 打印计划；完整斜杠命令通常再 `--execute`。成败以 Jenkins 控制台和飞书为准，不要默认 `ohpm publish` 已成功。

---

## 目录结构

```text
hm-har-debug/
├── README.md                    # 本文
├── SKILL.md
├── config/
│   ├── libraries.json
│   ├── jenkins.json.example
│   └── gitlab.json.example      # 复制为 jenkins.json / gitlab.json（已 gitignore）
├── scripts/
│   ├── har_debug.py             # CLI 入口（--pipeline 默认 debug）
│   ├── debug_prepare.py         # 最新分支 + patch+1
│   ├── version_bump.py
│   ├── gitlab_client.py
│   ├── jenkins_client.py
│   ├── test_har_debug.py
│   └── test_version_bump.py
└── references/
    ├── pipeline.md
    └── workflows.md
```

---

## 鉴权与配置

```bash
cp config/jenkins.json.example config/jenkins.json
cp config/gitlab.json.example config/gitlab.json
```

| 配置 | 用途 |
|------|------|
| `jenkins.example.json` → 本机 `jenkins.json` | Jenkins `user` / `api_token`（用户 **Security** / `/me/configure`） |
| `gitlab.example.json` → 本机 `gitlab.json` | GitLab `PRIVATE-TOKEN`；省略分支升版需要 **写权限** |
| 仓库外注入 | `~/.config/ycmath-native/hm-har-debug/{jenkins,gitlab}.json` |
| 环境变量 | `JENKINS_OH_USER` / `JENKINS_OH_TOKEN`；`GITLAB_PRIVATE_TOKEN` / `YC_GITLAB_TOKEN` |

先复制 example 再填真实值：

```bash
cp config/jenkins.example.json config/jenkins.json
cp config/gitlab.example.json config/gitlab.json
# 或放到 ~/.config/ycmath-native/hm-har-debug/
```

`config/jenkins.json` 与 `config/gitlab.json` 已 gitignore，**不要提交 token**。Jenkins 用户名填登录 ID。部分 Jenkins 返回 **403 而不是 401**，客户端对每个请求预发 **Basic Auth**，crumb 与 POST 共用 cookie jar。

`JENKINS_OH_DEBUG_JOB` / `debug_job` 默认 `har-debug`。

---

## 技术实现方案

### 分层

```text
/hm-har-debug <库> [分支]
        │
        ▼
   SKILL.md
        │
        ▼
   har_debug.py                   ← 参数、dry-run、--execute
        │
        ├── version_bump.py       ← patch+1、改 README / CHANGELOG / json5
        ├── debug_prepare.py      ← 最新分支；主干则 feat/har-debug
        ├── gitlab_client.py
        └── jenkins_client.py
                    │
                    ▼
         Jenkins 执行 ycmath_har_debug.jenkinsfile
```

全部 **Python 3 + 标准库**，无 pip 依赖。与 `hm-har-release` **自包含**，不要互相 import。

### Jenkins 触发

1. `GET /crumbIssuer/api/json`。
2. `POST /job/har-debug/buildWithParameters`。
3. `Location` → queue item → 构建号。

参数：`REGISTRY_SELECT`、`BRANCH_NAME`、`REMARK`。没有「手动填写」选项。

### GitLab

- `gitlab_path` 来自 `config/libraries.json`。
- 列分支：`sort=updated_desc`（第一项 = 最近更新）。
- 工作分支若是主干：删除并重建 `feat/har-debug` 后再 commit，避免调试号进 `master`/`main`。
- 最新活动若在旧功能分支（如 `feat/testskill`），会在该分支 **原地** patch+1，而不是基于主干最新正式号。

### 版本改写（`version_bump.py`）

以组件仓 `build.config` 的 `BUILD_MODULE` 为准。当前号第三位 `+1`（`1.9.0` → `1.9.1`，`1.7.2` → `1.7.3`）。

对每个模块：第一处 `"version"`、同仓 sibling 依赖、`## 最新版本：`、CHANGELOG 顶部插入 `### <新版本>`。

CI 会拒绝第三位为 `0` 的调试包，因此省略分支时必须升版。

### dry-run 与 execute

| 模式 | GitLab | Jenkins |
|------|--------|---------|
| 默认 dry-run | 只读（列分支、算 diff） | 不 POST |
| `--execute` | commit 升版（省略分支时） | `buildWithParameters` |

指定 `--branch` 时 **不升版**。省略 `--branch` 等同 `--auto`。

### 库名解析

官方名 → `aliases` → 忽略大小写。`ycbridge` 等 `release_mapped: false` 的库 **可以** 走本 skill。

---

## Jenkins 流水线在做什么

skill 只负责交出正确的分支。CI 摘要：

- 跳过 MASTER_CHECK、CHANGELOG 门禁、正式 `@yangcong` 依赖扫描。
- 版本第三位为 `0` 会直接失败。
- `hvigorw assembleHar` 成功后 `ohpm publish`。

详见 [pipeline.md](references/pipeline.md)。

---

## 库名与 Git 映射

权威表：`config/libraries.json`。clone：`https://gitlab.yc345.tv/${gitlab_path}.git`。`switchConfig` → `harmony/features/SwitchConfig`。

```bash
python3 scripts/har_debug.py --list-libraries
```

---

## 常见失败

- 远程没有该分支
- 最新活动在旧功能分支上，升版基于该分支而不是 master 最新正式号
- 第三位仍是 `0`
- 调试版本已在 ohpm 上存在

ArkTS `WARN` 一般可忽略。

---

## 本地脚本与单测

在本目录执行：

```bash
python3 scripts/har_debug.py --list-libraries
python3 scripts/har_debug.py --registry ycweb --branch feat/testskill
python3 scripts/har_debug.py --registry ycweb --auto
python3 scripts/har_debug.py --registry ycweb --auto --execute
python3 scripts/test_har_debug.py
python3 scripts/test_version_bump.py
```
