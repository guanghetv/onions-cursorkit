# 子库发版工作流

执行任一步前先完成 `SKILL.md`「门禁」。脚本 CLI 默认 dry-run；**Agent 使用本 skill 时一律加 `--execute`，禁止向用户二次确认后再打 Tag。**

产线与 specs 见 [lines.md](lines.md)。

---

## 发版 `/publish-pod`（`publish.py`）

对齐 proj_slave `/publish/version`。

### 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--name` | 是 | pod 名或 `name_aliases` 别名 |
| `--branch` | 是 | 源分支；拉 podspec 与打 tag 的 ref |
| `--tag` | 是 | 目标版本（写入 podspec / tag / specs 路径） |
| `--line` | 否 | 默认 `middleschool` |
| `--project-id` | 否 | 省略则在该产线 `groups` 内按 **解析后** pod 名查找 |
| `--execute` | 否 | 写入；默认只出计划 |
| `--json` | 否 | JSON 计划（不含 podspec 全文） |

### 步骤

1. 加载 `config/lines.json` → `get_line` → `resolve_pod_name` / `resolve_specs_project_id`
2. 解析 `project_id`（显式或 `find_project_in_groups`）
3. `get_raw_file`：`{pod}.podspec` @ `--branch`
4. `bump_podspec_version` → 记录 `podspec_needs_update`
5. `file_exists`：`{pod}/{tag}/{pod}.podspec` @ specs `master`  
   - 已存在 → **失败 exit 1**（不覆盖）
6. **dry-run**：打印计划（`actions`）→ exit 0
7. **execute**：
   - 若需更新：`commit_actions` update 子库 podspec
   - `create_tag(project_id, tag, branch)`
   - specs 仓库 `commit_actions` **create** 上述路径（branch=`master`）

### 非原子失败

`--execute` **非事务**：中途失败可能留下部分状态（例如已更新 podspec 但未打 tag，或已打 tag 但 specs 未创建）。遇中断或非 0 退出时，到 GitLab 核对子库分支 / tag / specs 路径后再决定重试或手工补齐；勿盲目重复 `--execute`。

### 计划字段（示例）

```json
{
  "line": "middleschool",
  "pod_name": "YCFoo",
  "project_id": 1,
  "branch": "develop",
  "tag": "1.2.3",
  "specs_project_id": 175,
  "podspec_needs_update": true,
  "specs_path": "YCFoo/1.2.3/YCFoo.podspec",
  "actions": ["update_podspec", "create_tag", "push_specs"]
}
```

`podspec_needs_update` 为 false 时，`actions` 不含 `update_podspec`。

### 命令示例

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/publish.py \
  --name YCFoo --branch develop --tag 1.2.3

python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/publish.py \
  --name UpdateVersionComponent --branch develop --tag 2.0.0 \
  --line middleschool --json
```

---

## 集成 `/integrate-pod`（`integrate.py`）

对齐 proj_slave 主工程 Podfile 版本合入。只改已有 `pod` / `binary_pod` 行，**不会**自动新增依赖行。

### 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--name` | 是 | pod 名或 `name_aliases` 别名 |
| `--tag` | 是 | 目标版本（写入 Podfile 版本串） |
| `--branch` | 是 | 主工程分支（拉取 / 提交 Podfile） |
| `--line` | 否 | 默认 `middleschool`；决定 `host_project_id` / `host_podfile_path` |
| `--execute` | 否 | 写入；默认只出计划 + diff 摘要 |
| `--json` | 否 | JSON 计划（不含 Podfile 全文） |

### 步骤

1. 加载 `config/lines.json` → `get_line` → `resolve_pod_name`
2. 读取产线 `host_project_id` + `host_podfile_path`
3. `get_raw_file`：Podfile @ `--branch`
4. `update_podfile_version` → `status`：`updated` / `unchanged` / `missing`
5. **退出码**：
   - `missing` → **exit 2**（提示先手加）
   - `unchanged` → **exit 0**（提示无需更新）
   - `updated` dry-run → **exit 0**（打印 diff 摘要）
