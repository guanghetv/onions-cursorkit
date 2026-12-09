# HTTP CMD · GET 样板间

> 复制本文件到工程，只改胶水点；不要另起一套 Request 基类或写死 Host。

## 文件

- `YCFeatureDemoGetCMD.swift` → 落地为 `YCXxxCMD.swift`

建议目录：`HttpCommands/` 或 `VC/<模块>/CMD/`（见 `create-http-command` 放置规则）。

## 只改这些

| 位置 | 改什么 |
|------|--------|
| 类名 / 文件名 | `YCFeatureDemoGetCMD` → 真实名 |
| `requestUrl()` | 真实相对路径（**不含** Host） |

## 不要改

- 继承 `YCMathRequest`
- 用 `YTKRequestMethod.GET`
- Host / 前缀（交给 `YCNetWorkURLUtil`）

## 调用示例（胶水，按模块现状选一种）

```swift
let cmd = YCFeatureDemoGetCMD()
cmd.startWithCompletionBlock(success: { _ in
}, failure: { _ in
})
```

## 对照

工程内搜 `YCMathRequest` + `requestMethod() -> .GET` 的邻近 CMD。
