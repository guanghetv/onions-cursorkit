---
name: android-best-practice-project
description: >-
  Android 最佳实践工程 Skill。Use whenever the user asks the AI to generate, update,
  refactor, review, or explain Android project code, especially Activity pages, XML +
  ViewBinding, Compose, ViewModel, Retrofit, loading, tracking, screen adaptation,
  ImageLoader, Gradle setup, resources, comments, or code style. This skill gives AI
  a self-contained best-practice reference and orchestrates the more specific Onion
  Android skills when implementing concrete details.
---

# Android 最佳实践工程 Skill

## 目标

当用户让 AI 生成、改造、审查或解释 Android 工程代码时，优先使用本 skill。它把页面搭建、ViewModel、接口、loading、埋点、图片、横竖屏适配、资源放置和代码风格串起来，帮助 AI 按项目最新约定产出代码。

本 skill 是自洽的最佳实践说明，不依赖任何本机路径、固定 demo 包或具体业务文件名。使用时直接按本 skill 的规则生成；不要要求目标项目里先存在某个示例目录，也不要照抄任何本机路径。

不要把教学 demo 中的临时取舍提升为通用业务标准。使用本 skill 生成代码时，要明确区分“业务通用规则”和“demo 教学特例”。

## 先调用哪些单独 skill

本 skill 是 AI 生成 Android 内容时的总入口。具体能力点要联动已有单独 skill：

- 页面基类、XML、ViewBinding、MVVM：`onion-scaffold-pages`
- 文字控件、字体、DefaultText/DefaultButton：`default-text`
- Compose 页面、ComposeScaffold、`ComposeContent()`：`onion-compose-scaffold`
- Retrofit、Header、ServiceFactory：`onion-network`
- 埋点 Tracer、`PointManager.postPoint`：`onion-points`
- 图片加载、`ImageLoader`：`onion-image-loader`
- 状态栏、导航栏、刘海、`ScreenMode`：`onion-view-utils`
- `toPx()`、`interceptClick`、基础扩展：`onion-core-utils`
- 权限、WebView、播放器、开关等专项能力按需调用对应 skill

如果用户的需求只涉及其中一个专项能力，优先使用对应专项 skill；如果用户要求生成或审查 Android 页面、工程示例、最佳实践代码或跨多个能力点的内容，使用本 skill 统筹。

## 推荐产物结构

文件命名要表达业务场景，不要使用泛泛的 `DemoActivity`。如果用户明确要求生成学习型示例，可以按用户指定包结构放置；如果是正常业务开发，遵循目标模块已有包结构。

推荐产物通常包含：

```text
XxxXmlActivity.kt
XxxComposeActivity.kt
XxxViewModel.kt
XxxApiService.kt
XxxModels.kt
XxxTracer.kt
res/
  layout/activity_xxx_xml.xml
  drawable/xxx_*.xml
  values/colors.xml
```

说明：

- XML 和 Compose 页面可以同时存在，用于对比两种 UI 写法。
- 正常业务中通常是一个 Activity 对应一个 ViewModel。
- 当前 demo 如果为了教学对照而共用 ViewModel，必须标注这是 demo 取舍，不作为通用业务规则。
- 生成 Kotlin 业务代码时，`Activity`、`ViewModel`、`ApiService`、`Models`、`Tracer` 等职责文件要拆开；不要把接口、数据模型、mock 数据和 ViewModel 都塞进同一个 `.kt` 文件。
- `Models` 文件可集中放同一页面的 request / response / domain data class；除这类强相关模型外，新增类默认单独成文件。
- 不生成 `MockXxxApiService` / `FakeXxxApiService` 这类接口实现类。接口不明确时先给 Retrofit `ApiService` 骨架和页面默认展示数据，后续由人补真实路径、参数和响应结构。

## Gradle 配置

如果示例包含 XML + Compose，需要确认目标 module 已配置：

```kotlin
buildFeatures {
    viewBinding = true
    compose = true
}

composeOptions {
    kotlinCompilerExtensionVersion = "<与当前 Kotlin 匹配的版本>"
}
```

常见依赖参考当前项目已有版本目录，不要臆造版本：

```kotlin
implementation(platform(libs.composeBom))
implementation(libs.composeUi)
implementation(libs.composeUiGraphics)
implementation(libs.composeUiToolingPreview)
implementation(libs.composeMaterial3)
implementation(libs.composeActivity)
implementation(libs.composeViewmodel)
implementation(libs.composeScaffold)
implementation(libs.imageloader)
implementation(libs.coreViewUtils)
```

`composeScaffold` 推荐参考主工程配置：

