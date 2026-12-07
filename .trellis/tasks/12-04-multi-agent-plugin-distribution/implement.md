# Implement: 多 Agent 全量插件分发

## Ordered checklist

1. [x] OpenSpec change：proposal / specs / tasks
2. [x] `packaging/` core + adapters + CLI + tests
3. [x] `onion-sdd` 五端垂直切片 sync/check/pack
4. [x] 批量投影其余 9 插件
5. [x] 迁移 `codex-plugins/workspace-specflow/scripts/pack.py`
6. [x] 文档 + CI 门禁
7. [x] 父任务集成验收

## Validation commands

```bash
python3 packaging/cli.py sync --all
python3 packaging/cli.py check --all
python3 packaging/cli.py pack --agent codex --plugin onion-sdd
python3 -m unittest packaging.tests.test_packaging -v
node scripts/validate-template.mjs
```

## Review gates

- Cursor isolation check 必须绿
- Gemini command 转换不得静默丢弃
- workspace-specflow Codex 既有测试仍通过

## Rollback points

- 完成 packaging 核心后可独立回滚各端目录
- Codex 迁移后若回归失败，恢复旧 pack.py 副本
