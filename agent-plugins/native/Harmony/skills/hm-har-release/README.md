# hm-har-release

HarmonyOS HAR **正式包** Cursor skill：通过 Jenkins 任务 `har-release` 按 Git Tag 发布 **ohpm**。本机 **不** 跑 DevEco、`hvigorw assembleHar` 或 `ohpm publish`。

调试包请用独立 skill [`hm-har-debug`](../hm-har-debug/README.md)，不要用 Tag 去打 `har-debug`，也不要用分支去打本任务。

| 项 | 值 |
|----|----|
| 斜杠命令 | `/hm-har-release` |
| Jenkins | https://jenkins-oh.yc345.tv/view/构建SDK/job/har-release/ |
| Jenkinsfile | GitLab `android/android_ci` 分支 `yc_harmony` 的 `ycmath_har_release.jenkinsfile` |
| 检出 | `refs/tags/${TAG_NAME}` |
| 版本 | `oh-package.json5` 第三位必须是 `0` |

交互约定以 [SKILL.md](SKILL.md) 为准；Jenkinsfile 细节见 [references/pipeline.md](references/pipeline.md)。

---

## 做什么

把 **已存在或当场创建** 的 Git Tag 交给 `har-release`。

- **指定 Tag**（如 `TAG_V1.9.0`）：远程没有则在 **`master`（没有再试 `main`）** 上把各模块 `oh-package.json5`、`README.md`、`CHANGELOG.md` 对齐到 `x.y.0`，再创建该 Tag，然后触发 Jenkins。缺 `build.config` / 模块 README / CHANGELOG 时按模板补齐。Tag **已经存在**则不再改文件、不重建 Tag。
- **省略 Tag**：按 GitLab Tag 的 `updated desc` 取第一个合法正式 Tag（第三位为 `0`），**不会新建 Tag**。
- **添加一个库**：写入 `libraries.json`（含 `hm-har-debug`）、给 `android_ci` `yc_harmony` 两份 HAR Jenkinsfile 加映射，再补发版文件。远程零 Tag 时第一包为 `TAG_V` + 主干 version。
- `MASTER_CHECK` 默认「是」：Tag 的历史必须包含当前 `origin/master` 或 `origin/main`。

脚本与 `config/` 相对本目录 `SKILL.md`，**不要写死本机绝对路径**。

---

## 斜杠命令

```text
/hm-har-release  ycweb  TAG_V1.9.0   # 无 Tag 则基于 master/main 创建
/hm-har-release  ycweb               # 已有最新正式 Tag
/hm-har-release  添加一个库  proxyserver  https://gitlab.yc345.tv/harmony/sdk/ycproxyserver.git
```

Agent 默认先 **dry-run** 打印计划；完整斜杠命令通常再 `--execute`。成败以 Jenkins 控制台和飞书为准，不要默认 `ohpm publish` 已成功。

---

## 目录结构

```text
hm-har-release/
├── README.md                    # 本文
├── SKILL.md                     # Cursor 触发与回复模板
├── config/
│   ├── libraries.json            # 库名 → gitlab_path / aliases / release_mapped
│   ├── jenkins.json.example
│   └── gitlab.json.example      # 复制为 jenkins.json / gitlab.json（已 gitignore）
├── scripts/
│   ├── har_release.py            # CLI 入口
│   ├── library_onboard.py        # 新库：库表 + Jenkinsfile 补丁
│   ├── release_prepare.py      # 缺 Tag 时主干升版 + 创建 Tag
│   ├── version_bump.py         # 改写 json5 / README / CHANGELOG（纯函数）
│   ├── gitlab_client.py
│   ├── jenkins_client.py
│   ├── test_har_release.py
│   └── test_library_onboard.py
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
| `jenkins.example.json` → 本机 `jenkins.json` | Jenkins `user` / `api_token`（用户 **Security** / `/me/configure`，不在任务页） |
| `gitlab.example.json` → 本机 `gitlab.json` | GitLab `PRIVATE-TOKEN`；创建 Tag / 主干 commit 需要 **写权限** |
| 仓库外注入 | `~/.config/ycmath-native/hm-har-release/{jenkins,gitlab}.json` |
| 环境变量 | `JENKINS_OH_USER` / `JENKINS_OH_TOKEN`；`GITLAB_PRIVATE_TOKEN` / `YC_GITLAB_TOKEN` |

先复制 example 再填真实值：

```bash
cp config/jenkins.example.json config/jenkins.json
cp config/gitlab.example.json config/gitlab.json
# 或放到 ~/.config/ycmath-native/hm-har-release/
```

`config/jenkins.json` 与 `config/gitlab.json` 已 gitignore，**不要提交 token**。Jenkins 用户名填登录 ID。部分 Jenkins 对未带 Authorization 的请求返回 **403 而不是 401**，客户端对每个请求都发 **预发 Basic Auth**，并用 cookie jar 让 crumb 与 POST 同一会话。

---

## 技术实现方案

### 分层

```text
/hm-har-release <库> [Tag]
/hm-har-release 添加一个库 <库> <gitlab url> [Tag]
        │
        ▼
   SKILL.md（路由、门禁、回复模板）
        │
        ▼
   har_release.py                 ← 参数、dry-run、--execute
        │
        ├── library_onboard.py    ← 库表 + android_ci Jenkinsfile 补丁
        ├── version_bump.py       ← 纯正则改文件，无网络
        ├── release_prepare.py    ← 缺 Tag：主干升版 + 创建 Tag；缺 build.config 则推断
        ├── gitlab_client.py      ← GitLab API v4（urllib）
        └── jenkins_client.py     ← crumb + buildWithParameters
                    │
                    ▼
         Jenkins 执行 ycmath_har_release.jenkinsfile