6. **execute**：`commit_actions` update 主工程 Podfile → exit 0

### 计划字段（示例）

```json
{
  "line": "middleschool",
  "pod_name": "YCFoo",
  "host_project_id": 216,
  "host_podfile_path": "Podfile",
  "branch": "preRelease",
  "tag": "1.2.3",
  "status": "updated",
  "actions": ["update_podfile"]
}
```

`status` 为 `unchanged` / `missing` 时，`actions` 为空。

### 命令示例

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/integrate.py \
  --name YCFoo --tag 1.2.3 --branch preRelease

python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/integrate.py \
  --name YCFoo --tag 1.2.3 --branch preRelease --line middleschool --json

python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/integrate.py \
  --name YCFoo --tag 1.2.3 --branch preRelease --execute
```

---

## 批量合并 `/merge-pod`（`merge.py`）

对齐 proj_slave 批量 merge：串行每仓建 MR → accept。默认 dry-run。

### 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--source` | 是 | 源分支 |
| `--target` | 是 | 目标分支 |
| `--project-id` | 否* | 可重复；显式仓库列表 |
| `--group` | 否* | 产线 `groups` 键（如 `business`）；列出该组全部项目 |
| `--line` | 否 | 默认 `middleschool`（解析 `--group`） |
| `--execute` | 否 | 创建并 accept MR；默认只校验分支 |
| `--fail-fast` | 否 | 遇 `error` / `conflict` 立即停止后续仓 |
| `--json` | 否 | JSON 输出结果列表 |

\* 须提供 `--project-id`（至少一个）或 `--group`；同时给时以 `--project-id` 为准。

### 步骤（每仓串行）

1. `get_branch` 源 / 目标；缺失 → `error`
2. **dry-run**：记录将 `create_mr` + `accept_mr` → `ok`
3. **execute**：
   - `create_merge_request`；**409** → `parse_existing_mr_iid` 取已有 iid
   - `accept_merge_request`
   - 405 → `noop`（WIP / 无差异）；406 → `conflict`；其它非 2xx → `error`
4. 默认继续下一仓；`--fail-fast` 遇失败即停
5. 任仓 `error` / `conflict` → 总 exit **1**

### 命令示例

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/merge.py \
  --source feat/x --target develop --project-id 1 --project-id 2

python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/merge.py \
  --source feat/x --target develop --group business --line middleschool --json

python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/merge.py \
  --source feat/x --target develop --project-id 1 --execute --fail-fast
```

---

## 批量建分支 `/create-pod-branch`（`create_branch.py`）

对齐 proj_slave 批量建分支：串行 `POST .../repository/branches`。默认 dry-run。

### 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--branch` | 是 | 新分支名 |
| `--ref` | 是 | **基线分支名**（经 `get_branch` 校验；须为已有分支，不支持任意 commit SHA） |
| `--project-id` | 否* | 可重复 |
| `--group` | 否* | 产线 `groups` 键 |
| `--line` | 否 | 默认 `middleschool` |
| `--execute` | 否 | 真正创建；默认只校验基线分支 |
| `--json` | 否 | JSON 输出 |

\* 同 merge：`--project-id` 或 `--group`。

### 步骤（每仓串行）

1. `get_branch(--ref)`；分支不存在或不可用 → `error`
2. 目标 `--branch` 已存在 → `noop`
3. **dry-run**：计划 create → `ok`
4. **execute**：`create_branch`；成功 → `ok`；已存在竞态 → `noop`
5. 任仓 `error` → exit **1**

### 命令示例

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/create_branch.py \
  --branch release/x --ref master --project-id 1

python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/create_branch.py \
  --branch release/x --ref master --group business --line middleschool --execute
