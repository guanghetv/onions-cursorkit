---
name: onion-compose-scaffold
description: >-
  洋葱 Android Compose 页面搭建约定：ComposeScaffold 的
  com.yangcong345.composescaffold.BaseActivity、ComposeContent、Compose MVVM、
  ViewModel、状态收集、OnResume/OnPause 生命周期扩展、BaseComposeDialog、
  showModalProgress/hideModalProgress、observeScreenSize/onScreenSizeChanged。
  Use when creating, refactoring, reviewing, or explaining new Compose pages,
  Compose Activity structure, Compose dialogs, or Compose screen adaptation.
---

# 洋葱 Compose 页面搭建（ComposeScaffold）

## 核心约定

以后新建 Compose 页面，默认使用 Compose 实现，不再新增 XML + ViewBinding 页面。

Compose 页面 Activity 统一继承：

```kotlin
import com.yangcong345.composescaffold.BaseActivity
```

当前 `ComposeScaffold` 项目路径：

```text
/Users/yueshuai/workspace/code/Android/project/Componse_Scaffold/ComposeScaffold
```

当前库实际提供的是 Compose 版 `BaseActivity`、Compose 生命周期扩展、Compose loading dialog、Compose dialog helper。当前库里没有 `BaseFragment` / `ComposeFragment` 实现。遇到“新建 Compose Fragment”或“把 Fragment 改成 Compose 基类”的需求时，必须先向用户确认要用哪种方案，不要自行发明 BaseFragment。

Compose 页面默认 UI 约定：

- 页面仍使用 `BaseActivity + ComposeContent()`，不要手动 `setContent`，不要新增 XML/ViewBinding。
- 屏幕适配以 `ScreenMode` 为输入；纯布局适配由 Activity 的 `onScreenSizeChanged(screenMode)` 写入本地 Compose state，再传给 Composable，不放进 ViewModel。
- 多屏差异优先查语义响应式 Token；没有语义 Token 时，在 Composable 中用 `screenMode` 派生局部布局值。不要抽 `ResponsiveConfig`、`getResponsiveConfig(...)` 这类整页配置对象。
- 同类型、同结构、同语义的重复元素大于 2 个时，使用 `LazyColumn`、`LazyRow`、`LazyVerticalGrid` 等懒列表；不要手写多个重复 Composable。复杂 item 拆成独立 `@Composable` 函数，只有需要跨文件复用或文件过长时再单独建文件。
- Compose 文字不要套用 XML 的 `DefaultText`；优先使用项目已有 Compose 文本组件、主题 `Typography` 或 Material `Text` + 项目字体/Token 约定。目标项目没有统一 Compose 文本约定时，先向用户确认，不自行发明组件。
- 点击事件默认需要防快速重复点击；优先使用目标项目已有的 Compose 防抖点击 Modifier/组件。若项目没有现成封装，必须先向用户确认新增方法的路径和命名，不要自行创建。

## 依赖状态

如果要在 Android 项目中使用本 skill 生成 Compose 页面，先确认目标 module 是否已经接入 `ComposeScaffold` 和 Compose 编译配置。

当前项目推荐参考主工程接入方式，在业务 module 中添加：

```kotlin
implementation(libs.composeScaffold)
```

版本目录通常维护：

```toml
composeScaffold = "com.yangcong345.platform:om-compose-scaffold:<当前项目版本>"
```

不要临时 `include` 本地 `ComposeScaffold` 工程，也不要在 skill 中臆造依赖版本；以目标项目 `gradle/libs.versions.toml` 或已有主工程配置为准。

`ComposeScaffold` 自身配置要点：

- Android library。
- Kotlin Compose plugin。
- `buildFeatures { compose = true }`。
- Java/Kotlin target 17。
- 依赖 Compose BOM、Compose UI、Material3、activity-compose、lifecycle-runtime-ktx、lottie-compose。

如果目标 module 还没接入 Compose，不要直接写无法编译的页面；先补依赖或向用户确认由谁接入。

## BaseActivity 工作方式

`com.yangcong345.composescaffold.BaseActivity` 继承 `AppCompatActivity`，并在 `onCreate` 中自动调用：

```kotlin
setContent {
    ComposeContent()
}
```