```toml
composeScaffold = "com.yangcong345.platform:om-compose-scaffold:<当前项目版本>"
```

移动端任务默认不主动执行完整 Gradle 编译、依赖下载或 assemble。只做 IDE 诊断 / 静态检查；如必须完整编译，先问用户。

## XML + ViewBinding 页面

XML 页面使用 `com.yangcong.scaffold.BaseActivity`，页面只负责 UI、交互、状态观察和渲染，不直接发网络请求。

典型职责：

- `onCreate` 中配置系统栏、inflate ViewBinding、`setContentView`、`observeScreenSize`、`initView`、`observeViewModel`、触发首屏请求。
- `initView` 中绑定点击事件，点击里先做语义化埋点，再执行动作。
- `observeViewModel` 中分别观察内容、错误和 loading。
- 成功态、错误态、空态分方法渲染。
- 屏幕模式变化由 Activity 在 `onScreenSizeChanged(screenMode)` 中直接处理。

XML 布局默认规则：

- 布局优先使用 `androidx.constraintlayout.widget.ConstraintLayout`。页面根容器、卡片、复杂横纵组合、居中对齐、等宽/等高、覆盖层和响应式位置变化，都先用约束表达；只有非常简单且确定的一维局部排列才允许使用 `LinearLayout`。
- XML 中所有文字展示控件必须使用 `com.yangcong345.defaulttext.DefaultText`，按钮文字优先使用 `DefaultButton` 或项目现有 DefaultText 体系组件；不要直接新增普通 `TextView` / `Button`。
- 目标模块 inflate `DefaultText` / `DefaultButton` 时，必须确认当前模块已声明 `implementation(libs.defalutText)`；没有则只给当前模块补该依赖。
- 同类型、同结构、同语义的重复元素大于 2 个时，使用 `RecyclerView`，并把 `Adapter` / `ViewHolder` 单独建 Kotlin 文件；Activity/Fragment 只负责设置 `LayoutManager`、绑定 adapter 和下发 UI 参数。
- 点击事件默认使用 `interceptClick` 防快速重复点击；不要直接新增 `setOnClickListener`。只有需要连续点击、长按、拖拽/滑动联动或第三方 API 强制要求原生 listener 时，才允许例外并在代码旁说明原因。

标准 loading 示例：

```kotlin
viewModel.loadingState.observe(this) { show ->
    if (show) {
        showModalProgress()
    } else {
        hideModalProgress()
    }
}
```

XML 页面必须默认使用 `interceptClick` 防快速点击；dp 转 px 使用项目已有 `toPx()`，不要新增局部 `dp()` 扩展。

页面需要 Toast 提示时，使用项目封装 `com.yangcong345.foundation.toast.OmToastManager`，不要直接使用系统 `Toast.makeText(...)`：

```kotlin
OmToastManager.show("操作成功")
OmToastManager.showLong("网络异常，请稍后重试")
```

## Compose 页面

Compose 页面使用：

```kotlin
import com.yangcong345.composescaffold.BaseActivity
```

Activity 继承 ComposeScaffold 的 `BaseActivity` 后，不要手动 `setContent`，只实现：

```kotlin
@Composable
override fun ComposeContent() {
    PageTheme {
        PageScreen(...)
    }
}
```

Activity 负责：

- `onCreate` 中配置系统栏、`observeScreenSize()`、观察 ViewModel、触发首屏请求。
- Figma 生成页和新 Compose 页面默认使用沉浸式状态栏：调用 `NotchModeUtil.setNotchMode(this)`、透明状态栏能力和 `WindowInsertHelper.setInvadeSystemBar(window, invadeStatusBar = true, invadeNavigationBar = false)`；背景和页面根节点允许侵入状态栏，但顶部标题栏、返回按钮等可交互内容要参考 `UserInfoActivity` 使用 `WindowInsets.statusBars.asPaddingValues().calculateTopPadding()` 避让真实系统时间和图标。不要给整页根节点统一加顶部空白 padding，也不要让标题栏内容与状态栏重叠。
- Figma 里的系统状态栏时间、电量、Wi-Fi、信号等只作为设计参考，不生成真实页面节点；返回、关闭、箭头等图标必须导出资源并用 `ImageView` / Compose `Image` 渲染，不要用文字字符伪造。
- 观察 LiveData 后写入 Activity 本地 `mutableStateOf`。
- `onScreenSizeChanged(screenMode)` 中先调用 `super.onScreenSizeChanged(screenMode)`，再写入本地 `screenMode`，供 Composable 派生布局。
- 调用 `showModalProgress()` / `hideModalProgress()`。
- 路由、登录跳转、`finish()` 等 Activity 能力。

Composable 负责：

