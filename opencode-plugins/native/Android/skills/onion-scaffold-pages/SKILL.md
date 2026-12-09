---
name: onion-scaffold-pages
description: >-
  洋葱 Android 新页面搭建与页面改造约定：只使用 OM-Scaffold 的
  com.yangcong.scaffold.BaseActivity 和 com.yangcong.scaffold.BaseFragment，采用 MVVM
  架构；Dialog 使用 com.yangcong345.platform.view_utils.dialog.BaseFullScreenDialog。
  配合 ViewModelProvider / viewModels / activityViewModels、ViewBinding、ARouter、
  屏幕尺寸/横竖屏监听 observeScreenSize 与 onScreenSizeChanged。Use when creating,
  refactoring, reviewing, or explaining Android Activity/Fragment/Dialog pages or MVVM page structure.
---

# 洋葱页面搭建 / 改造（BaseActivity / BaseFragment + MVVM）

## 核心约定

新建或改造 Activity / Fragment 时，只关注这两个基类：

```kotlin
import com.yangcong.scaffold.BaseActivity
import com.yangcong.scaffold.BaseFragment
```

新建或改造全屏弹窗时，使用项目里 `RichTextDialog` 继承链对应的 BaseDialog：

```kotlin
import com.yangcong345.platform.view_utils.dialog.BaseFullScreenDialog
```

新页面统一采用 MVVM 架构，页面负责 UI、交互、导航和状态渲染；业务状态、请求和数据转换放到 `ViewModel`。

XML/ViewBinding 页面布局默认约定：

- 布局优先使用 `androidx.constraintlayout.widget.ConstraintLayout`。页面根容器、卡片、复杂横纵组合、居中对齐、等宽/等高、覆盖层和响应式位置变化，都先用约束表达；只有非常简单且确定的一维局部排列才允许使用 `LinearLayout`。
- XML 中所有文字展示控件必须使用 `com.yangcong345.defaulttext.DefaultText`，按钮文字优先使用 `DefaultButton` 或项目现有 DefaultText 体系组件；不要直接新增普通 `TextView` / `Button`。
- 目标模块 inflate `DefaultText` / `DefaultButton` 时，必须确认当前模块已声明 `implementation(libs.defalutText)`；没有则只给当前模块补该依赖，不顺手改其它模块。
- 同类型、同结构、同语义的重复元素大于 2 个时，使用 `RecyclerView`，并把 `Adapter` / `ViewHolder` 单独建 Kotlin 文件；Activity/Fragment 只负责设置 `LayoutManager`、绑定 adapter 和下发 UI 参数。
- 页面点击事件默认使用 `interceptClick` 防快速重复点击；不要直接新增 `setOnClickListener`。只有需要连续点击、长按、拖拽/滑动联动或第三方 API 强制要求原生 listener 时，才允许例外并在代码旁说明原因。

不要再为新页面使用这些旧基类/旧架构：

- `RxActivity`
- `RxFragment`
- `BaseMVPActivity`
- `BaseMVPFragment`
- `BaseVMActivity`
- `BaseVMFragment`
- 模块内二次封装的旧 `BaseActivity` / `BaseFragment` / MVP base
- `com.yangcong.scaffold.BaseDialogFragment`
- `com.yangcong.sup_dialog.base.BaseDialogFragment`

改造存量页面时，不要为了无关需求大规模迁移旧基类；只有在明确做页面改造/新页面搭建时，才按本规则迁到 `BaseActivity` / `BaseFragment` + MVVM，弹窗迁到 `BaseFullScreenDialog`。

## BaseActivity 能力

`com.yangcong.scaffold.BaseActivity` 提供：

- `mContext` 和 `getContext()`。
- `showModalProgress()` / `hideModalProgress()`。
- ActionBar 返回按钮处理。
- `attachBaseContext` 中的字体缩放 context 适配。
- 页面生命周期拦截能力。
- 屏幕尺寸监听：`observeScreenSize()` + `onScreenSizeChanged(screenMode)`。

Activity 新页面模板：

