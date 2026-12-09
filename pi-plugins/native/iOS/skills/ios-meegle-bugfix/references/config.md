# 本地路径配置

## 文件

| 文件 | 用途 |
|------|------|
| [`config.example.json`](../config.example.json) | 模板，可提交 / 分享 |
| [`config.local.json`](../config.local.json) | **本机私有配置**，改这里即可 |

路径：skill 根目录，与 `SKILL.md` 同级：

```text
~/.cursor/plugins/local/ycmath-ios/skills/ios-meegle-bugfix/
├── SKILL.md
├── config.example.json
├── config.local.json          ← 改这个
└── references/
```

首次使用：复制示例再改路径。

```bash
cp ~/.cursor/plugins/local/ycmath-ios/skills/ios-meegle-bugfix/config.example.json \
   ~/.cursor/plugins/local/ycmath-ios/skills/ios-meegle-bugfix/config.local.json
```

## 字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `ios_root` | string | 主工程根目录（其下有 YCMath-iOS 等） |
| `yclibrary_root` | string | 子库根目录（YCLibrary） |
| `default_project_key` | string | 默认 Meegle 空间，默认 `ycapp` |
| `default_view_id` | string | 默认缺陷视图 ID |
| `app_base_branch` | string | 主工程建分支基线，默认 `preRelease` |
| `lib_base_branches` | string[] | 子库基线候选，按顺序取第一个存在的 |
| `feishu_bot_webhook` | string | 修复完成后接收结果和 MR 地址的飞书机器人 webhook |

路径支持 `~` 展开（如 `~/Desktop/iOS`）。

`feishu_bot_webhook` 属于本机敏感配置，只写入 `config.local.json`；模板、文档和提交中保持为空，不要分享真实地址。

## 解析优先级（高 → 低）

1. 当前对话里用户明确指定的路径 / 分支
2. `config.local.json`
3. 环境变量 `IOS_ROOT` / `YCLIBRARY_ROOT`
4. 默认：`$HOME/Desktop/iOS`、`$HOME/Desktop/YCLibrary`

Agent 开始任务时应 **Read** `config.local.json`（若存在）；不存在则读 `config.example.json` 作结构参考，再按上述优先级回落。
