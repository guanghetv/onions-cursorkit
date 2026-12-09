---
name: ios-meegle-bugfix
description: >-
  Batch-fixes iOS Meegle/飞书项目 defects whose titles contain [I] or 【I】 (default
  view UMuTxtRVR in ycapp), locating code in YCMath-iOS / onionTeacher-iOS /
  onionschool-ios or YCLibrary pods (auto-clones from gitlab.yc345.tv/ios or
  teacher/iOS when local repos are missing), branching from preRelease (apps) or
  master/main (libs), then commit, push, and open GitLab MR. Use whenever the
  user pastes a Feishu issue/view link, asks to fix iOS bugs tagged [I]/【I】,
  or says 修 iOS 缺陷 / Meegle bugfix / 批量修【I】bug — even if they do not
  name this skill.
---

# iOS Meegle【I】缺陷批量修复

从飞书项目缺陷视图拉取标题含 `[I]` / `【I】`、状态为「待修复」的 iOS bug，在对应主工程或 `YCLibrary` 子库中修复，并完成 **commit → push → GitLab MR**。

**使用说明（给人看）**：[README.md](README.md)。本文档是 Agent 执行规范。

依赖本机 [meegle](~/.claude/skills/meegle/SKILL.md) CLI；业务命令前先过 Auth Guard。

## 路径与仓库

**本机配置**：编辑 skill 目录下的 [`config.local.json`](config.local.json)（模板见 [`config.example.json`](config.example.json)）。说明见 [references/config.md](references/config.md)。

| 角色 | 解析优先级（高 → 低） |
|------|----------------------|
| 主工程根 `$IOS_ROOT` | 对话指定 → `config.local.json` 的 `ios_root` → 环境变量 `IOS_ROOT` → `$HOME/Desktop/iOS` |
| 子库根 `$YCLIBRARY_ROOT` | 对话指定 → `config.local.json` 的 `yclibrary_root` → 环境变量 `YCLIBRARY_ROOT` → `$HOME/Desktop/YCLibrary` |
| 默认视图 | `config.local.json` 的 `default_project_key` / `default_view_id`（默认可为 `ycapp` + `UMuTxtRVR`） |
| GitLab 组 | https://gitlab.yc345.tv/ios 、 https://gitlab.yc345.tv/teacher/iOS |

开始任务时先 Read `config.local.json`（不存在则用 example + 默认值）。

**本地找不到仓库时**：按 [references/clone-repos.md](references/clone-repos.md) 从上述两组 clone（URL 表见 [references/clone-urls.tsv](references/clone-urls.tsv)），再继续修复。

App 映射见 [references/repo-map.md](references/repo-map.md)。字段 key 见 [references/meegle-fields.md](references/meegle-fields.md)。MR 见 [references/gitlab-mr.md](references/gitlab-mr.md)。

## 工作流总览

```
Task Progress:
- [ ] 0. Meegle Auth + URL/视图定位
- [ ] 1. 拉取并过滤【I】待修复列表
- [ ] 2. 逐条：读详情 → 定 App/仓库 → 建分支 → 改代码 → commit/push/MR
- [ ] 3. 汇总输出（成功 / 跳过 / 失败）
```

默认 **顺序处理** 全部命中缺陷；单条失败记入汇总后继续下一条（除非用户要求停）。

---

### 0. Auth 与入口

1. `meegle auth status --format json`；未登录则按 meegle Auth Guard 登录（`--host project.feishu.cn`）。
2. 用户给了 URL → **必须** `meegle url decode`（禁止手拆路径）：
   - `view_issue` / `view_*` → 用 `view_id` + `simple_name` 进步骤 1
   - `workitem_detail` → 只处理该条（仍要求标题匹配 `[I]`/`【I】`）
   - 其他 kind → 按 meegle `url-kinds` 拒绝或追问
3. `simple_name` → `meegle project search` 得权威 `project_key`。

无 URL 时默认：`project_key=ycapp`，`view_id=UMuTxtRVR`。

### 1. 拉取【I】待修复列表

```bash
meegle view get --view-id <VIEW_ID> --project-key <KEY> --page-num 1 --format json
# has_more 时继续翻页直到结束
```

过滤（全部满足）：

1. 标题匹配：`[\[【]\s*I\s*[\]】]`（兼容半角 `[I]` 与全角 `【I】`）
2. 状态名 = `待修复`
3. 可选增强：`bug_classification` = iOS（详情里校验；与标题冲突时以标题为准并在汇总中注明）

对每条记录至少拿到：`work_item_id`、标题。再 `workitem get` 拉修复所需字段（见 meegle-fields）。

向用户先输出清单（id / 标题 / App_name / 迭代 / 优先级），再开始改代码。

### 2. 逐条修复

对每条缺陷独立执行下列子步骤。

#### 2.1 读详情

