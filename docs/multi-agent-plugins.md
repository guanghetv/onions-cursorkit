# 多 Agent 插件分发

以 `plugins/<name>/skills/` 为业务正文（外加 `commands/`、`mcp.json`）。带 `alwaysApply`、`globs` 或 `ruleBody` 的 skill 由 `packaging sync` 生成 `plugins/**/rules/*.mdc` 与根目录 `skills.sh.json`。再投影到 Claude Code、Pi、OpenCode、Gemini，并打包 [Agent Plugins 1.0](https://agent-plugins.org/specification)。

**Codex** 可加载 `agent-plugins/<name>/`，也可导入根级 `.claude-plugin/marketplace.json`。仓库不再维护 `codex-plugins/`。

## 两条安装路径

| 路径 | 命令 | 得到什么 |
|------|------|----------|
| 完整插件 | 各端 marketplace | skills、Cursor 生成的 rules、commands、MCP |
| 通用 skill | `npx skills add https://gitlab.yc345.tv/backend/cursorkit.git --skill <name>` | 按需 skill。没有 Cursor `alwaysApply` |

`skills.sh.json` 由 sync 生成，把 `paths` 指到每个插件的 `skills/`，供 skills CLI 发现。

## Agent 维护契约（方案 1：生成物入库）

生成目录**提交进 Git**，方便直接安装；它们不是第二份规范源。

- **只手改** `plugins/<name>/` 的 skills、commands、scripts、references、mcp，以及 Cursor 的 `.cursor-plugin/plugin.json`。
- **禁止手改** `plugins/**/rules/*.mdc`、根目录 `skills.sh.json`、`claude-plugins/`、`pi-plugins/`、`opencode-plugins/`、`gemini-plugins/`、`agent-plugins/`，以及根目录 `.claude-plugin/marketplace.json`。需要端差异时改 `packaging/adapters/`，再 `sync`。
- 改源后必须 `python3 packaging/cli.py sync --plugin <name>`，再 `check`。CI 的 `packaging check --all` 会因 `packaging/locks/` 漂移失败。
- 同一事实不要在生成目录再写一遍。发现生成物与源不一致时，以 `plugins/` 的 skills 为准并重新 sync，不要反向把生成物合并回源。

本文件与仓库根 `AGENTS.md`、`.trellis/spec/backend/directory-structure.md`、`docs/add-a-plugin.md` 口径一致。

## Marketplace 平行布局（对齐 cursor/plugins）

官方 [cursor/plugins](https://github.com/cursor/plugins) 在仓库根同时放：

- `.cursor-plugin/marketplace.json`
- `.claude-plugin/marketplace.json`

本仓库同样采用**根级平行 marketplace**：

| 文件 | 指向 |
|------|------|
| `.cursor-plugin/marketplace.json` | `plugins/<name>/`（`pluginRoot: plugins`） |
| `.claude-plugin/marketplace.json` | `./claude-plugins/<name>/`（Claude 专用投影：skills、commands、`.claude/rules`、MCP） |

Codex / ChatGPT Enterprise 可直接 Import 该 Claude marketplace（见 [plugin-management](https://learn.chatgpt.com/zh-Hans/docs/enterprise/plugin-management)）。

## 构建

在仓库根执行：

```bash
python3 packaging/cli.py sync --all
python3 packaging/cli.py check --all
python3 packaging/cli.py pack --agent agent-plugins --plugin onion-sdd
```

过滤示例：

```bash
python3 packaging/cli.py sync --agent claude --plugin common
python3 packaging/cli.py check --agent gemini --plugin onion-sdd
```

源 skill / command / script / references / mcp 变更后必须先 `sync`（会重写生成的 rules 与 `skills.sh.json`），否则 `check` 因锁或正文漂移失败。插件包内不放 `source-lock.json`。

## 组件投影

| 来源 | Claude | Pi | Gemini | OpenCode | Agent Plugins |
|------|--------|----|--------|----------|----------------|
| `skills/` | `skills/` | `skills/` | `skills/` | `skills/` | `skills/` |
| 生成的 `rules/` | 不投影（规则已是源 skill） | 不投影（规则已是源 skill） | 不投影（规则已是源 skill） | 不投影（规则已是源 skill） | 不投影（规则已是源 skill） |
| `commands/` | `commands/*.md` | `prompts/*.md` | `commands/*.toml` | `commands/*.md` | `skills/<命令名>/` |

## 产出目录

| 端 | 目录 | 安装提示 |
|----|------|----------|
| Claude Code | `claude-plugins/` | 符合 [官方插件布局](https://code.claude.com/docs/zh-CN/plugins/create)；校验：`claude plugin validate ./claude-plugins/<name>` |
| Agent Plugins | `agent-plugins/` | `pack --agent agent-plugins`。根目录 `plugin.json`，仅 `skills/` 与可选 `mcp.json`。Cursor / Codex 直接加载该目录 |
| Codex | `agent-plugins/` 或 Claude marketplace | 优先加载 Agent Plugins 目录；企业端也可 Import `.claude-plugin/marketplace.json` |
| Pi | `pi-plugins/` | `pi install ./pi-plugins/<name>` |
| OpenCode | `opencode-plugins/` | `opencode.json` 的 `plugins` 引用 `./opencode-plugins/<name>` |
| Gemini | `gemini-plugins/` | `gemini extensions install ./gemini-plugins/<name>` |

各端根目录 README 含更具体说明。

## Cursor 隔离

- 非 Cursor 包**不得**写入 `.cursor-plugin/marketplace.json`
- 各端投影目录不得包含 `.cursor-plugin/plugin.json`
- Cursor 现有安装路径与 marketplace 行为保持不变

## 测试

```bash
python3 -m unittest packaging.tests.test_packaging -v
```

## 带债项

真实 Claude / Codex / Pi / OpenCode / Gemini CLI 安装冒烟未在 CI 中执行；静态 `check` 与单元测试为门禁。Codex 侧 `commands/` → skills、MCP 限制见 OpenAI Claude 插件提交流程，未在本仓库做额外投影清洗。规则不通过 hooks 注入。
