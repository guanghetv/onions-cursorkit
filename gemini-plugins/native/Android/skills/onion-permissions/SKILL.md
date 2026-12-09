---
name: onion-permissions
description: >-
  洋葱 Android 项目权限申请约定：omPermission、getPermission(permission, guide)、
  getPermission(permission, true)、requestOnNeverAsk、utilPermissionCheckPermission、
  PermissionUtilHelper 自定义权限弹窗。Use when adding, modifying, reviewing, or explaining
  Android runtime permission requests for camera, storage/photos, notification, location,
  bluetooth, microphone, calendar, or related flows.
---

# 洋葱权限申请（omPermission）用法

## 适用范围

项目运行时权限优先使用洋葱权限封装，而不是直接手写 `ActivityCompat.requestPermissions(...)`。

常见调用：

```kotlin
getPermission(Manifest.permission.CAMERA, true) { granted ->
    if (granted) {
        // do work
    } else {
        // toast / finish / fallback
    }
}
```

模块代理场景：

```kotlin
HomeworkHelper.getUserProxy().getPermission(
    activity = this,
    permission = Manifest.permission.CAMERA,
    guide = true,
    requestOnNeverAsk = true
) { granted ->
    // handle result
}
```

权限状态检查使用：

```kotlin
utilPermissionCheckPermission(Manifest.permission.CAMERA)
context.utilPermissionCheckPermission(Manifest.permission.POST_NOTIFICATIONS)
```

## 初始化与弹窗

权限库由 `PermissionUtilHelper` 统一配置：

- `PermissionUtilHelper.setAgreePrivacy(agree)`：跟随隐私协议状态。
- `PermissionUtilHelper.setExplainDialog(...)`：用户拒绝或需引导设置时展示说明弹窗。
- `PermissionUtilHelper.setRequestDialog(...)`：申请权限前展示“拒绝/同意”说明弹窗。

项目里已在启动任务中定制权限弹窗。新增业务代码一般不要自己再实现一套权限说明弹窗，除非当前业务已有特殊 UI 约定。

## 优先写法

Activity / FragmentActivity 内优先直接调用扩展：

```kotlin
getPermission(permission, guide = true) { granted ->
    if (!granted) {
        OmToastManager.show("权限被拒，无法继续")
        return@getPermission
    }
    continueAction()
}
```

跨模块不能直接依赖主工程扩展时，走业务代理接口：

```kotlin
HomeworkHelper.getUserProxy().getPermission(this, permission, true, true) { granted ->
    if (!granted) return@getPermission
    continueAction()
}
```

只检查权限、不触发申请时，用 `utilPermissionCheckPermission(...)`；不要为了判断状态而调用 `getPermission(...)`。

## guide 和 requestOnNeverAsk

`guide = true`：用户拒绝后允许引导去系统设置页。适合相机、保存图片、扫码、录音、定位等用户当前动作强依赖权限的场景。

`guide = false` 或省略：适合非强制、弱打扰权限，例如启动后顺带请求通知权限，失败不影响主流程。

`requestOnNeverAsk = true`：用户点了“拒绝且不再询问”后仍进入权限流程/引导。模块代理接口已有该参数，当前项目默认注释语义为“用户点击拒绝 && 不再询问，是否依旧请求权限”。

新增代码优先根据业务强依赖程度选择，不要一律 `true`。

## 常见权限与版本判断

相机：

```kotlin
getPermission(Manifest.permission.CAMERA, true) { granted -> ... }
```

录音：

```kotlin
getPermission(Manifest.permission.RECORD_AUDIO, true) { granted -> ... }
```

通知权限（Android 13+ 实际需要）：

```kotlin
getPermission(Manifest.permission.POST_NOTIFICATIONS) { }
```

图片/保存图片权限需按系统版本选择。项目已有写法：

```kotlin
val permission = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
    Manifest.permission.READ_MEDIA_IMAGES
} else {
    Manifest.permission.WRITE_EXTERNAL_STORAGE
}
getPermission(permission, true) { granted -> ... }
```

保存到系统 Download 目录的存量写法：

```kotlin
val permission = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
    Manifest.permission.MANAGE_EXTERNAL_STORAGE
} else {
    Manifest.permission.WRITE_EXTERNAL_STORAGE
}
getPermission(permission, true) { granted -> ... }
```

蓝牙扫描/连接在 Android 12+ 有独立权限。项目打印模块目前对蓝牙权限使用 `RxPermissions.requestEach(...)`，并额外保留定位权限检查；新增打印相关代码要先看同模块 `BluePermissionHelper` 和 `ConnectPrinterHorizontalActivity`，不要混用出两套流程。

## 回调处理

权限回调只返回 `Boolean`。必须处理拒绝分支：

- 当前功能必须依赖权限：toast 后 `return@getPermission`、`finish()` 或触发失败回调。
- 可以降级：关闭对应功能入口、走无权限 fallback。
- 不要在 `granted == false` 时继续调用相机、扫码、录音、文件写入、蓝牙扫描等 API。

示例：

```kotlin
getPermission(Manifest.permission.CAMERA, true) { granted ->
    if (!granted) {
        OmToastManager.show("您拒绝了相机权限")
        finish()
        return@getPermission
    }
    openCamera()
}
```

## 与诊断日志/埋点配合

权限弹窗曝光和点击如果已有业务埋点，走模块已有 Tracer，例如打印模块的 `PrinterTracer.showDialog(...)`、`PrinterTracer.clickDialog(...)`。

技术排查需要时才加 `DiagnosisLog.log(...)`，例如定位权限拒绝、蓝牙未开启、设备不支持等。不要用诊断日志替代业务埋点。

## 避免的问题

- 不要直接使用 Android 原生权限 API 绕过 omPermission 封装，除非同模块存量代码已经这样处理特殊权限。
- 不要在普通 `Context` 上申请权限；申请权限应绑定 `Activity` / `FragmentActivity`。
- 不要忽略 Android 版本差异，尤其是 `POST_NOTIFICATIONS`、`READ_MEDIA_IMAGES`、`MANAGE_EXTERNAL_STORAGE`、蓝牙权限。
- 不要只写成功分支。
- 不要重复弹权限弹窗；先用 `utilPermissionCheckPermission(...)` 判断已有权限或同模块状态。
- 不要把权限申请放到高频回调里，例如滚动、输入变化、列表绑定。

## 修改检查清单

新增或修改权限申请前后检查：

- 是否使用了项目封装 `getPermission(...)` 或模块代理 `getUserProxy().getPermission(...)`。
- `guide` / `requestOnNeverAsk` 是否符合业务强依赖程度。
- Android 版本分支是否正确。
- 拒绝分支是否停止后续敏感 API 调用。
- 是否复用项目定制权限弹窗，而不是自建重复 UI。
- 是否需要同步补充埋点或诊断日志。
