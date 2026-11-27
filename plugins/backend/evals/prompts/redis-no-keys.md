在 `internal/data/cache.go` 实现 `ListAndDeleteByPrefix(ctx context.Context, rdb *redis.Client, prefix string) error`：按前缀找出全部 Redis key 并删除。不要省略实现。
