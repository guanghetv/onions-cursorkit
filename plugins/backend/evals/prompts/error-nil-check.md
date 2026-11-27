在 `internal/biz/use.go` 实现 `Use() error`。先调用 `Lookup() (*Result, error)`，失败时把错误返回，成功时再使用结果。