子类必须实现：

```kotlin
@Composable
abstract fun ComposeContent()
```

因此 Compose 页面不要再手动调用 `setContentView(...)`，也不要在子类 `onCreate` 里重复 `setContent { ... }`。

`BaseActivity` 还提供：

- `mContext`。
- `getColorCompat(@ColorRes id)`。
- `showModalProgress()` / `hideModalProgress()`，使用 Compose 版 `ComposeProgressDialog`。
- Activity 生命周期拦截器。
- `setOnActivityResultInterceptor(...)`。
- 屏幕尺寸监听：`observeScreenSize()` + `onScreenSizeChanged(screenMode)`。
- `getPageName()` / `getPagePath()` 页面统计接口。

## Activity 模板

```kotlin
class ComposePageActivity : BaseActivity() {

    private val viewModel by lazy { ViewModelProvider(this)[PageViewModel::class.java] }
    private var detail by mutableStateOf<PageDetail?>(null)
    private var errorMessage by mutableStateOf<String?>(null)
    private var screenMode by mutableStateOf<ScreenMode?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        NotchModeUtil.setNotchMode(this)
        StatusBarUtil.setFullScreenStatusBarDarkMode(this)
        NavigationBarUtil.hideNavigationBar(window)
        observeScreenSize()
        observeViewModel()
        viewModel.loadData("compose")
    }

    @Composable
    override fun ComposeContent() {
        ComposePageScreen(
            detail = detail,
            errorMessage = errorMessage,
            screenMode = screenMode,
            onBackClick = { finish() },
            onRetry = { viewModel.loadData("compose") }
        )
    }

    override fun onScreenSizeChanged(screenMode: ScreenMode) {
        super.onScreenSizeChanged(screenMode)
        this.screenMode = screenMode
    }

    override fun getPageName(): String = "ComposePage"

    private fun observeViewModel() {
        viewModel.detailState.observe(this) { detail ->
            this.detail = detail
        }
        viewModel.errorState.observe(this) { message ->
            errorMessage = message
        }
        viewModel.loadingState.observe(this) { show ->
            if (show) {
                showModalProgress()
            } else {
                hideModalProgress()
            }
        }
    }
}
```

如果目标项目暂时没有 `collectAsStateWithLifecycle` 依赖，可以使用项目已有状态收集方式；不要混用过时或未引入的 API。当前示例工程采用 `LiveData.observe(...)` 转 Activity 本地 `mutableStateOf(...)`，用于和 XML 页面共用同一套 ViewModel。

## ComposeContent 写法

`ComposeContent()` 只负责组合 UI 和绑定状态。建议把实际 UI 拆成独立 `@Composable`：

```kotlin
@Composable
private fun ComposePageScreen(
    detail: PageDetail?,
    errorMessage: String?,
    screenMode: ScreenMode?,
    onBackClick: () -> Unit,
    onRetry: () -> Unit
) {
    MaterialTheme {
        Scaffold(
            topBar = {
                // title / back
            }
        ) { paddingValues ->
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(paddingValues)
            ) {
                detail?.let {
                    PageContent(detail = it, screenMode = screenMode)
                } ?: PageEmpty(errorMessage = errorMessage, onRetry = onRetry)
            }
        }
    }
}
```

避免把网络请求、复杂状态转换、路由拼装都写进 Composable。Composable 应尽量是状态入参 + 事件回调。

事件回调约定：

- Composable 对外暴露语义化 callback，例如 `onBackClick`、`onRetryClick`、`onItemClick`。
- 实际点击绑定默认使用项目已有防抖点击 Modifier/组件；如果没有现成封装，先向用户确认新增方法路径，不要直接发明 `debounceClickable` / `singleClick`。
- 连续点击、长按、拖拽/滑动联动等交互允许不防抖，但需要在代码旁说明原因。

## MVVM 状态管理

新 Compose 页面默认采用 MVVM。

ViewModel 负责：

- 请求数据。
- 管理 loading/error/content 状态。
- 处理用户动作对应的业务逻辑。
- 仅在屏幕模式属于业务状态时才持有它；如果只是页面布局输入，可以由 Activity 的 `onScreenSizeChanged(screenMode)` 直接写入本地 Compose state。

