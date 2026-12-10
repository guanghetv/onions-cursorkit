---
name: engineering-conventions
description: >-
  Go 工程分层、日志、OpenTelemetry、请求超时、CI/CD 与 Go 版本锁定约定。在调整后端工程结构、日志/链路、Makefile、.gitlab-ci.yml、go.mod，或用户提到分层、otel、超时、版本锁定时启用。
globs: "**/*.go, **/Makefile, **/.gitlab-ci.yml, go.mod"
alwaysApply: false
---

# 工程规范

## 项目分层规范

- 【推荐】新 Go 服务使用 `kratoscli` 生成项目骨架（cli 地址：`gitlab.yc345.tv/backend/yc_kratos_gen_layout`）

标准目录结构：

```
/api          proto 声明的对外 API，每个模块一个文件
/cmd          服务启动入口
/configs      项目配置（多环境公用配置放 default.yaml）
/thirdparty   第三方 protobuf lib
/internal
  /biz        核心业务逻辑层（主要逻辑在此实现）
  /service    api ↔ biz 的数据转换、格式/参数校验
  /server     各种 server（gRPC server、HTTP server、MQ server 等）
  /data       数据库、Redis、外部数据获取的封装
  /gorm       gormgen 生成的 CRUD
README.md
Dockerfile
.gitlab-ci.yaml
sonar-project.properties
Makefile
```

- `biz` 层只包含业务逻辑，通过 `data` 层 interface 访问数据
- `data` 层只负责数据访问，不包含业务规则
- `service` 层只做参数校验和格式转换，不含业务逻辑

## 日志规范

- 【强制】新 Go 服务必须使用洋葱统一日志中间件（[go-logger](https://gitlab.yc345.tv/backend/go-logger)）

## 链路追踪规范

- 【强制】使用 OpenTelemetry 作为链路追踪协议，禁止引入其他链路追踪框架
- 【强制】新服务必须接入 opentelemetry 链路；老服务陆续迁移
- 【强制】`go-logger`（[go-logger](https://gitlab.yc345.tv/backend/go-logger)）必须使用该仓库当前最新发布版本，打通链路日志；规则不写死版本号，新增或升级依赖时取最新 tag / release
- 【强制】`tracing` 包必须使用其仓库当前最新发布版本；规则不写死版本号，新增或升级依赖时取最新 tag / release

## CI/CD 规范

- 【强制】仓库根目录必须有 `.gitlab-ci.yml`，且至少声明 `stages` 与一个构建或测试 job
- 【推荐】`kratoscli` 生成项目已集成 gitlab-ci；若模板写成 `.gitlab-ci.yaml`，落地时统一为 `.gitlab-ci.yml`。YAPI token 需单独申请并替换文件中的默认值
- 【推荐】项目中配置 Sonar 检测代码质量（`sonar-project.properties`）

## 版本锁定规范

以下版本为【强制】约定，升级须通过架构团队确认。按当前改动涉及的依赖核对对应行：改 `go.mod` 时核对 Go 版本；引入或升级某依赖时核对该行。未出现在本次改动里的行，不要求一次生成全部体现。

| 技术栈 | 版本 |
|--------|------|
| Go | `1.25.11` |
| gRPC | `v1.63.2` |
| Nacos | `v1.1.4` |
| PostgreSQL | `12` |
| Redis | `5.0` |
| Kratos | `v2.7.3` |
| RocketMQ | `4.x` |
| Kafka | `2.2.2` |
| protoc-gen-go | `v1.28.1` |
| protoc-gen-go-grpc | `v1.2.0` |
| protoc-gen-grpc-gateway | `v2.13.0` |
| protoc-gen-openapiv2 | `v2.13.0` |
| protoc-gen-validate | `v0.9.0` |

```bash
# protoc 安装命令参考
go install google.golang.org/protobuf/cmd/protoc-gen-go@v1.28.1
go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@v1.2.0
go install github.com/grpc-ecosystem/grpc-gateway/v2/protoc-gen-grpc-gateway@v2.13.0
go install github.com/grpc-ecosystem/grpc-gateway/v2/protoc-gen-openapiv2@v2.13.0
go install github.com/go-kratos/kratos/cmd/protoc-gen-go-http/v2@a7bae93
go install github.com/go-kratos/kratos/cmd/protoc-gen-go-errors/v2@a7bae93
go install github.com/envoyproxy/protoc-gen-validate@v0.9.0
```

## 请求超时时间设定
无论是请求内部服务还是外部服务都必须设置超时时间，无特殊需求建议设定超时时间为3s以内；
