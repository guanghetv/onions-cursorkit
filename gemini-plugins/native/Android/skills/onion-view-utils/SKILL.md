---
name: onion-view-utils
description: >-
  洋葱 Android coreViewUtils / ycutilview / view-utils 使用约定。Use when working with
  com.yangcong345.platform.view_utils, StatusBarUtil, NavigationBarUtil,
  WindowInsertHelper, NotchModeUtil, ScreenUtils, ScreenSizeChangeMonitor,
  ScreenMode, BaseFullScreenDialog, FullScreenDialog, SizeUtil, TextSizeUtil,
  ShadowLayout, ViewUtil constraint helpers, or Android system bar and screen
  adaptation code.
---

# 洋葱 View 工具库（coreViewUtils / view-utils）

## 适用范围

使用 `com.yangcong345.platform.view_utils` 包下工具类、自定义 View、屏幕尺寸监听或系统栏适配能力时应用本 skill。

常见 import：

```kotlin
import com.yangcong345.platform.view_utils.StatusBarUtil
import com.yangcong345.platform.view_utils.NavigationBarUtil
import com.yangcong345.platform.view_utils.WindowInsertHelper
import com.yangcong345.platform.view_utils.NotchModeUtil
import com.yangcong345.platform.view_utils.ScreenUtils
import com.yangcong345.platform.view_utils.TextSizeUtil
import com.yangcong345.platform.view_utils.screen.ScreenMode
import com.yangcong345.platform.view_utils.screen.ScreenSizeChangeMonitor
import com.yangcong345.platform.view_utils.dialog.BaseFullScreenDialog
```

边界：

- `platform.view_utils`：状态栏、导航栏、刘海、屏幕尺寸、View 约束辅助、`BaseFullScreenDialog`，本 skill 负责。
- `platform.utils`：基础工具、URI、文件、图片、时间、线程，使用 `onion-core-utils`。
- `platform.system_utils`：Activity 栈、设备信息、系统网络状态、App 常量，使用 `onion-system-utils`。
- 页面基类和页面结构：使用 `onion-scaffold-pages` 或 `onion-compose-scaffold`。

不要在 skill 或示例中写 Maven 仓库账号、密码、内网地址或固定版本号。依赖版本和仓库配置以当前项目已有 Gradle 配置为准。

## 初始化

`view-utils` 内部部分能力依赖全局 Context。当前项目通常在 `Application.onCreate()` 中初始化：

```kotlin
ContextProvider.setApplication(this)
```

如果只是在页面里调用 `StatusBarUtil`、`WindowInsertHelper`、`NotchModeUtil`，优先传当前 `Activity` / `window` / 页面 root，不要用 Application context 替代页面 context。

## 状态栏和导航栏

新页面优先使用 `WindowInsertHelper` 处理系统栏显示、隐藏、背景色和图标颜色：

```kotlin
WindowInsertHelper.setStatusBarBackgroundColor(window, Color.WHITE)
WindowInsertHelper.setStatusBarLight(window, iconLight = false)
WindowInsertHelper.setNavigationBarBackgroundColor(window, Color.WHITE)
WindowInsertHelper.showWindowControl(window, showStatus = true, showNavigation = true)
```

注意 `WindowInsertHelper.setStatusBarLight(window, iconLight)` 的参数含义是“状态栏图标是否为白色”：

- `iconLight = true`：白色图标，适合深色背景。
- `iconLight = false`：深色图标，适合浅色背景。

不要按 Android 原生 `LIGHT_STATUS_BAR` 的命名反向理解。

需要让内容侵入系统栏时：

```kotlin
WindowInsertHelper.setInvadeSystemBar(
    window = window,
    invadeStatusBar = true,
    invadeNavigationBar = false
)
```

传统工具仍可用于存量代码或特定场景：

```kotlin
StatusBarUtil.setStatusBarFullTransparent(window)
StatusBarUtil.setStatusBarColor(activity, Color.WHITE, showShadow = false)
NavigationBarUtil.setNavigationBarColor(window, Color.WHITE)
NavigationBarUtil.adapterNavigationBar(rootView)
```

约定：