- 接收状态入参和 callback。
- 根据 `detail`、`errorMessage`、`screenMode` 渲染 UI。
- 本地 UI 状态（如弹窗显隐）使用 `remember { mutableStateOf(...) }`。
- 生命周期曝光可使用 `OnResume { ... }`。

不要为了少量系统栏调用新增 `configSystemBars()` / `refreshSystemBars()` 这类封装。当前示例中系统栏配置直接写在生命周期方法中。

ComposeScaffold 的 `BaseActivity.onScreenSizeChanged(screenMode)` 只负责更新 `OITokens`；不要在生成代码中新增或重写 `onTokensUpdated()`。所有屏幕模式分支都由子类 `onScreenSizeChanged(screenMode)` 写入本地 state 后传给 Composable。

## ViewModel 状态标准

正常业务中，一个 Activity 对应一个 ViewModel。不要把“当前 demo 为教学对照共用 ViewModel”当成通用规则。

本 skill 推荐独立状态：

```kotlin
private val _loadingState = MutableLiveData<Boolean>()
val loadingState: LiveData<Boolean> = _loadingState

private val _detailState = MutableLiveData<PageDetail>()
val detailState: LiveData<PageDetail> = _detailState

private val _errorState = MutableLiveData<String?>()
val errorState: LiveData<String?> = _errorState
```

规则：

- loading 不聚合进 `UiState`；Activity 观察后使用标准弹 loading。
- content 和 error 分开，页面分别渲染成功态和错误态。
- 更新 LiveData 通过私有方法收口，例如 `updateDetail(detail)`、`updateErrorMessage(message)`。
- 请求放在 `viewModelScope.launch` 中。
- `runCatching` 的成功/失败分支分别更新状态和上报结果埋点。

如果目标业务模块已有统一 `StateFlow/UiState` 规范，可以沿用模块规范；但 AI 生成通用 Android 页面示例或最佳实践参考代码时，默认展示独立 LiveData 写法。

## 网络接口

接口定义使用 Retrofit 注解。缺少接口文档时，默认生成 `POST` 请求骨架，路径、参数和响应结构用业务命名占位，后续由人按接口文档调整；不要默认生成 `GET` 请求或 mock service 实现类：

```kotlin
data class PageDetailRequest(val id: String)

interface PageApiService {
    @POST("/api/page/detail")
    @Headers("${NetworkUtils.KEY_IGNORE_TOKEN}:${NetworkUtils.VALUE_IGNORE_TOKEN}")
    suspend fun getPageDetail(@Body request: PageDetailRequest): PageDetailResponse
}
```

真实业务接入时：

- 按 `onion-network` 使用 `ServiceFactory.newService(...)` 和真实 baseUrl。
- DTO / Request 与页面 Domain Model 分开，并放入 `XxxModels.kt` 这类独立模型文件。
- DTO 的 `toDomain()` 负责转换为页面模型。

说明：

- 即使只是示例或页面联调，也不要生成 `MockXxxApiService` 类来实现接口，避免把临时模拟实现误导为业务结构。
- 页面需要默认数据时，可在 ViewModel 内提供私有的默认 Domain 数据方法，或在 `Models` 文件中提供轻量默认值；不要让默认数据伪装成网络接口实现。
- 如果只是示例或很薄的 DTO 转换，可以由 ViewModel 直接持有通过 `ServiceFactory.newService(...)` 创建的 service。
- 真实业务若涉及多数据源、缓存、复用、复杂转换，再抽 Repository。

## 埋点

新增 Kotlin 业务代码优先新建或复用 `XxxTracer`：

```kotlin
object PageTracer {
    private const val CATEGORY_SITE = "site"

    fun clickButton(button: String) {
        PointManager.postPoint("click_Page_Button", CATEGORY_SITE, mapOf("button" to button))
    }
}
```

规则：

- 页面只调用语义化方法，不直接散落 eventKey、category 和 map。
- eventKey、category、参数 key 以埋点文档或同类代码为准。
- 网络结果埋点只在成功/失败确定后上报。
- 参数只传稳定字符串、数字、布尔值或 id；不要传 Throwable、Context、View、完整响应体或敏感信息。
- 如果 XML / Compose 是同一个 demo 的两个示例，可以通过 `page = "xml" / "compose"` 区分来源。

## 图片加载

XML 页面优先使用项目封装：

```kotlin
ImageLoader.builder(binding.avatar, avatarUrl)
    .placeholder(R.drawable.avatar_placeholder)
    .error(R.drawable.avatar_placeholder)
    .isCircle()
    .show()
```

Compose 页面如果没有统一 Compose 图片封装，使用 `AndroidView + ImageLoader`：

