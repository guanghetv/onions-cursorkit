# 扫描规则

启发式脚本只产线索。Agent 必须结合上下文判断真伪，再决定是否最小修复。

忽略路径：`.git`、`oh_modules`、`node_modules`、`build`、`.hvigor`、`ohosTest`、文件名含 `test_` / `mock_` / `.spec.` / `.test.`。

## 资源未释放

| 创建 | 释放 | 置信 |
| --- | --- | --- |
| `setInterval` | 同作用域/生命周期 `clearInterval` | 文件内无 clear 且在组件内 → 高 |
| `setTimeout` 循环或长生命周期 | `clearTimeout` | 中；单次短延迟通常不修 |
| `Animator.create` | `.finish()` / 置空 | 高 |
| `createPixelMap` / `getEffectPixelMap` | `.release()` | 高 |
| `createAVPlayer` / `createImageSource` | `.release()` | 中高 |
| `new BuilderNode` / `new ComponentContent` | `.dispose()` | 高 |
| `napi_create_reference` | `napi_delete_reference` | 高 |
| `OH_*_Create` / `Alloc` | 对应 `Destroy` / `Release` / `Unreference` | 高（同文件不成对） |

组件内定时器、动画、PixelMap 应在 `aboutToDisappear` / `onPageHide` 释放。

## 内存泄漏

- `.on('event', ...)` 必须有同对象、同 event 的 `.off`。`off` 不要传匿名函数。
- `window.on` / `emitter.on` / 自定义 listener `.on` 同规则。
- 白名单：`netCon` / `netConnection` / `netConn` 等系统连接对象可按官方示例不误报。
- 异步回调捕获组件 `this`，且组件销毁后回调仍可能执行：中高；只在能加取消/生命周期守卫时修复。
- 全局数组/Map/单例只增不减：写入待人工，除非有明确 `clear` 缺口。

## 时间 / UI 复杂度

这些默认 **不自动改代码**，写入 MR 描述或飞书待人工：

- 三层及以上 `for`/`forEach`/`map` 嵌套
- `build()` 内 `JSON.parse`、重排序、全量 filter
- 列表用 `ForEach` 且数据来自变量数组（可能很大）而不是 `LazyForEach`/`Repeat`

仅当改动是局部、行为等价（例如把明显的 O(n²) 查找换成已有 Map）才可修。

## 修复边界

- 只改证明有问题的文件与配对释放代码。
- 不要为压告警而加空的 `off()`。
- SDK 有代码修复时必须升正式版：`x.y.z` → `x.(y+1).0`。同仓 `@yangcong/` module 对齐到同一新版本，并改 oh-package、仓内互相依赖、CHANGELOG、README 当前版本声明。主工程依赖声明改到这些新版本。
- 不要改无关第三方依赖，不要提交 lock 文件。
