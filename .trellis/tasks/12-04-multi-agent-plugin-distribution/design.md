# Design: 多 Agent 全量插件分发

## Boundaries

- 输入：`.cursor-plugin/marketplace.json` + `plugins/<name>/`
- 输出：`claude-plugins/`、`codex-plugins/`、`pi-plugins/`、`opencode-plugins/`、`gemini-plugins/`
- 共享：`packaging/`（core + adapters + cli + tests）
- 不改：Cursor 插件正文、Trellis 源码、数字员工 spec-kit

## Component projection

| Cursor | Claude | Codex | Pi | OpenCode | Gemini |
|--------|--------|-------|----|----------|--------|
| skills/ | skills/ | skills/ | skills/ | skills/ | skills/ |
| commands/*.md | commands/*.md | 不进 ZIP；入口写入 skill 描述或 prompts | prompts/*.md | commands/*.md | commands/*.toml |
| rules/*.mdc | rules/*.md | 按需复制 | 跳过或 AGENTS 摘要 | 可选 rules/ | GEMINI.md 可选拼接 |
| scripts/ | scripts/ | scripts/ | scripts/ | scripts/ | scripts/ |
| references/ | references/ | references/ | references/ | references/ | references/ |
| mcp.json | .mcp.json | mcpServers in manifest | 文档说明 | 随包保留 | extension mcpServers |

## Data flow

1. CLI 读 marketplace → 枚举插件
2. Adapter 生成/更新薄清单（manifest）与物化内容
3. source-lock 记录源文件 hash（skills/commands/rules/scripts/references/mcp）
4. check：锁一致性 + 结构校验 + Cursor 隔离
5. pack：Codex 出确定性 ZIP；其它端确认物化树完整

## Compatibility

- `codex-plugins/workspace-specflow/scripts/pack.py` 改为调用共享库，测试行为保持
- Cursor marketplace 零改动（除未来文档提示）

## Rollback

删除各端新生目录与 `packaging/`，恢复旧 `pack.py` 即可；不影响 `plugins/`。
