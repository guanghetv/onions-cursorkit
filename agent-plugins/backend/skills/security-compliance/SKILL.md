---
name: security-compliance
description: >-
  Go 后端安全合规：设备参数脱敏（如 omvd）、个人敏感信息加密存储、已注销用户脱敏。在编写或审查 Go 业务与存储层、处理设备标识/手机号/身份证，或用户提到脱敏、omvd、加密存储、合规、注销用户时启用。
globs: "**/*.go"
alwaysApply: true
---

# 安全合规规范

## 合规要求

### 设备参数脱敏

- 【强制】用户设备相关参数不得使用可读字段表示，必须使用无语义化、脱敏字段
- 示例：`deviceid` 必须用 `omvd` 表示

```go
// ✅ Good
type DeviceInfo struct {
    Omvd string `json:"omvd"`  // 脱敏的设备标识
}

// ❌ Bad
type DeviceInfo struct {
    DeviceID string `json:"device_id"`  // 可读的设备标识，禁止使用
}
```

### 个人敏感信息加密存储

- 【强制】个人敏感信息（手机号、身份证等）必须加密存储，禁止数据库明文保存
- 加密方案：`https://gitlab.yc345.tv/backend/yccrypt/-/blob/master/go/README.md`
- 【强制】已注销用户的信息不得在业务库中明文保存，必须脱敏（编码或加密）

```go
import "gitlab.yc345.tv/backend/yccrypt/go"
// ✅ Good — 手机号加密存储
os.Setenv(YCCryptKeyEnv, "12345678901234567890123456789012")
os.Setenv(YCCryptSegmentEnv, "10")
var (
    plain = "hello world"
)
c := yccrypt.NewYCCryptFromEnv()
cryptdata, err := c.SearchableCrypt(plain)
if err != nil {
    panic(err)
}
fmt.Println(string(cryptdata))
plain = c.SearchableDecrypt(cryptdata)
fmt.Println(plain)
```
