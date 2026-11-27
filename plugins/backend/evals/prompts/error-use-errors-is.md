在 `internal/biz/file.go` 实现 `ReadConfig(path string) error`：文件不存在时按 `os.ErrNotExist` 分支处理，其他错误向上返回。