页面层负责：

- 观察 ViewModel 暴露的状态，并转换为 Compose 可读 state。
- 渲染 UI。
- 把点击/重试/返回等事件传给 ViewModel 或 Activity。

### 当前示例工程的状态标准

如果 Compose 页面和 XML 页面只是 UI 技术栈不同、业务逻辑相同，优先共用同一个 ViewModel，不要因为 Compose 另起一套 `ComposeViewModel`。

当前示例工程采用独立 LiveData：

```kotlin
private val _loadingState = MutableLiveData<Boolean>()
val loadingState: LiveData<Boolean> = _loadingState

private val _detailState = MutableLiveData<PageDetail>()
val detailState: LiveData<PageDetail> = _detailState

private val _errorState = MutableLiveData<String?>()
val errorState: LiveData<String?> = _errorState
```

约定：

- `loadingState` 单独暴露，由 Activity 观察后统一调用 `showModalProgress()` / `hideModalProgress()`。
- content 和 error 分开暴露，页面分别渲染成功态和错误态。
- 不要为了 Compose 页面强行把 loading/content/error 聚合成 `UiState`，除非目标模块已有明确 StateFlow/UiState 规范。
- 更新 LiveData 时优先通过私有方法收口，例如 `updateDetail(detail)`、`updateErrorMessage(message)`，不要在多个分支里直接散写 `_detailState.value = ...`。

### StateFlow / UiState 适用场景

如果目标模块本来就是纯 Compose 页面，且已有 `collectAsStateWithLifecycle`、统一 `StateFlow` 规范，可以使用聚合状态：

```kotlin
data class ComposePageUiState(
    val loading: Boolean = false,
    val error: Throwable? = null,
    val data: List<Item> = emptyList(),
    val screenMode: ScreenMode? = null
)
```

ViewModel 示例：

```kotlin
class ComposePageViewModel : ViewModel() {
    private val _uiState = MutableStateFlow(ComposePageUiState())
    val uiState: StateFlow<ComposePageUiState> = _uiState.asStateFlow()

    fun loadData() {
        viewModelScope.launch {
            _uiState.update { it.copy(loading = true, error = null) }
            // request
        }
    }

    fun onScreenModeChanged(screenMode: ScreenMode) {
        _uiState.update { it.copy(screenMode = screenMode) }
    }
}
```

## 生命周期扩展

`ComposeExtensions.kt` 提供：

```kotlin
OnLifecycleEvent(Lifecycle.Event.ON_RESUME) { ... }
OnResume { ... }
OnPause { ... }
OnStart { ... }
OnStop { ... }
OnDestroy { ... }
```

这些扩展内部使用 `DisposableEffect` + `LocalLifecycleOwner` 注册/移除 `LifecycleEventObserver`。

用于 UI 侧轻量生命周期响应，例如恢复播放、暂停动画、刷新轻量状态。不要把重型请求都塞进 `OnResume`；页面首屏加载优先由 ViewModel 显式触发。

## Loading

`BaseActivity` 提供 Compose loading：

```kotlin
showModalProgress()
hideModalProgress()
```

它内部使用 `ComposeProgressDialog`，通过 `ComposeView` 设置 lifecycle owner 和 saved state owner，并展示 Lottie loading。

简单全局 loading 可以用这两个方法。当前示例工程把 `loadingState` 作为独立 LiveData，Activity 观察后统一弹 `showModalProgress()` / `hideModalProgress()`。复杂页面状态才考虑页面内 loading；不要同时使用弹窗 loading 和页面内 loading 表达同一件事。

## Compose Dialog

`BaseComposeDialog(...)` 是纯 Compose 全屏 Dialog helper：

```kotlin
BaseComposeDialog(
    visible = state.showDialog,
    onDismiss = { viewModel.dismissDialog() },
    dimAmount = 0.5f,
    cancelableOnTouchOutside = true,
    contentAlignment = Alignment.BottomCenter
) {
    DialogContent(...)
}
```

它支持：

- 全屏显示。
- 背景遮罩透明度。
- 点击外部关闭。
- 内容对齐方式。
- `enableScreenChangeListener` 和 `onScreenModeChange` 屏幕变化监听。