```kotlin
AndroidView(
    factory = { context ->
        ImageView(context).apply {
            scaleType = ImageView.ScaleType.CENTER_CROP
        }
    },
    update = { imageView ->
        ImageLoader.builder(imageView, avatarUrl)
            .placeholder(R.drawable.avatar_placeholder)
            .error(R.drawable.avatar_placeholder)
            .isCircle()
            .show()
    }
)
```

不要在普通业务头像、banner、封面里直接写 Glide。

## 横竖屏、沉浸式和屏幕适配

页面需要展示：

- `NotchModeUtil.setNotchMode(this)`
- `StatusBarUtil`
- `NavigationBarUtil`
- `WindowInsertHelper`
- `observeScreenSize()`
- `onScreenSizeChanged(screenMode)`
- `ScreenMode.SM` / `FOLD` / Pad 分档

当前示例要求：

- 竖屏显示状态栏。
- 横屏隐藏状态栏。
- 导航栏保持隐藏。
- 屏幕模式只影响布局时，Activity 直接处理，不要绕到 ViewModel。

XML 可通过 `updateLayoutParams`、`toPx()`、按钮方向、字号等模拟差异。

Compose 可通过 `screenMode` 派生 `isCompact`、最大宽度、按钮排列等。

## 资源和切图

资源命名要带业务前缀，避免泛泛的 `demo_bg` 污染全局。

建议：

- 背景、按钮、tag 等 XML drawable 放 `res/drawable`。
- 头像/图片占位图使用明确命名，如 `learning_avatar_placeholder`。
- 颜色放 `values/colors.xml`，避免在多个 XML 中重复写魔法色值。
- 2 倍图放 `drawable-xxhdpi`。
- 多密度切图按 Android 密度目录放置，不要把所有位图都塞进 `drawable`。

## 代码风格

最佳实践工程是给 AI 参考的，代码要能让 AI 学到“为什么这么写”。

规则：

- 新增类写类注释，说明职责和边界。
- 重要方法写方法注释。
- 关键逻辑写少量注释，避免逐行废话。
- 方法名和参数列表尽量保持一行。
- 方法调用参数列表尽量保持一行，除非单行明显影响可读性。
- 不顺手重构无关代码。
- 不新增本地 `dp()` 扩展，优先用 `toPx()`。
- 文件名和类名保持一致。

## 检查清单

生成或审查 Android 最佳实践工程相关代码时检查：

- 是否明确 demo 目标和放置目录。
- Activity / ViewModel / ApiService / Models / Tracer 命名是否表达业务。
- Activity / ViewModel / ApiService / Models / Tracer 是否按职责拆成独立文件，没有把多个顶层职责塞进 ViewModel 文件。
- XML 页面是否包含点击、状态观察、loading、成功态、错误态、图片加载、屏幕适配。
- XML 页面是否优先使用 `ConstraintLayout`，文字控件是否使用 `DefaultText` / `DefaultButton`。
- XML 页面如果使用 DefaultText 体系，当前模块是否声明 `implementation(libs.defalutText)`。
- 重复元素大于 2 个时是否使用 `RecyclerView`，且 Adapter/ViewHolder 是否单独文件。
- 点击事件是否默认使用 `interceptClick`，没有新增普通 `setOnClickListener`。
- Compose 页面是否继承 ComposeScaffold `BaseActivity`，并实现 `ComposeContent()`。
- Compose 页面是否避免手动 `setContent`。
- 正常业务是否保持一个 Activity 对应一个 ViewModel。
- 是否没有生成 `MockXxxApiService` / `FakeXxxApiService` 这类接口实现类。
- 接口文档缺失时，Retrofit 方法是否默认按 `@POST` + request body 骨架生成，等待人补真实契约。
- loading 是否独立，是否用 `showModalProgress()` / `hideModalProgress()`。
- ViewModel 是否通过私有方法更新 LiveData。
- Retrofit、Header、DTO、Domain 转换是否清楚。
- 埋点是否集中在 Tracer，页面是否只调用语义化方法。
- 图片加载是否复用 `ImageLoader`。
- 屏幕适配是否使用 `ScreenMode`，而不是只靠横竖屏枚举。
- 是否没有生成 `configSystemBars()` / `refreshSystemBars()` 这类不符合当前示例的封装。
- 是否使用 `toPx()` 而不是本地 dp 扩展。
- Toast 提示是否使用 `OmToastManager.show(...)` / `showLong(...)`，没有直接使用系统 `Toast.makeText(...)`。
- 资源和切图是否放在合适目录。
- 是否完成 IDE 诊断检查；移动端默认不跑完整 Gradle 编译。