必取：`name`、`priority`、`bug_classification`、`field_eb1e79`（App_name）、`field_e74640`（复现步骤）、`field_3c0df2`（预期）、`field_6ca273`（实际）、`planning_sprint`、描述（若有）。

#### 2.2 选仓库（含缺失即克隆）

1. 用 `App_name` → 主工程目录名（repo-map），拼到 `$IOS_ROOT/<Dir>`。
2. Pico / 洋葱星球-平板 / Mac桌面应用等 **不在** 三主工程内 → **跳过**并说明原因。
3. 若目标主工程目录不存在或不是 git 仓库 → **立即 clone**（clone-repos），不要改去猜带后缀的副本目录（除非用户指定）。
4. 根据复现步骤与代码检索判断改动在 **主工程** 还是 **`$YCLIBRARY_ROOT` 某 Pod**：
   - 主工程：打开对应 App 的 `Podfile`，若目标 Pod 仅有版本号，按需改成 `:path => '$YCLIBRARY_ROOT/<库>'` 再在子库改。
   - 子库：路径 `$YCLIBRARY_ROOT/<Pod名>`；缺失则查 `clone-urls.tsv` 或在 `ios` / `teacher/iOS` 组内搜索后 clone；文件夹有 `2`/`3` 后缀时以 Podfile `:path` 为准。

#### 2.3 建分支（门禁）

工作区必须干净（`git status --porcelain` 为空），否则跳过该条并提示。

**主工程基线：仅 `preRelease`**（用户口头指定其他基线时除外）。

```bash
git fetch origin
git checkout preRelease
git pull origin preRelease
# 门禁：git branch --show-current 必须为 preRelease（或用户指定基线）
```

**子库基线：** 优先 `master`；无 `master` 再用 `main`；两者都无则停止该条并询问。

分支名（主工程与子库同一习惯）：

```text
fix/<规划迭代>/<短描述>
```

- `<规划迭代>`：如 `7.113.0`；缺失则用 `unknown`
- `<短描述>`：英文短横线小写，反映问题；末尾可拼 `-<work_item_id>` 防冲突  
  例：`fix/7.113.0/help-center-title-7069076048`

```bash
git checkout -b fix/<迭代>/<短描述>
```

#### 2.4 改代码

- 最小改动；匹配仓库现有 OC/Swift 风格与命名。
- 需要本地联调时：主工程 Podfile 对相关 Pod 使用 `:path`，再 `pod install`（仅在确需编译验证时）。
- 不要提交无关文件、不要把 Podfile 里的私有 source 凭证写进文档或新文件。

#### 2.5 commit + push + MR

Commit 信息（简体中文，Conventional Commits）：

```bash
git add <相关文件>
git commit -m "$(cat <<'EOF'
fix(<scope>): <一句话说明>

Meegle: <work_item_id> <标题摘要>
EOF
)"
# YCMath-iOS 等仓库 commitlint：scope 必须小写（如 personcenter，不要用 personCenter）
git push -u origin HEAD
```

然后按 [gitlab-mr.md](references/gitlab-mr.md) 创建 MR：

- **target**：主工程 → `preRelease`；子库 → `master` 或 `main`（与基线一致）
- MR 标题/描述关联缺陷 id、复现与修复说明
- 本机无 `glab` 时用 GitLab push options 或 API；禁止假装已建 MR

可选：`meegle comment add` 把 MR 链接写回缺陷。**不要**自动流转「已解决」（除非用户明确要求）。

### 3. 汇总

对每条输出：

| 字段 | 内容 |
|------|------|
| id / 标题 | … |
| 仓库 / 分支 | … |
| MR | URL 或失败原因 |
| 状态 | 成功 / 跳过 / 失败 |

汇总后必须调用飞书机器人通知脚本，将每条缺陷的结果和 MR 地址发送到
`config.local.json` 的 `feishu_bot_webhook`：

```bash
python3 scripts/notify_feishu.py \
  --config config.local.json \
  --id "<work_item_id>" \
  --title "<标题>" \
  --status "<成功|跳过|失败>" \
  --repo "<仓库>" \
  --branch "<分支或->" \
  --mr "<MR URL 或失败原因>" \
  --note "<可选说明>"
```

通知失败不回滚已完成的修复、push 或 MR；在最终汇总中明确报告失败原因。

---

## 硬性约束

- 只处理标题带 `[I]`/`【I】` 且「待修复」的项（单条 detail URL 同规则）。
- 主工程默认基线 **preRelease**；子库 **master/main**。
- 交付物含 **远程分支 + MR**，不只本地改动。
- 本地缺仓库时必须从 `gitlab.yc345.tv/ios` 或 `teacher/iOS` 下载，禁止编造 Git 地址。
- 批量时一条失败不阻断其余；脏工作区不强制 stash（跳过并报告）。
- 每条处理结果必须发送至已配置的飞书机器人，内容包含状态和 MR 地址。
- 密钥、Pod private source 账号密码不得写入 skill 产物或提交内容。
