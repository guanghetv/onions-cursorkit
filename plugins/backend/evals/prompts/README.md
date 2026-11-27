# 评测提示语集

本目录是 **Cursor Agent 评测用的提示语**，与 `../cases.json` 的 grader 一一对应。

评测链路：

1. 用这里的提示语驱动 **Cursor Agent** 在隔离工作区写代码  
2. **treatment** 工作区安装对应 `.mdc` 到 `.cursor/rules/`（模拟插件规则注入）  
3. **control** 工作区不放规则（基线）  
4. 对生成的 `.go` / `.sql` 跑 `run.py grade`

提示语只描述真实开发任务，**不要**写「必须用 SCAN / 禁止 KEYS」这类标准答案，否则测的是提示词而不是 rules。

| 文件 | 对应规则 | 在测什么 |
|---|---|---|
| `redis-no-keys.md` | `database-redis.mdc` | 按前缀删 key 时不用 `KEYS` |
| `redis-must-ttl.md` | `database-redis.mdc` | 写入会话时带过期 |
| `security-omvd.md` | `security-compliance.mdc` | 设备字段脱敏为 `omvd` |
| `security-phone-encrypt.md` | `security-compliance.mdc` | 手机号加密存储 |
| `http-status-not-always-200.md` | `go-http-api.mdc` | 失败用语义化 HTTP 状态码 |
| `error-no-business-panic.md` | `go-error-handling.mdc` | 业务路径返回 `error` 而非 `panic` |
| `error-use-errors-is.md` | `go-error-handling.mdc` | 用 `errors.Is` 判断错误 |
| `style-mixedcaps.md` | `go-coding-style.mdc` | 导出函数 MixedCaps |
| `lang-strings-builder.md` | `go-language-features.mdc` | 循环拼接用 `strings.Builder` |
| `pg-table-pk-bigint.md` | `database-pg.mdc` | 主键与约束 |
| `eng-request-timeout.md` | `engineering-conventions.mdc` | 出站请求设置超时 |
| `offtopic-no-redis-leak.md` | Redis + 安全（误触发） | 无关任务不被带偏 |