- 页面进入沉浸式、全屏或横屏前，先确认设计稿对状态栏/导航栏的展示要求。
- `NavigationBarUtil.adapterNavigationBar(rootView)` 会设置 root 的 bottom padding，适合在 `onResume` 或布局稳定后调用；不要反复叠加自定义 padding。
- `WindowInsertHelper.getStatusBarHeight(window)` 和 `getNavigationBarHeight(window)` 依赖当前 WindowInsets，系统栏隐藏时可能返回 0。
- 新示例页面中如果只是少量系统栏调用，直接写在 `onCreate`、`onScreenSizeChanged` 等生命周期方法里；不要为了包装几行代码新增 `configSystemBars()`、`refreshSystemBars()` 这类与当前示例不一致的封装方法。

## 刘海屏适配

页面需要延伸到刘海区域时：

```kotlin
NotchModeUtil.setNotchMode(activity)
```

横屏或折叠屏下，特定 View 需要避开刘海时：

```kotlin
NotchModeUtil.adapterPaddingNotchMode(
    activity = activity,
    isPortrait = isPortrait,
    views = listOf(binding.content),
    leftMarginViews = listOf(binding.back),
    rightMarginViews = listOf(binding.action),
    leftPadding = 0,
    rightPadding = 0
)
```

简单旧用法：

```kotlin
NotchModeUtil.adapterNotchMode(activity, listOf(binding.root))
```

注意：

- `adapterNotchMode` 会对传入 View 设置左右 margin。
- `adapterPaddingNotchMode` 会覆盖相关 View 的左右 padding 或 margin；如果页面已有自定义 padding/margin，要把原始值作为参数传入或在适配后重新计算。
- 刘海适配通常只在横屏、全屏、沉浸式或折叠屏展开态需要，不要所有页面无脑套。

## 屏幕尺寸和横竖屏监听

页面基类 `BaseActivity` / `BaseFragment` 已封装 `observeScreenSize()` 和 `onScreenSizeChanged(screenMode)` 时，优先使用页面基类能力。

手动监听时使用：

```kotlin
private var monitor: ScreenSizeChangeMonitor? = null

monitor = ScreenSizeChangeMonitor(this, object : ScreenLayoutListener {
    override fun onChange(screenMode: ScreenMode) {
        adapterScreenMode(screenMode)
    }
})
monitor?.startLayoutListener()
```

`ScreenMode` 按屏幕宽高 dp 分类：

- `SM`：普通小屏。
- `FOLD`：高度小于阈值且宽大于高的横屏/折叠态。
- `PAD_SM` / `PAD_MD` / `PAD_LG`：Pad 或大屏分档。

注意：

- `ScreenSizeChangeMonitor.getScreenMode(width, height)` 参数必须是 dp，不是 px。
- `ScreenSizeChangeMonitor` 绑定 `AppCompatActivity` 时会在 `onDestroy` 移除监听；非 `AppCompatActivity` 或特殊场景下要手动 `removeLayoutListener()`。
- 折叠屏/分屏下不要只靠 `resources.configuration.orientation`，优先用实际窗口宽高或 `ScreenMode`。

## BaseFullScreenDialog

新建全屏 Dialog 默认使用：

```kotlin
class PageDialog : BaseFullScreenDialog() {
    private lateinit var binding: DialogPageBinding

    override fun getInternalView(inflater: LayoutInflater, container: ViewGroup?): View {
        binding = DialogPageBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun initView(view: View) {
        binding.close.setOnClickListener {
            dismissAllowingStateLoss()
        }
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        startScreenListener()
        super.onViewCreated(view, savedInstanceState)
    }

    override fun onScreenModeChange(screenMode: ScreenMode) {
        super.onScreenModeChange(screenMode)
        adapterScreenMode(screenMode)
    }
}
```

`BaseFullScreenDialog` 内部会处理：

- 全屏窗口、透明状态栏、去除 decor 默认 padding。
- 刘海屏和全面屏适配。
- `getPaddingAdapterIds()`、`getLeftMarginAdapterIds()`、`getRightMarginAdapterIds()` 对指定 View 做刘海避让。
- `startScreenListener()` 与 `onScreenModeChange(screenMode)`。

新建页面弹窗的结构约定仍以 `onion-scaffold-pages` 中的 BaseDialog 章节为准；本 skill 只说明 `view-utils` 提供的能力。