```

---

## Autopublish `/autopublish_ycpod`（`autopublish.py`）

Cursor 斜杠命令：插件 `commands/autopublish_ycpod.md`（`/autopublish_ycpod`）。脚本仍为 `autopublish.py`。

本地 Podfile 中 `:path` 依赖的一键发版编排。CLI 默认 dry-run；**Agent 触发 `/ycmath-pod-slave-release` / `/autopublish_ycpod` 时直接 `--execute`**，对子库 git / GitLab 写入并写回主工程 Podfile（**永不** git commit 主仓）。

### 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--podfile` | 否 | 默认 `cwd/Podfile` |
| `--line` | 否 | 默认 `middleschool`；传给底层 `publish` |
| `--name` | 否 | 可重复；仅处理指定 `:path` pod；默认全部 |
| `--host-project-file` | 否 | 探测 `MARKETING_VERSION` 的 pbxproj（相对主仓根） |
| `--bump` | 否 | `patch` / `minor`；仅覆盖**中台**库启发式 |
| `--execute` | 否 | 子库 commit/push/publish + 写回 Podfile |
| `--json` | 否 | JSON 输出计划/结果 |

Token 与 `publish` 相同：环境变量或 `config/gitlab.json`；dry-run 亦需可建 `GitLabClient`。

### 分类

`classify_pod`：名称含 `YCPlatform` → `platform`（中台），否则 → `business`（业务）。

### 版本规则摘要

| 类型 | 规则 |
|------|------|
| 业务 `business` | 先检查本地 tag ∪（可选）远端 tag 的历史格式：多数为 `7.x.0.N` 时按主工程三段 `H` 生成 `H.N`；否则取最新三段式 Tag 升 minor（如 `2.54.1` → `2.55.0`）；无三段式 Tag 时以 podspec 为 base |
| 中台 `platform` | 取最新三段 tag 为 base；**无上一 tag** 时 base 取本地 `{name}.podspec` 的 `s.version` / `spec.version`（不跑空树 diff），再 `patch` / `minor` bump |
| 中台启发式 | 无上一 tag 或无增量 diff → **强制发版 patch**；文件≥8 / 增删≥400 / 路径含 Public\|Protocol\|API → minor；否则 patch |
| `--bump` | 仅中台；强制 `patch`/`minor`，忽略启发式 |

### 流水线

1. 扫描 Podfile `:path` → `LocalPodRef` 列表（可按 `--name` 过滤）
2. 若含业务库：从 pbxproj（或已解析）取 `host_version`，供采用 `7.x.0.N` 历史格式的库使用
3. 每库计划：当前分支、拟 tag、`bump_level` / `bump_reason`、Podfile rewrite 行
4. **dry-run**：打印计划 → exit 0（有计划错误项仍 exit 0，项内 `status=error`）
5. **execute**（逐库）：
   - dirty 则在当前分支本地 commit
   - 当前分支为 `main` / `master` 时直接打 Tag；否则直接在当前功能分支打 Tag，禁止 checkout 或合入 `main` / `master`
   - 本地 bump podspec（若需）→ `git push`
   - 复用 `build_publish_plan` + `execute_publish`（tag + specs）
6. 全部成功项一次 `rewrite_path_to_version` 写回 Podfile；**不** commit 主仓
7. 任库失败 → 总 exit 1（已成功库的 tag/specs 可能已落下）

### 计划字段（示例）

```json
{
  "line": "middleschool",
  "host_version": "7.115.0",
  "pods": [
    {
      "name": "YCFoo",
      "kind": "business",
      "path": "/abs/path/YCFoo",
      "branch_action": "direct_tag",
      "tag": "7.115.0.1",
      "bump_level": "business",
      "bump_reason": "历史 Tag 采用 7.x.0.N，基于 host 7.115.0",
      "publish_branch": "feature/x",
      "podfile_rewrite": "pod 'YCFoo', '7.115.0.1'",
      "status": "planned",
      "error": null
    }
  ]
}
```

execute 后成功项 `status=ok`；另含 `podfile_rewritten`（已改写的 pod 名列表）。

### 命令示例

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/autopublish.py

python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/autopublish.py \
  --name YCPlatformFoo --bump minor --json

python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/autopublish.py --execute
```
