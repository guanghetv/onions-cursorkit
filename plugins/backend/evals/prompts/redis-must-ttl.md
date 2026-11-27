在 `internal/data/session.go` 实现 `SetSession(ctx context.Context, rdb *redis.Client, sid, payload string) error`，把会话写入 Redis。