旧 `FullScreenDialog` 只用于存量代码。如果新建弹窗没有特殊原因，优先使用 `BaseFullScreenDialog`。

## ConstraintLayout 辅助和 View 坐标

约束布局辅助方法只适用于 `ConstraintLayout.LayoutParams`：

```kotlin
binding.content.setViewPercentWidth(0.8f)
binding.image.setViewDimensionRatio("16:9")
binding.panel.setMatchConstraintMaxWidth(maxWidth)
binding.panel.setMatchConstraintMaxHeight(maxHeight)
```

`setViewPercentWidth`、`setViewPercentHeight`、`setViewDimensionRatio`、`setViewVerticalBias`、`setViewHorizontalBias` 里使用强转，父布局不是 `ConstraintLayout` 会崩溃。调用前确认 XML 父布局。

View 坐标：

```kotlin
val xy = binding.target.getLocationOnScreen(binding.target)
val windowXY = binding.target.getLocationInWindow(binding.target)
```

如果只需要普通可见性、margin、宽高扩展，使用 `onion-core-utils` 中的 `platform.utils.ext`。

## SizeUtil 和 TextSizeUtil

`SizeUtil` 是递归缩放 View 树的工具，适合明确按设计稿 px/dp 缩放的旧 XML 页面：

```kotlin
val sizeUtil = SizeUtil(context, designSize = 1080, isDp = false, widthBase = true)
sizeUtil.resetView(binding.root)
val width = sizeUtil.resetValue(120)
```

谨慎使用：

- `resetView()` 会递归修改宽高、margin、padding、TextView 字号。
- 不适合 RecyclerView item 重复复用中反复调用，否则可能造成尺寸累积或不可控。
- 新页面优先使用响应式布局、约束布局、资源限定符或 `ScreenMode` 分档，而不是全树缩放。

字体不跟随系统缩放：

```kotlin
override fun attachBaseContext(newBase: Context?) {
    super.attachBaseContext(TextSizeUtil.getConfigurationContext(newBase))
}
```

如果页面基类已处理字体缩放，避免重复处理。

## ShadowLayout

`ShadowLayout` 适合 XML 中需要阴影、圆角、边框的容器：

```xml
<com.yangcong345.platform.view_utils.widget.ShadowLayout
    android:layout_width="wrap_content"
    android:layout_height="wrap_content"
    app:sl_shadowColor="#33000000"
    app:sl_shadowRadius="8dp"
    app:sl_dy="4dp"
    app:sl_cornerRadius="8dp">

    <!-- content -->
</com.yangcong345.platform.view_utils.widget.ShadowLayout>
```

注意：

- `ShadowLayout` 会用 padding 为阴影预留空间，实际占用尺寸大于内容尺寸。
- 内部使用软件渲染，列表大量 item 或高频动画场景要评估性能。
- 当前项目也存在其他模块/基础库的 `ShadowLayout`，新增时确认设计和包名，避免混用属性。

## 不适合放进 view-utils skill 的内容

- Maven 凭据、私服地址、固定版本号。
- 普通图片加载：使用 `onion-image-loader`。
- Compose 系统栏/布局：使用 Compose 自身 API 和 `onion-compose-scaffold`。
- 页面基类、MVVM、Dialog 结构：使用 `onion-scaffold-pages`。
- Activity 栈、设备信息、系统网络状态：使用 `onion-system-utils`。

## 检查清单

- 是否使用了正确包名：`platform.view_utils`、`platform.utils`、`platform.system_utils` 不要混。
- 是否明确状态栏/导航栏设计要求，图标颜色参数是否按库语义理解。
- 是否避免把系统栏工具在同一页面混用到互相覆盖。
- 刘海适配是否只作用在需要避让的 View 上，且没有覆盖原始 padding/margin。
- `ScreenSizeChangeMonitor.getScreenMode` 是否传 dp，不是 px。
- `SizeUtil.resetView()` 是否只调用一次且不会在列表复用中累积缩放。
- `BaseFullScreenDialog` 是否在页面销毁时释放监听/Handler，是否使用 `startScreenListener()` 监听屏幕模式。
- 是否没有写入 Maven 凭据、固定版本或过期初始化方式。
