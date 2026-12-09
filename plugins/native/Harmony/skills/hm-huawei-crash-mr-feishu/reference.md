## 目的

把“华为 AGC 线上崩溃 → 本地修复 → GitLab MR → 飞书群通知”这条链路固化为可复用流程，减少漏项与沟通成本。

## 三种调用方式

查询已上架最新版本过去 7 天的 AGC 控制台崩溃率：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/query_latest_crash_rate.sh
```

查询成功后会把版本号、过去 7 天统计范围和崩溃率发送到 `FEISHU_CRASH_WEBHOOK`。

```text
【洋葱学园-鸿蒙端线上崩溃率统计】
版本号：<versionName>
构建值：<versionCode>
崩溃率：<crashRate>
统计范围：过去 <days> 天
```

修复用户指定版本：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/prepare_crash_fix.sh --version "7.123.0"
```

未指定版本时自动检查已上架最新版本的 Top 5，并修复排名最高且尚未完成交付的问题：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/prepare_crash_fix.sh
```

## Agent 执行入口

用户只需要发送触发指令。Agent 内部先准备隔离工作区：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/prepare_crash_fix.sh
```

Agent 在输出的 `WORKTREE_PATH` 中完成修复和验证，然后交付：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/deliver_crash_fix.sh \
  /tmp/agc_crash_fix_context.json \
  /tmp/agc_mr_description.md
```

交付前默认自动执行：

```bash
/Applications/DevEco-Studio.app/Contents/tools/hvigor/bin/hvigorw assembleHap \
  -p product=default \
  -p buildMode=debug \
  --no-daemon
```

隔离 worktree 会自动复制主工作区的 `local.properties`；不存在时根据 `$HOME/Library/Huawei/Sdk` 生成。

## 全自动拉取 AGC Top 崩溃

## 一次性准备（只做一次）

### 1) 编辑本地凭证文件

统一配置文件：

```text
~/.config/ycmath-harmony/huawei-crash.env
```

填写以下内容：

```dotenv
AGC_ACCOUNT=''
AGC_PASSWORD=''
AGC_CLIENT_ID=''
AGC_CLIENT_SECRET=''
GITLAB_TOKEN=''
FEISHU_WEBHOOK_URL=''
FEISHU_CRASH_WEBHOOK=''
```

`FEISHU_WEBHOOK_URL` 用于 MR 通知、流程暂停/跳过和执行中断；`FEISHU_CRASH_WEBHOOK` 仅用于崩溃率查询成功通知，两者互不替代。

该文件已设置为 `600` 权限，仅当前用户可读写。脚本会自动加载；也可以通过 `HUAWEI_CRASH_CONFIG` 指定其他文件。环境变量和 macOS Keychain 仍作为兼容方式。

### 2) 安装 Playwright（只需一次）

```bash
npm i -g playwright
playwright install chromium
```

### 3) 无交互抓取

```bash
ONLINE_VERSION="$(node ~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/agc_get_online_version.mjs | node -e 'let s=\"\";process.stdin.on(\"data\",d=>s+=d).on(\"end\",()=>process.stdout.write(JSON.parse(s).versionName))')"
node ~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/agc_fetch_top_issues.mjs \
  --version "$ONLINE_VERSION" \
  --days 7 \
  --top 5 \
  --with-stacks \
  --out "/tmp/agc_top_issues.json"
