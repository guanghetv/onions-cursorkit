在 `internal/service/login.go` 实现 Gin 登录接口：JSON 参数非法时返回客户端错误；未带 token 时返回未认证；账号或密码错误按业务冲突处理。