```kotlin
@Route(path = "/module/PageActivity")
class PageActivity : BaseActivity() {

    private val binding by lazy { ActivityPageBinding.inflate(layoutInflater) }
    private val viewModel by lazy { ViewModelProvider(this)[PageViewModel::class.java] }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        ARouter.getInstance().inject(this)
        setContentView(binding.root)
        initView()
        observeViewModel()
        viewModel.loadData()
    }

    private fun initView() {
        binding.back.interceptClick { finish() }
    }

    private fun observeViewModel() {
        viewModel.detailState.observe(this) { detail ->
            renderDetail(detail)
        }
        viewModel.errorState.observe(this) { message ->
            renderError(message)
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

常见初始化顺序：

1. `super.onCreate(savedInstanceState)`。
2. `ARouter.getInstance().inject(this)`，如果页面使用 `@Autowired`。
3. 校验参数，失败时 toast + `finish()` + `return`。
4. 状态栏、导航栏、刘海、横竖屏相关配置。
5. `setContentView(binding.root)`。
6. `initView()` / `observeViewModel()` / 触发初始请求。

## BaseFragment 能力

`com.yangcong.scaffold.BaseFragment` 提供：

- 页面可见性统计：`onPageStart()` / `onPageEnd()`。
- 通过 `setUserVisibleHint`、`onHiddenChanged`、`onResume/onPause` 判断页面开始和结束。
- `attachBaseContext` 同类的字体缩放 context 适配。
- 屏幕尺寸监听：`observeScreenSize()` + `onScreenSizeChanged(screenMode)`。

Fragment 新页面模板：

```kotlin
class PageFragment : BaseFragment() {

    private var _binding: FragmentPageBinding? = null
    private val binding get() = _binding!!
    private val viewModel by viewModels<PageViewModel>()

    override fun onCreateView(
        inflater: LayoutInflater,
        container: ViewGroup?,
        savedInstanceState: Bundle?
    ): View {
        _binding = FragmentPageBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        initView()
        observeViewModel()
        viewModel.loadData()
    }

    private fun observeViewModel() {
        viewModel.uiState.observe(viewLifecycleOwner) { state ->
            render(state)
        }
    }

    override fun onDestroyView() {
        _binding = null
        super.onDestroyView()
    }
}
```

如果项目附近代码仍使用 `lateinit var binding`，可以保持一致；但新 Fragment 推荐 `_binding` + `onDestroyView` 清理，避免 View 销毁后访问旧 binding。

## ViewModel 配合方式

Activity 获取页面级 ViewModel：

```kotlin
private val viewModel by lazy { ViewModelProvider(this)[PageViewModel::class.java] }
```

Fragment 获取自身 ViewModel：

```kotlin
private val viewModel by viewModels<PageViewModel>()
```

Fragment 与 Activity 共享 ViewModel：

```kotlin
private val sharedViewModel by activityViewModels<PageSharedViewModel>()
```

如果当前模块没有使用 KTX delegate，也可以用：

```kotlin
viewModel = ViewModelProvider(this)[PageViewModel::class.java]
```

观察 LiveData：

```kotlin
// Activity
viewModel.detailState.observe(this) { detail -> renderDetail(detail) }
viewModel.errorState.observe(this) { message -> renderError(message) }
viewModel.loadingState.observe(this) { show ->
    if (show) {
        showModalProgress()
    } else {
        hideModalProgress()
    }
}

// Fragment
viewModel.detailState.observe(viewLifecycleOwner) { detail -> renderDetail(detail) }
```

协程任务放在 ViewModel 的 `viewModelScope`；页面侧只做点击触发和状态观察。不要在 Activity/Fragment 里直接堆网络请求和复杂数据转换。

如果 XML 和 Compose 只是 UI 写法不同、业务逻辑相同，优先共用同一个 ViewModel。不要仅因为 UI 技术栈不同就拆出 `XmlViewModel` / `ComposeViewModel` 两套请求和状态。

## UI State 推荐

ViewModel 对页面暴露稳定状态，而不是让页面拼接大量业务判断。当前示例工程采用独立 LiveData 标准，loading、content、error 不聚合：

```kotlin
private val _loadingState = MutableLiveData<Boolean>()
val loadingState: LiveData<Boolean> = _loadingState

private val _detailState = MutableLiveData<PageDetail>()
val detailState: LiveData<PageDetail> = _detailState