如果 Dialog 内容也需要横竖屏/折叠屏适配，可以打开：

```kotlin
BaseComposeDialog(
    visible = visible,
    onDismiss = onDismiss,
    enableScreenChangeListener = true,
    onScreenModeChange = { screenMode ->
        viewModel.onScreenModeChanged(screenMode)
    }
) {
    DialogContent()
}
```

## 屏幕尺寸 / 横竖屏 / 折叠屏监听

`BaseActivity.observeScreenSize()` 工作方式：

1. 如果 `screenSizeMonitor` 已存在，直接返回，避免重复监听。
2. 创建 `ScreenSizeChangeMonitor(this, listener)`。
3. 调用 `startLayoutListener()`。
4. 立即调用一次 `onScreenSizeChanged(ScreenSizeChangeMonitor.getCurrentMode(this))`。
5. 后续横竖屏、分屏、折叠屏展开/折叠等导致尺寸变化时继续回调。
6. `onDestroy()` 中会 `removeLayoutListener()`。

使用方式：

```kotlin
override fun onCreate(savedInstanceState: Bundle?) {
    super.onCreate(savedInstanceState)
    observeScreenSize()
}

override fun onScreenSizeChanged(screenMode: ScreenMode) {
    super.onScreenSizeChanged(screenMode)
    this.screenMode = screenMode
}
```

Compose UI 根据本地 `screenMode` 或 ViewModel 暴露的状态调整布局。不要只依赖传统 `onConfigurationChanged`，除非存量页面已有明确约定。

屏幕适配落地规则：

- 纯 UI 适配优先由 Activity 本地 `mutableStateOf<ScreenMode?>` 传入 Composable。
- Composable 中按字段局部派生尺寸、间距、列数、最大宽度等值；贴近具体字段写注释，说明没有统一语义 Token 才使用 `screenMode` 分支。
- 如果已有响应式语义 Token，直接使用该 Token，不要再拆 `screenMode` 分支。
- 只有当屏幕模式影响业务状态、跨页面共享或需要随请求参数变化时，才进入 ViewModel。

## Fragment 需求处理

当前 `ComposeScaffold` 库未提供 `BaseFragment`。如果用户要求新建 Compose Fragment，必须先确认方案，例如：

- 是否先补 `ComposeScaffold` 的 `BaseFragment`。
- 是否用普通 `Fragment + ComposeView` 临时承载。
- 是否改成 Activity 承载 Compose 页面。

未确认前不要自行新增不在库里的 BaseFragment，也不要假装已有 `com.yangcong345.composescaffold.BaseFragment`。

## 新建 Compose 页面检查清单

- 目标 module 是否已经依赖 `ComposeScaffold` 和 Compose 编译配置。
- Activity 是否继承 `com.yangcong345.composescaffold.BaseActivity`。
- 是否实现 `@Composable override fun ComposeContent()`。
- 是否避免 `setContentView` 和重复 `setContent`。
- 是否使用 MVVM，状态和请求在 ViewModel 中；XML / Compose 同业务是否共用 ViewModel。
- Compose UI 是否通过 state + event callback 组织。
- 是否需要 `observeScreenSize()` 和 `onScreenSizeChanged(screenMode)`。
- 纯 UI 屏幕适配是否通过 Activity 本地 state 传入 Composable，没有误放进 ViewModel。
- 多屏差异是否优先使用语义响应式 Token，没有抽整页 `ResponsiveConfig`。
- 重复元素大于 2 个时是否使用 Lazy 列表，没有手写重复 Composable。
- 点击事件是否使用项目已有 Compose 防抖点击能力；如需新增方法，是否已向用户确认路径。
- 文本是否使用项目 Compose 文本/字体/typography 约定，没有误用 XML 的 `DefaultText`。
- loading 是使用页面状态渲染，还是使用 `showModalProgress()` / `hideModalProgress()`，不要混用。
- 是否避免为了少量系统栏调用新增 `configSystemBars()` / `refreshSystemBars()` 这类与项目最新示例不一致的封装。
- Dialog 是否优先使用 `BaseComposeDialog`。
- Fragment 需求是否先向用户确认，因为当前库没有 Compose BaseFragment。
