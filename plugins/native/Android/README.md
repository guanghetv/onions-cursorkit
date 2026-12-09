# 洋葱 Android Skill（nativeskills/Android）

本目录是洋葱 Android 相关 Cursor Skills 的**现行维护位置**（由原 `YC-Android_Skill` 迁入）。  
同一台电脑上的多个 Android 项目共享这里的 Agent 能力，而不是把 Skills 散落在各业务项目里。

> 旧仓库 `YC-Android_Skill` 已废弃，请只在 **nativeskills** 仓库的 `Android/` 维护。

## 目录结构

```text
nativeskills/
  Android/
    skills/              # Cursor 个人全局 Skills 的来源目录
    rules/               # 团队规则沉淀，按需复制到项目 .cursor/rules/
    scripts/             # 安装、更新、诊断、Multica 同步脚本
    android-base-info/   # 安卓基础信息（如缺陷自动修仓库路由表）
    README.md
```

每个 Skill 目录必须包含 `SKILL.md`，例如：

```text
Android/skills/onion-network/SKILL.md
Android/skills/yc-webview-android/SKILL.md
```

## 脚本怎么执行

**统一在仓库根目录 `nativeskills/` 下执行**（脚本文件仍在 `Android/scripts/`，位置不变）。

```bash
cd /path/to/nativeskills
```

| 脚本 | 命令 | 作用 |
|------|------|------|
| `install.sh` | `./Android/scripts/install.sh` | 仓库 → Cursor：把 `Android/skills/*` 同步到 `~/.cursor/skills`，并写入来源标记 |
| `install.sh` | `./Android/scripts/install.sh --replace-existing` | 同上，但会覆盖同名冲突项（确认后再用） |
| `pull-from-cursor.sh` | `./Android/scripts/pull-from-cursor.sh` | Cursor → 仓库：把本仓库管理的 Cursor Skill 拉回 `Android/skills` |
| `pull-from-cursor.sh` | `./Android/scripts/pull-from-cursor.sh --dry-run` | 只预览会拉回哪些 Skill，不写文件 |
| `update.sh` | `./Android/scripts/update.sh` | `git pull` 更新 nativeskills 后，再执行 install + doctor |
| `doctor.sh` | `./Android/scripts/doctor.sh` | 检查仓库与 `~/.cursor/skills` 是否一致 |
| `sync-to-multica.sh` | `./Android/scripts/sync-to-multica.sh --dry-run` | 预览同步到 Multica 的动作，不写远端 |
| `sync-to-multica.sh` | `./Android/scripts/sync-to-multica.sh` | 把 `Android/skills` 同步到 Multica，并挂到 Android 迭代 bug 修复智能体 |

### 方向对照

```text
仓库 Android/skills  --install / update-->  ~/.cursor/skills
~/.cursor/skills     --pull-from-cursor-->  仓库 Android/skills
仓库 Android/skills  --sync-to-multica-->   Multica
```

### 来源标记

`install.sh` 同步后，每个 Skill 会带标记文件：

```text
~/.cursor/skills/<skill-name>/.yc-android-skill-source
```

其中 `repo` / `source` 指向当前 `nativeskills/Android`。  
`pull-from-cursor.sh` **只处理**标记指向本目录的 Skill；其它 Skill 不会动。

### doctor 输出含义

- `OK`：已由本目录管理，且与仓库一致
- `STALE`：已由本目录管理，但内容不一致，需要重新同步
- `MISSING`：尚未安装到 `~/.cursor/skills`
- `CONFLICT`：目标已有同名目录/链接，但不是本目录管理的 Skill

遇到 `CONFLICT` 时不会自动覆盖；确认后执行：

```bash
./Android/scripts/install.sh --replace-existing
```

### Multica 说明

- 需本机已登录可用的 `multica` CLI
- 全量同步、同名 update 接管、附属文件 upsert
- 不删除 Multica 上其它 Skill；Agent 只用追加挂载
- 可用环境变量 `MULTICA_BUGFIX_AGENT_ID` 覆盖目标智能体

### 自定义 Cursor Skills 目录

```bash
CURSOR_SKILLS_DIR=/path/to/skills ./Android/scripts/install.sh
CURSOR_SKILLS_DIR=/path/to/skills ./Android/scripts/doctor.sh
CURSOR_SKILLS_DIR=/path/to/skills ./Android/scripts/pull-from-cursor.sh
```

## 安卓基础信息

```text
Android/android-base-info/repo-registry.yaml
```

说明见 `android-base-info/README.md`。

## 团队维护方式

- 通用 Android 约定放在 `Android/skills/`。
- 业务项目强绑定规则，放到对应项目的 `.cursor/rules/`，不要放进全局 Skill。
- 修改 Skill 走 Git 分支和代码评审（在 **nativeskills** 仓提交）。
- 若先在 Cursor 全局目录改了 Skill，及时执行 `./Android/scripts/pull-from-cursor.sh` 拉回再提交。
- `SKILL.md` 保持简洁；详细资料放同目录 `reference.md`。
- `description` 要写清楚触发场景，避免过泛。

## 注意事项

- `update.sh` 拉取的是整个 **nativeskills** 仓库；Android Skill 更新后，所有使用这些全局 Skill 的项目都会受影响。
- 直接改 `~/.cursor/skills/<skill-name>` 可能在下次 `install`/`update` 时被覆盖；需保留时先 `pull-from-cursor`。
- `rules/` 不自动安装为全局规则；需要时复制到项目 `.cursor/rules/`。
- 若 Cursor 未立刻识别新 Skill，重载窗口或重启 Cursor。