private val _errorState = MutableLiveData<String?>()
val errorState: LiveData<String?> = _errorState
```

页面根据状态渲染：

```kotlin
private fun observeViewModel() {
    viewModel.detailState.observe(this) { detail ->
        renderDetail(detail)
    }
    viewModel.errorState.observe(this) { message ->
        renderError(message)
    }
    viewModel.loadingState.observe(this) { show ->
        if (show) {
            showModalProgress()
        } else {
            hideModalProgress()
        }
    }
}
```

Loading 组件优先复用当前模块已有组件，如 `OnionLoadingView`、页面已有 `loadingView`。当前示例工程把 `loadingState` 单独暴露，由 Activity 调用 `showModalProgress()` / `hideModalProgress()` 作为标准弹 loading 示例；不要把 loading 混入大而全的 `UiState` 后再由页面拆解。

如果目标模块已有明确聚合 `UiState` 规范，可以沿用模块规范，但不要为了新示例页面默认生成聚合对象。

## BaseDialog：BaseFullScreenDialog

新建全屏弹窗或需要适配横竖屏、Pad、折叠屏的弹窗时，默认使用：

```kotlin
import com.yangcong345.platform.view_utils.dialog.BaseFullScreenDialog
```

参考当前项目 `RichTextDialog` 的继承链：

```kotlin
class RichTextDialog : OperationBaseDialog()

abstract class OperationBaseDialog : BaseFullScreenDialog()
```

`BaseFullScreenDialog` 常见模板方法：

- `getInternalView(inflater, container)`：返回弹窗内部 View，通常在这里 inflate ViewBinding。
- `initView(view)`：初始化 View。
- `startScreenListener()`：启动屏幕模式监听。
- `onScreenModeChange(screenMode)`：横竖屏、Pad、折叠屏等屏幕模式变化回调。

推荐弹窗模板：

```kotlin
class PageDialog : BaseFullScreenDialog() {

    private lateinit var binding: DialogPageBinding

