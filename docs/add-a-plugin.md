# Add a plugin

Add a new plugin under `plugins/` and register it in `.cursor-plugin/marketplace.json`.

## 1. Create plugin directory

Create a new folder:

```text
plugins/my-new-plugin/
```

Add the required manifest:

```text
plugins/my-new-plugin/.cursor-plugin/plugin.json
```

Example manifest:

```json
{
  "name": "my-new-plugin",
  "displayName": "My New Plugin",
  "version": "0.1.0",
  "description": "Describe what this plugin does",
  "author": {
    "name": "Your Org"
  },
  "logo": "assets/cursor.png"
}
```

## 2. Add plugin components

Add only the components you need:

- `rules/` with `.mdc` files (YAML frontmatter required)
- `skills/<skill-name>/SKILL.md` (YAML frontmatter required)
- `agents/*.md` (YAML frontmatter required)
- `commands/*.(md|mdc|markdown|txt)` (frontmatter recommended)
- do not add `hooks/` to inject rules; write the rule as `skills/<skill-name>/SKILL.md`
- `mcp.json` for MCP server definitions
- `assets/cursor.png` for marketplace display

## 3. Register in marketplace manifest

Edit `.cursor-plugin/marketplace.json` and append a new entry:

```json
{
  "name": "my-new-plugin",
  "source": "my-new-plugin",
  "description": "Describe your plugin"
}
```

`source` is the plugin directory name under `metadata.pluginRoot` (`plugins` in this repository).

## 4. Validate

```bash
node scripts/validate-template.mjs
```

Fix all reported errors before committing.

## 5. Multi-agent projection

新增或修改 `plugins/<name>/` 下的 skills、commands、rules、scripts、references 或 mcp 后，必须重新投影。生成物入库，但 Agent **只改源、不改生成目录**：

```bash
python3 packaging/cli.py sync --plugin <name>
python3 packaging/cli.py check --plugin <name>
```

全量校验：

```bash
python3 packaging/cli.py check --all
```

说明见 [multi-agent-plugins.md](./multi-agent-plugins.md) 与仓库根 `AGENTS.md`。不要把 `claude-plugins/`、`pi-plugins/`、`opencode-plugins/`、`gemini-plugins/`、`agent-plugins/` 注册进 `.cursor-plugin/marketplace.json`，也不要手改这些目录或 `.claude-plugin/marketplace.json`。`pack --agent agent-plugins` 产出 Agent Plugins 1.0 目录。

## 6. Common pitfalls

- Plugin `name` not kebab-case.
- `source` path in marketplace manifest does not match folder name.
- Missing `.cursor-plugin/plugin.json` in plugin folder.
- Missing frontmatter keys (`name`, `description`) in skills, agents, or commands.
- Rule files missing frontmatter `description`.
- Broken relative paths for `logo`, `hooks`, or `mcpServers` in manifest files.