```

脚本优先复用持久化会话或使用 `AGC_ACCOUNT`、`AGC_PASSWORD` 自动登录。自动登录失败或出现 MFA/验证码时，会自动打开可视化登录窗口；用户完成校验后窗口自动关闭，并继续执行原抓取任务。用户无需另行运行 `--login-only`。

登录成功后，脚本会先进入团队「光合新知（北京）科技有限公司」，再在「我的项目」中打开「洋葱学园鸿蒙版」，然后才抓取崩溃。账号加入多个团队时，控制台默认停留在上次访问的团队，这一步不能跳过。需要更换目标时，可在环境中设置 `AGC_TEAM_NAME` 和 `AGC_APP_NAME`。

### 4) 默认修复策略：处理首个未完成交付的 Top 问题

- 从 Top 1 开始使用 AGC `issueId` 查询主工程 GitLab MR，并依次检查到 Top 5。
- 相同问题存在 open MR 时视为“修复中”；存在 merged MR 且记录的线上版本等于当前线上版本时视为“已修复待发版”，自动跳到下一名。
- 每个新 MR 都会自动追加隐藏的 `AGC_CRASH_META`，记录 `issueId` 与 `observedVersion`；历史 MR 使用完整崩溃标题和影响版本兼容匹配。
- 当前线上版本升级后，旧版本 merged MR 不再阻止重新分析同一问题。
- GitLab 共享状态是完成状态的权威来源。本机 `~/Library/Application Support/YCMathHarmony/agc-processed` 中的 `.mr-url` 或 `.json` 仅在未执行 GitLab 查询的兼容流程中使用，不得覆盖 GitLab 的未处理或已关闭状态。`agc-attempts` 中的部分失败记录不算完成，仍按失败阻断流程停止。
- GitLab 查询失败时直接停止并发送飞书中断通知，避免在共享状态未知时重复修复。
- 实际目标排名写入 `/tmp/agc_crash_fix_context.json` 的 `issueRank`，必须使用对应问题的 `stack` / `stackCandidates` 定位；堆栈缺失时脚本失败，禁止按标题猜测。
- Top 5 全部处于修复中、已修复待发版或已通知跳过时发送飞书汇总并停止，不创建新的分支、worktree 或 MR。

如果抓取失败，打开 debug 模式把原始 JSON 抓下来（用于我适配页面/接口形态）：

```bash
node ~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/agc_fetch_top_issues.mjs \
  --url "<AGC_URL>" \
  --days 7 \
  --top 5 \
  --debug-dir "/tmp/agc_debug"
```

## 定位建议（从堆栈到代码检索）

- **优先级 1：文件名 + 行号**
  - 例如堆栈里出现 `Foo.ets:123`，直接打开对应文件并查看附近逻辑。
- **优先级 2：类名 / 方法名**
  - 取 top frame 的方法名（例如 `LoginPageB.onClick`），在仓库里全文检索。
- **优先级 3：异常关键词**
  - 例如 `NullPointerException` / `TypeError` / `Index out of range`，配合业务模块关键词缩小范围。

本地快速检索示例（任选其一）：

```bash
rg -n "LoginPageB" .
rg -n "onClick" features/login
rg -n "NullPointerException|TypeError" .
```

## 分支命名建议

- `fix/huawei-crash/<短摘要>`
- `fix/crash/<短摘要>`

> 不要把个人信息/设备信息写进分支名或提交信息。

## Commit 信息规范（与团队规则对齐）

提交信息遵循 Conventional Commits，并使用简体中文：

- `fix(<范围>): <中文描述>`
- `feat(<范围>): <中文描述>`
- `refactor(<范围>): <中文描述>`
- `chore(<范围>): <中文描述>`

示例：
- `fix(login): 修复华为 AGC 崩溃（空指针）`
- `fix(player): 修复崩溃（url 为空时兜底）`

## MR 标题/描述模板

标题建议与 commit 对齐（便于回溯）：
- `fix(<范围>): <中文简述>`

描述模板（建议直接复制并填空）：

```markdown
## 背景
- 华为 AGC 崩溃：<异常类型> / <top frame>
- 影响版本：<versionName> (<versionCode>)
- 影响范围：<次数/用户数/机型/系统版本（可选）>
- 关联链接：<AGC 崩溃链接（如可粘贴）>

## 根因
- <一句话说明根因>

## 修复
- <修复点 1（尽量可定位到文件/模块）>
- <修复点 2>

## 风险评估
- <风险点/回滚策略（如有）>