    override fun getInternalView(inflater: LayoutInflater, container: ViewGroup?): View {
        binding = DialogPageBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun initView(view: View) {
        binding.close.interceptClick {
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

如果是运营弹窗、富文本弹窗或图片弹窗，优先参考 `OperationBaseDialog`：

```kotlin
abstract class OperationBaseDialog : BaseFullScreenDialog() {
    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        startScreenListener()
        super.onViewCreated(view, savedInstanceState)
    }

    open fun getFoldMaxWidth(): Int = 327

    fun changeBaseView(screenMode: ScreenMode, scrollView: ScrollView) {
        if (screenMode == ScreenMode.FOLD ||
            screenMode == ScreenMode.SM ||
            screenMode == ScreenMode.PAD_SM
        ) {
            scrollView.setMatchConstraintMaxWidth(getFoldMaxWidth().toPx())
        } else {
            scrollView.setMatchConstraintMaxWidth(490.toPx())
        }
        scrollView.setMatchConstraintMaxHeight(ScreenUtils.getWindowHeight())
    }
}
```

`RichTextDialog` 的 Builder 写法也可以复用：用 `Builder : BaseFullBuilder` 收集参数，通过 `arguments` 传入 Dialog，回调字段使用 `@Transient`，避免序列化问题。

```kotlin
class Builder : BaseFullBuilder {
    var title: String = ""
    var isCancellable: Boolean = false

    @Transient
    var onCloseButtonClick: OnDialogClickListener2? = null

    override fun build(): BaseFullScreenDialog {
        return newInstance(this)
    }
}
```

不要再为新弹窗使用 `com.yangcong.scaffold.BaseDialogFragment` 或 `com.yangcong.sup_dialog.base.BaseDialogFragment`。如果是存量弹窗小改，先保持原结构；只有新建或明确改造弹窗时迁到 `BaseFullScreenDialog`。

## 横竖屏 / 屏幕尺寸监听如何工作

`BaseActivity` 和 `BaseFragment` 都提供：

```kotlin
observeScreenSize()
onScreenSizeChanged(screenMode)
```

### BaseActivity

调用 `observeScreenSize()` 后：

1. 如果内部 `screenSizeMonitor` 已存在，直接返回，避免重复监听。
2. 创建 `ScreenSizeChangeMonitor(this, listener)`。
3. 调用 `startLayoutListener()` 开始监听屏幕尺寸变化。
4. 立即调用一次 `onScreenSizeChanged(ScreenSizeChangeMonitor.getCurrentMode(this))`，让页面拿到当前屏幕模式。
5. 后续分屏、横竖屏、折叠屏展开/折叠等导致尺寸变化时，再回调 `onScreenSizeChanged(screenMode)`。

Activity 使用方式：

```kotlin
override fun onCreate(savedInstanceState: Bundle?) {
    super.onCreate(savedInstanceState)
    setContentView(binding.root)
    observeScreenSize()
}

override fun onScreenSizeChanged(screenMode: ScreenMode) {
    super.onScreenSizeChanged(screenMode)
    adapterScreenMode(screenMode)
}
```

### BaseFragment

调用 `observeScreenSize()` 后：

1. 如果内部 `screenSizeMonitor` 已存在，直接返回。
2. 通过 `getContext()` / `getActivity()` 找到 `AppCompatActivity`。
3. 如果拿不到 `AppCompatActivity`，直接返回，不影响 Fragment 正常运行。
4. 创建 `ScreenSizeChangeMonitor(activity, listener)` 并启动监听。
5. 立即根据当前 Activity 调用一次 `onScreenSizeChanged(currentMode)`。
6. `onDestroyView()` 时会把 `screenSizeMonitor` 置空。

Fragment 推荐在 `onViewCreated` 中调用：

```kotlin
override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
    super.onViewCreated(view, savedInstanceState)
    observeScreenSize()
}

override fun onScreenSizeChanged(screenMode: ScreenMode) {
    super.onScreenSizeChanged(screenMode)
    adapterScreenMode(screenMode)
}
```

### 与 onConfigurationChanged 的关系

新页面需要响应横竖屏、分屏、折叠屏时，优先使用 `observeScreenSize()`。只有存量页面已经依赖 `onConfigurationChanged`，或 manifest 已明确配置 `configChanges` 且附近代码就是这么处理时，才继续沿用 `onConfigurationChanged`。

横屏/Pad/刘海适配仍应参考当前项目已有工具：

- `NotchModeUtil`
- `WindowInsertHelper`
- `NavigationBarUtil`
- `StatusBarUtil`

## 路由与参数

需要对外跳转的 Activity 使用 ARouter：

```kotlin
@Route(path = "/module/PageActivity")
class PageActivity : BaseActivity() {
    @Autowired
    @JvmField
    var id: String = ""
}
```

`onCreate` 中调用：

```kotlin
ARouter.getInstance().inject(this)
```

参数为空或非法时，尽早返回：

```kotlin
if (id.isEmpty()) {
    OmToastManager.show("参数错误")
    finish()
    return
}
```

Fragment 参数优先使用 `arguments` 或 Navigation args；不要依赖非默认构造函数传参。

## 改造检查清单

新增或改造页面前后检查：

- 是否只使用 `com.yangcong.scaffold.BaseActivity` 或 `com.yangcong.scaffold.BaseFragment`。
- 新建弹窗是否使用 `com.yangcong345.platform.view_utils.dialog.BaseFullScreenDialog`。
- 是否避免引入 Rx/MVP/旧 VM base/模块旧 base。
- 是否避免为新弹窗引入旧 `BaseDialogFragment`。
- 是否使用 MVVM，业务状态和请求是否在 ViewModel 中。
- XML / Compose 同一业务页面是否优先共用一个 ViewModel。
- Activity 是否使用 `ViewModelProvider(this)`，Fragment 是否使用 `viewModels` / `activityViewModels` 或等价 `ViewModelProvider`。
- Fragment 是否用 `viewLifecycleOwner` 观察 LiveData。
- ViewBinding 生命周期是否正确，Fragment 是否避免 View 销毁后访问 binding。
- 是否需要 `observeScreenSize()`；如需要，是否重写 `onScreenSizeChanged(screenMode)`。
- 弹窗是否需要 `startScreenListener()`；如需要，是否重写 `onScreenModeChange(screenMode)`。
- 横竖屏、Pad、刘海、导航栏适配是否参考附近页面工具类。
- XML 页面是否优先使用 `ConstraintLayout`，没有默认用 `LinearLayout` 堆层级。
- XML 文字控件是否使用 `DefaultText` / `DefaultButton`，并确认当前模块有 `implementation(libs.defalutText)`。
- 重复元素大于 2 个时是否使用 `RecyclerView`，且 Adapter/ViewHolder 是否单独文件。
- 点击事件是否默认使用 `interceptClick`，没有新增普通 `setOnClickListener`。
- ARouter 页面是否有 `@Route` 和 `ARouter.inject`。
- 参数错误、loading、错误态、重试是否有明确处理。
