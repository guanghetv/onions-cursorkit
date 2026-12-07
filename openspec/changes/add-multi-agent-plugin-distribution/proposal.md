# add-multi-agent-plugin-distribution

## 背景

- 需求来源：基于 `.cursor-plugin` marketplace，为 Claude Code / Codex / Pi / OpenCode / Gemini 构建全量插件分发
- 问题：仅 Cursor 可安装完整插件集；Codex 仅有 `workspace-specflow`；其它端无分发树
- 用户价值：同一套业务 skills/commands/rules 可在多 Agent 环境安装使用

## 目标

- 以 `plugins/` 为唯一正文源，经共享 `packaging/` 投影到五端
- marketplace 全部 10 插件均可 sync/check/pack
- 不污染 Cursor marketplace

## 变更

- 新增 `packaging/` 共享打包库与 CLI
- 新增/扩展 `claude-plugins/`、`codex-plugins/`、`pi-plugins/`、`opencode-plugins/`、`gemini-plugins/`
- 迁移现有 Codex `workspace-specflow` pack 入口到共享库
- 文档与 CI 门禁

## 影响范围

- 页面/模块: 无 UI；仓库分发资产
- 数据/API: 无
- 权限/安全/资金: 无；包内不含凭证
- 兼容性: Cursor 安装路径不变；Codex workspace-specflow ZIP 契约保持

## 不做范围

- 数字员工 spec-kit / compose
- 其它 Agent 端
- 修改 Trellis 源码

## 已确认决策

| 决策点 | 结论 | 来源 |
|--------|------|------|
| 流程 | SDD | 用户确认 |
| 插件范围 | marketplace 全部 10 个 | 用户确认 |
| Agent 范围 | Claude Code、Codex、Pi、OpenCode、Gemini | 用户确认 |
| 源真相 | `plugins/` 唯一正文；各端只投影 | 计划确认 |
| 共享核心 | `packaging/` 顶层目录 | 计划确认 |

## 验收

- `python3 packaging/cli.py check --all` 通过
- 10×5 投影存在且结构合法
- Cursor marketplace 无非 Cursor 路径
- 单元测试与既有 Codex pack 测试通过

## 风险与回滚

- 端格式漂移：adapter 隔离
- 回滚：删除新生目录与 packaging，恢复旧 pack.py

## References

- `.cursor-plugin/marketplace.json`
- `codex-plugins/workspace-specflow/scripts/pack.py`
- 计划：Multi-agent plugin pack