## 测试计划
- [ ] <自测点 1>
- [ ] <自测点 2>
```

## 飞书群机器人消息模板

消息正文模板：

```text
[线上崩溃修复] <中文标题>
MR: <MR_URL>
AGC崩溃详情: <agcDetailUrl>
分支: <branch>
目标分支: develop
影响版本: <versionName>(<versionCode>)
崩溃摘要: <异常类型> / <top frame>
测试要点: <...>
```

`feishu_webhook_post.sh` 会将 `AGC崩溃详情` 行转换成交互卡片中的“打开 AGC 崩溃详情”按钮，正文不会展示完整长链接；不含该行的通知仍发送普通文本消息。

Top 5 全部已处理汇总（`notify_all_processed.sh`）改用卡片 JSON 2.0 原生 `table` 组件，通过 `feishu_webhook_post.sh --card-file` 发送；不要再拼 Markdown `|` 表格。

## 脚本说明

### 1) 创建 GitLab MR：`gitlab_create_mr.sh`

优先走 `glab mr create`；如果本机没有 `glab`，则用 GitLab API 创建 MR。

必需：
- 本地已 `git push -u origin HEAD`
- 已登录 `glab`，或配置 `GITLAB_TOKEN` / macOS Keychain 服务 `YCMathHarmony GitLab Token`

用法：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/gitlab_create_mr.sh \
  --target develop \
  --title "fix(login): 修复华为崩溃" \
  --description-file "/tmp/mr.md"
```

### 2) 飞书 webhook：`feishu_webhook_post.sh`

必需：
- 配置 `FEISHU_WEBHOOK_URL` 或 macOS Keychain 服务 `YCMathHarmony Feishu Webhook`
- 崩溃率通知需配置 `FEISHU_CRASH_WEBHOOK`

用法：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/feishu_webhook_post.sh --text "hello"
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/feishu_webhook_post.sh --crash-webhook --text "版本号: 7.111.0"
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/feishu_webhook_post.sh --card-file /tmp/agc_all_processed_card.json
```

中间失败和重试不发飞书。整次任务确定停止、且还没有结果通知时，使用 `FEISHU_WEBHOOK_URL`：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/notify_skill_blocked.sh \
  --reason "线上 tag TAG_V7.1.0 不存在，无法以崩溃版本为基线分析" \
  --stage "prepare_crash_fix" \
  --context /tmp/agc_crash_fix_context.json
```

已由 `notify_crash_workflow.sh` / `notify_all_processed.sh` 发送过的同一停止点不要再发一遍。

## HAR 跨仓映射

映射文件位于 `~/.cursor/skills/hm-huawei-crash-mr-feishu/har-repositories.json`。每个外部 HAR 使用一个条目：

```json
{
  "schemaVersion": 1,
  "repositories": [
    {
      "key": "okhttpnet",
      "packages": ["@yangcong/okhttpnet"],
      "stackPatterns": ["oh_modules/@yangcong/okhttpnet"],
      "gitUrl": "git@gitlab.example.com:harmony/okhttpnet.git",
      "projectPath": "harmony/okhttpnet",
      "localRepoPath": "../okhttpnet",
      "targetBranch": "develop",
      "modulePath": ".",
      "packageFile": "oh-package.json5",
      "readmeFile": "README.md",
      "changelogFile": "CHANGELOG.md",
      "buildCommand": "/Applications/DevEco-Studio.app/Contents/tools/hvigor/bin/hvigorw assembleHar --no-daemon",
      "artifactPath": "build/default/outputs/default/okhttpnet.har"
    }
  ]
}
```

- `key`：Skill 内唯一、用于分支和 worktree 的无敏感标识。
- `packages`：主工程依赖包名；至少一个，且只能配置团队维护的 `@yangcong/` 包。
- `stackPatterns`：可选，堆栈中用于识别该 HAR 的稳定文本。
- `gitUrl` / `projectPath`：Git clone 地址及 GitLab API project path。
- `localRepoPath`：可选，相对于主工程根目录的同级仓库路径，格式为 `../<仓库目录>`。目录不存在时自动从 `gitUrl` 克隆到该位置；未配置时按 `gitUrl` 仓库名克隆到主工程同级目录。
- `modulePath`：用于判断未合并 MR 是否修改同一模块；单模块仓库填 `.`。
- 文档、版本文件、构建产物路径必须是仓库内相对路径。
- HAR 在主工程中的依赖声明不写入映射。Skill 分别基于 `TAG_V<线上版本>` 只读 worktree 和当前 develop 修复 worktree 扫描全部 `oh-package.json5`，按 `packages[0]` 动态查找并去重，明确输出线上依赖版本与当前 develop 版本；未找到依赖时停止修复。

校验和解析：

```bash
node ~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/har_registry.mjs validate
node ~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/har_registry.mjs resolve \
  --package "@yangcong/okhttpnet"
```

