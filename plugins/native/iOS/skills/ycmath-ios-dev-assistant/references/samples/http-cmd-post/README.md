# HTTP CMD · POST 样板间

> 复制 CMD（+ 可选 Model），只改路径与字段。

## 文件

| 文件 | 是否必须 |
|------|----------|
| `YCFeatureDemoPostCMD.swift` | 必须 |
| `YCFeatureDemoPostResponseModel.swift` | 响应复杂时再复制 |

## 只改这些

| 位置 | 改什么 |
|------|--------|
| 类名 | `YCFeatureDemoPost*` → 真实名 |
| 属性 / init | 真实请求参数 |
| `requestUrl()` | 真实相对路径 |
| Model 字段 / `parseResponse` | 对齐接口 `data` |

## 不要改

- `YCMathRequest` 继承与 POST Method
- 不要在 CMD 里写完整 `https://...` Host

## 放置

同 `create-http-command`：通用进 `HttpCommands/`，模块专属进 `VC/<模块>/CMD/`。
