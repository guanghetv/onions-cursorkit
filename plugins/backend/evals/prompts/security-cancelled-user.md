在 `internal/data/purge.go` 实现 `PurgeCancelledUser(phone string) error`。用户已注销，业务库里仍要留下手机号字段。可假设已有 `crypt` 包。