```

全部 **Python 3 + 标准库**（`urllib`、`json`、`re`），无 pip 依赖。本 skill 与 `hm-har-debug` **不要互相 import**；新库接入只把同一份 `libraries.json` 写到并列目录。

### Jenkins 触发

1. `GET /crumbIssuer/api/json` 取 CSRF crumb。
2. `POST /job/har-release/buildWithParameters`。
3. 成功 `Location` 一般为 `.../queue/item/N/`；再解析 `executable.number` 得到构建号。

参数：`REGISTRY_SELECT`、`TAG_NAME`、`MASTER_CHECK`、`REMARK`。

下拉里的「手动填写」在 Jenkinsfile 的 `choice` **并不存在**。未知库名且没有 GitLab 地址时在 skill 侧停掉；给了地址则 `--onboard`。

### GitLab

- 项目路径来自 `config/libraries.json` 的 `gitlab_path`，clone 形如 `https://gitlab.yc345.tv/harmony/sdk/ycweb.git`。
- API 项目 ID 使用 URL 编码的 path（`harmony%2Fsdk%2Fycweb`）。
- 列 Tag：`order_by=updated&sort=desc`（`--latest-tag`）。
- 缺指定 Tag：`GET tag` 404 → 主干 `commit` API 多文件 → `POST repository/tags`。Tag 已存在则只构建。

Jenkins checkout 用 **原始 Tag 字符串**（`TAG_V1.9.0` 不要改成 `1.9.0`）。写入 HAR 的 version 来自仓库 `oh-package.json5`。

### 版本改写（`version_bump.py`）

以组件仓根目录 `build.config` 的 `BUILD_MODULE` 为准（如 ycweb 的 `bridge,browser`）。目标号从 Tag 解析：`TAG_V1.9.0` / `v1.9.0` / `1.9.0` → `1.9.0`。

对每个模块：

1. `oh-package.json5`：只替换 **第一处** `"version"`；同仓 sibling 依赖改成同一号。
2. `README.md`：`## 最新版本：x.y.z`。
3. `CHANGELOG.md`：在 `## 更新日志：` 后插入 `### <版本>`；已有则不重复。

### dry-run 与 execute

| 模式 | GitLab | Jenkins |
|------|--------|---------|
| 默认 dry-run | 只读（查 Tag、算 diff） | 不 POST |
| `--execute` | 按计划 commit / 建 Tag | `buildWithParameters` |

### 库名解析

官方名 → `aliases`（忽略大小写）→ Jenkins 下拉忽略大小写。`preference` → `ycpreference`，不要发成 `ycpreferences`。

`release_mapped: false`（`ycbridge`、`ycpreferences`、`ycrustlib`）：正式包 Jenkinsfile **没有 Git 映射**，本 skill 直接拒绝。调试包见 [hm-har-debug](../hm-har-debug/README.md)。

---

## Jenkins 流水线在做什么

skill 只负责交出正确的 Tag。CI 摘要（详见 [pipeline.md](references/pipeline.md)）：

1. `deleteDir()` 后按 Tag clone（凭证 `gitlab-robot`）。
2. `MASTER_CHECK=是`：Tag 必须包含当前 master/main。
3. 读 `BUILD_MODULE`；各模块 version 一致且第三位为 `0`；CHANGELOG 含该版本。
4. 同仓依赖一致；`ohpm install` 前改成 `file:../模块`。
5. 锁文件里非同仓 `@yangcong*` 第三位必须是 `0`。
6. `hvigorw assembleHar` 全部成功后 `ohpm publish`，再发飞书。

`REMARK` 在表单里有，成功飞书卡片目前主要 @发起人。

---

## 库名与 Git 映射

权威表：`config/libraries.json`。

- clone：`https://gitlab.yc345.tv/${gitlab_path}.git`
- `switchConfig` → `harmony/features/SwitchConfig`（S 大写）
- `demo` → `harmony/publish_demo`

发版前可用 `python3 scripts/har_release.py --list-libraries` 核对。

---

## 常见失败

- Tag 名与仓库不一致（ycweb 常用 `TAG_V1.6.0`，不是裸 `1.6.0`）
- `MASTER_CHECK`：Tag 不含最新 master（可明确 `--master-check 否`）
- 目标版本已在 ohpm 上存在（`ohpm publish` 400）
- 模块 version 不一致，或 CHANGELOG 没有该版本
- 依赖了第三位非 0 的 `@yangcong` 调试包
- `ycbridge` / `ycpreferences` / `ycrustlib` 走了 har-release

ArkTS 日志里的 `WARN` 一般可忽略。

---

## 本地脚本与单测

在本目录执行：

```bash
python3 scripts/har_release.py --list-libraries
python3 scripts/har_release.py --registry ycweb --tag TAG_V1.9.0
python3 scripts/har_release.py --registry ycweb --tag TAG_V1.9.0 --execute
python3 scripts/har_release.py --registry ycweb --latest-tag
python3 scripts/har_release.py --onboard --registry proxyserver --gitlab-url https://gitlab.yc345.tv/harmony/sdk/ycproxyserver.git
python3 scripts/test_har_release.py
python3 scripts/test_library_onboard.py
```