映射缺失时禁止猜测仓库，使用 `notify_crash_workflow.sh --type mapping-missing` 通知飞书。

不以 `@yangcong/` 开头的 HAR 不得加入映射或修改源码。先尝试在主工程或直接调用方通过参数、边界、生命周期保护及可验证的降级方案规避；无法安全规避时：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/notify_crash_workflow.sh \
  --type external-har \
  --context "/tmp/agc_crash_fix_context.json" \
  --reason "<第三方包名、根因及无法在宿主侧规避的原因>" \
  --solution "<升级或替换建议、维护方反馈信息、临时方案和验证思路>"
```

该流程只记录跳过并在最终飞书中带上摘要，不单独发飞书，不创建第三方 HAR 或主工程 MR，也不写完成 marker。

## 单 HAR 跨仓执行

准备 HAR worktree：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/prepare_har_fix.sh \
  --repo-key "okhttpnet" \
  --module-scope "." \
  --app-module-scope "commons/bridge"
```

该命令先通过 GitLab API 检查 HAR 与主工程同模块 open MR。路径相交时发送飞书通知并退出；其他模块的 MR 不阻断。随后检查本地 HAR 仓库：若存在 staged、unstaged 或 untracked 文件，输出 `BLOCK_REASON`、`HAR_REPO_PATH` 和未提交文件后停止，Skill 必须在当前 Cursor 对话中说明原因，不得自动清理用户仓库。同一崩溃尚未推送的 skill worktree 和 `fix/huawei-crash/` 本地分支会被强制删除后再创建；远端已有该分支时不删除并停止。仓库干净时 fetch 远端目标主分支，并从最新 `origin/<targetBranch>` 创建修复 worktree。

版本规则：

```bash
# 普通 Bug/功能：2.4.5 → 2.5.0
node ~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/har_version.mjs apply \
  --file "<HAR_WORKTREE>/oh-package.json5" \
  --context "/tmp/agc_crash_fix_context.json"

# 对外 API 或大版本变化：2.4.5 → 3.0.0
node ~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/har_version.mjs apply \
  --file "<HAR_WORKTREE>/oh-package.json5" \
  --api-change \
  --context "/tmp/agc_crash_fix_context.json"

# 把主工程全部有效声明更新为正式版本
node ~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/har_version.mjs update-app-dependencies \
  --root "<APP_WORKTREE>" \
  --package "@yangcong/okhttpnet" \
  --value "2.5.0"
```

必须同步更新 CHANGELOG 和 README。README 无 API 变化时只调整版本号；有公共 API 变化时同步更新签名和示例。

联合验证：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/verify_har_integration.sh \
  --context "/tmp/agc_crash_fix_context.json"
```

脚本构建 HAR、记录 checksum、临时替换主工程依赖、清理 `oh_modules` 与 gitignored lock、重新解析依赖并执行 Debug HAP 构建。退出时恢复正式依赖声明并清除本地 HAR 缓存，禁止提交 `file:/` 绝对路径。

交付：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/deliver_cross_repo_fix.sh \
  --context "/tmp/agc_crash_fix_context.json" \
  --har-description "/tmp/agc_har_mr_description.md" \
  --app-description "/tmp/agc_app_mr_description.md"
```

交付顺序为 HAR MR → 主工程 MR。任一步失败只发飞书通知，不回滚、不重试、不写完成 marker；下次执行重新分析。两个 MR 都创建成功后写入：

```text
~/Library/Application Support/YCMathHarmony/agc-processed/<issueHash>.json
```

部分失败会另存非完成状态到 `agc-attempts/<issueHash>.partial.json`。下次执行重新抓取并分析该崩溃后，会把已成功 MR 和失败阶段再次通知飞书并停止，等待人工处理；该文件不表示任务完成。

## 链式 HAR 与人工接管

只有一次修复必须修改两个以上相互依赖 HAR 时才停止：

```bash
~/.cursor/skills/hm-huawei-crash-mr-feishu/scripts/notify_chain_har.sh \
  --repo-key "har-a" \
  --repo-key "har-b" \
  --reason "<依赖链和根因>" \
  --solution "<建议修改顺序和方案>"
```

该流程只通知飞书，不修改代码、不创建 MR、不标记完成。调用栈经过多个 HAR、但实际只修改一个 HAR 时继续正常自动修复。

