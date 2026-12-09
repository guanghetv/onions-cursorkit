---
name: hm-harmony-app-guide
description: >-
  统一 YCMathHarmony 的 HarmonyOS 应用架构、ArkTS 代码风格、页面与状态管理、私仓 SDK 选型和业务模块实现方式。编写或修改 .ets 业务代码、创建页面或模块、接入网络/路由/存储/UI/弹窗/埋点/远程配置/下载/AI 能力，或用户提到 Harmony 应用规范、最佳实践、模块模板时使用。
---

# Harmony 应用开发指南

完整的人类可读规范见：[Harmony 应用开发规范指南](https://guanghe.feishu.cn/docx/LoDqd0TeQodJd8xXCJmcDOuAnFf)。

本 Skill 负责约束 Agent 的实现行为。具体 SDK API 以同目录各 `hm-yc-*` Skill 为准，不在此重复维护。

## 开始开发前

1. 阅读目标模块及相邻模块的现有实现，确认其分层、命名、空安全和异步风格。
2. 根据需求读取对应 SDK Skill；涉及多个能力时全部读取。
3. 优先复用仓库已有 Manager、Helper、ViewModel、组件和模型。
4. 明确页面状态、失败路径、路由回退、登录态和隐私边界后再编码。
5. 只修改需求直接相关的代码，禁止顺手重构和无关格式化。

## 工程分层

| 目录 | 职责 | 约束 |
|------|------|------|
| `product/phone` | App 壳、启动任务、Entry、全局 Provider | SDK 全局初始化只放 App 层并执行一次 |
| `features/*` | 独立业务特性、页面、业务编排 | 模块间通过公开导出、路由或回调协作 |
| `commons/*` | 跨特性复用的用户态、Bridge、授权等能力 | 不依赖具体业务页面，不承载产品专属 UI |
| `library/*` | 通用基础库或组件 | 不反向依赖 `features/*` |

依赖方向保持为：

```text
product -> features -> commons/library -> 私仓 SDK
```

禁止：

- 从 `commons/*` 或 `library/*` 反向依赖具体 `features/*`。
- 为单一页面创建全局 Manager。
- 在页面中重复实现网络、Token、路由、存储、下载队列或弹窗基础设施。
- 直接从私仓 SDK 深层路径导入未公开实现；确有历史限制时先搜索本仓先例。

## 代码组织

按职责选择结构，不要求每个模块机械创建全部类型：

| 类型 | 职责 |
|------|------|
| `Page` / `Component` | 渲染、状态绑定、用户事件入口 |
| `ViewModel` | 业务请求、业务状态转换、页面无关编排 |
| `Manager` | 跨页面共享且有生命周期的状态或能力 |
| `Helper` | 无持久状态的流程复用；不得演变为万能工具类 |
| `Model` / `Request` / `Response` | 明确接口和领域数据结构 |
| `Tracer` | 埋点字段组装与事件上报 |

要求：

- 页面只组织交互，不直接配置底层 SDK。
- 请求和响应使用明确类型；仅动态键值场景使用 `Record`。
- 对外方法表达业务意图，例如 `loginByPassword`，避免 `doAction`、`handleData`。
- 一个方法只承担一个主要阶段；复杂流程拆成可读的步骤。
- 公共导出从模块 `Index.ets` 暴露，业务代码避免深路径耦合。

## 页面与组件

- 新增或修改页面、组件时必须优先使用 `@ComponentV2`；所有新增或修改的状态装饰器统一采用 V2 模型。
- 组件内部状态使用 `@Local`，父组件输入使用 `@Param`，事件回调使用 `@Event`。
- 跨层级共享按需使用 `@Provider` / `@Consumer`；状态监听使用 `@Monitor`；派生状态优先使用 `@Computed`。
- 需要观察类对象字段时使用 `@ObservedV2` / `@Trace`，不要用多个页面布尔状态手工同步对象变化。
- 新代码禁止使用 `@Component`、`@State`、`@Prop`、`@Link`、`@Provide`、`@Consume`、`@Observed` 等 V1 状态模型；仅在系统 API、三方组件或存量 V1 组件互操作确实无法迁移时例外，并沿用目标代码路径的兼容方式。
- 页面负责路由参数、页面级状态、生命周期和业务组件组装。
- 可复用 UI 拆为 `Component`；只在单页使用且逻辑简单的 Builder 可留在页面内。
- 组件参数保持最小化，优先传领域数据和事件回调，避免传入整个 Page 或 ViewModel。
- 可变状态归属唯一持有者；子组件通过回调上报意图，不直接修改父页面业务状态。
- `aboutToAppear`、`onPageShow` 等生命周期中的任务必须可重复执行或有明确幂等保护。
- 页面销毁后不得继续更新 UI；长任务、监听器和订阅按现有 SDK 能力及时释放。
- 列表必须使用稳定 key，分页加载区分首次加载、加载更多、空态和失败态。

## 状态与数据流

- 页面私有状态保留在页面或组件，跨页面共享状态才进入 Manager。
- 接口原始数据先在 ViewModel/Model 层转换，再交给 UI 展示。
- 同一业务事实只保留一个可信来源，禁止 Page、Helper、Manager 各存一份可变副本。
- 派生状态通过计算获得，避免手工同步多个布尔变量。
- 缓存必须明确作用域、有效期、失效时机和用户切换行为。
- 用户退出或切号时，清理所有与用户绑定的内存态和持久化缓存。

## ArkTS 编码约束

### 类型与空安全

- 禁止无必要的 `any`、`Object` 和强制类型断言。
- 路由参数沿用本仓写法：`this.params['key'] as string ?? ''`。
- 对可空值先定义缺省行为，不使用非空断言掩盖问题。
- 接口字段与服务端契约一致；页面展示模型可单独转换。

### 异步与错误

- `async` 方法直接返回业务结果，让异常自然 reject。
- 只有在需要补充上下文、回滚或转换错误时才 `catch`。
- 禁止在 `catch` 中把异常对象当正常业务结果返回。
- 页面触发异步任务时必须处理失败态，并确保 Loading 成对关闭。
- 涉及 Token 切换、用户态写入等多步操作时，先保存旧状态，失败后回滚。

```typescript
async loadProfile(): Promise<UserInfo> {
  return YCNetClient.get<UserInfo>('/me')
}
```

```typescript
YCUILoading.showLoading()
try {
  const result = await viewModel.submitForm(formData)
  this.applyResult(result)
} catch (error) {
  YCToastManager.showShort(toUserMessage(error))
} finally {
  YCUILoading.hide()
}
```

`toUserMessage` 应优先复用现有错误处理能力；不得为了示例新建重复工具。

### 日志与数据安全

- 不记录 Token、手机号、验证码、密码、身份证、完整请求体或用户隐私数据。
- 使用项目日志能力，不新增散落的 `console.log`。
- Token 统一交给网络 Provider 和 `YCUserInfoManager` 管理。
- 登录前接口仅在协议要求下设置 `ignore-token`，不得扩散到普通业务请求。
- 用户信息使用 `hm-yc-preference` 对应能力；不得自行创建 SP/KV 封装。
- 存储 key 需要使用常量定义，不建议直接传入字符串使用。

## 私仓 SDK 选型

需求命中下列场景时，必须先读对应 Skill：

| 场景 | Skill | 禁止行为 |
|------|-------|----------|
| HTTP、域名、Token、接口初始化 | [`hm-yc-network`](../hm-yc-network/SKILL.md) | 自建 HttpClient、业务直用底层 `@yangcong/http` |
| 偏好、用户级/全局 KV、大数据存储 | [`hm-yc-preference`](../hm-yc-preference/SKILL.md) | 自建 SP/KV Helper |
| 页面跳转、注册、参数、栈管理、WebView | [`hm-yc-router`](../hm-yc-router/SKILL.md) | 自建 Router |
| Loading、Alert、导航栏、按钮、空态等 | [`hm-yc-uikit`](../hm-yc-uikit/SKILL.md) | 重复实现标准 UI |
| 字符串、JSON、文件、权限、设备、Toast、日志等 | [`hm-yc-utils`](../hm-yc-utils/SKILL.md) | 重复造通用工具 |
| 事件上报、Tracer、资源位埋点 | [`hm-yc-point`](../hm-yc-point/SKILL.md) | 业务层重复初始化和直写上报链 |
| 服务端开关、Tab/H5/更新/灰度配置 | [`hm-yc-switchconfig`](../hm-yc-switchconfig/SKILL.md) | 直调 `configByKey`、重复解析 JSON |
| 视频/PDF 缓存、批量和断点下载 | [`hm-yc-download`](../hm-yc-download/SKILL.md) | 自建下载队列 |
| 自定义浮层、底部/居中/气泡弹窗 | [`hm-yc-popup`](../hm-yc-popup/SKILL.md) | 自建弹窗栈或 CustomDialog 管理器 |
| 图像、姿态、视距、ASR、AI Bridge | [`hm-yc-aisdk`](../hm-yc-aisdk/SKILL.md) | 自建等价 AI Client |

容易混淆的边界：

- JSON API 用 `hm-yc-network`；大文件离线队列用 `hm-yc-download`。
- 标准 Alert、Loading 用 `hm-yc-uikit`；全自定义 Builder 浮层用 `hm-yc-popup`。
- 简单单文件下载先查 `hm-yc-utils` 的 `YCSimpleDownloadUtil`。
- H5 地址从 `YCAppNetConfig` 取域名，并用 `hm-yc-utils` 拼 query。

## App 启动模板

参考：

- `product/phone/src/main/ets/entryability/YCAppStartManger.ets`
- `product/phone/src/main/ets/utils/NetworkConfig.ets`
- `product/phone/src/main/ets/pages/LaunchPage.ets`

初始化遵循依赖顺序：

1. Context 与本地存储。
2. 环境配置。
3. 网络 Provider。
4. 远程开关、路由重定向、埋点等依赖任务。
5. 页面级 SDK 绑定。
6. 根据协议、登录态和用户身份进入首页或登录页。

网络 Provider 统一桥接 Token、用户身份和失效退出：

```typescript
const provider: YCNetProvider = {
  onUserTokenUpdated: (token: string) => YCUserInfoManager.saveToken(token),
  getUserToken: (): string => YCUserInfoManager.getToken(),
  getUserIdentity: (): string => YCUserIdentity.getInstance().userIdentity,
  onUserLoginOut: () => {
    YCUserInfoManager.logout()
    YCRouter.clear()
    YCRouter.routerUrl({
      url: 'ycmath://yangcong345.com/loginPage?rotation=auto'
    })
  },
  isDebug: (): boolean => YCAppEnvironmentUtil.getInstance().isDebugMode()
}
YCNet.setProvider(provider)
YCNetTask.initNet(YCAppInfoUtil.getContext())
```

不得在业务模块再次执行全局初始化。

## 业务模块实现模板

新功能优先沿用成熟模块的职责划分，不复制其产品细节。可参考：

- `features/login`：复杂流程编排、ViewModel、Helper、Dialog 与 Tracer 分工。
- `features/homework`：列表、详情和领域模型拆分。
- `features/home`：主页生命周期、Tab 与跨模块编排。
- `features/mycache`：视频/PDF 列表、数据源和下载状态。
- `features/browser`：H5 参数、Bridge 与安全边界。
- `features/mine`：设置项、账号状态和多个独立子功能。

### 推荐目录

按实际复杂度裁剪，不机械创建空目录：

```text
features/example/src/main/ets/
  pages/          页面和页面专属组件
  components/     模块内可复用组件
  model/          Request、Response、领域模型、ViewModel
  utils/          仅模块内复用的无状态流程
  tracker/        埋点封装
  Index.ets       模块公开导出
```

### 通用业务流程

```text
页面接收路由参数
  -> 校验并转换为页面输入
  -> ViewModel 获取或提交数据
  -> 将接口模型转换为 UI 状态
  -> 页面渲染 Loading / Content / Empty / Error
  -> 用户事件进入 ViewModel 或 Helper
  -> 成功后更新单一状态源
  -> 通过路由、回调或广播通知其他模块
```

最小 ViewModel 示例：

```typescript
export class ExampleViewModel {
  async loadDetail(id: string): Promise<ExampleDetail> {
    if (YCStringUtil.isEmpty(id)) {
      throw new Error('id is required')
    }
    return YCNetClient.get<ExampleDetail>(`/example/${id}`)
  }
}
```

接口 path、错误类型和校验方式必须以当前业务契约及 `hm-yc-utils` 现有能力为准。

### 页面状态模板

页面至少区分首次加载、内容、空数据和错误；提交操作额外区分处理中和结果：

```typescript
@ComponentV2
struct ExamplePage {
  @Param @Require id: string = ''
  @Local loading: boolean = false
  @Local data: ExampleDetail | undefined = undefined
  @Local errorMessage: string = ''

  private async loadData(): Promise<void> {
    this.loading = true
    this.errorMessage = ''
    try {
      this.data = await this.viewModel.loadDetail(this.id)
    } catch (error) {
      this.errorMessage = toUserMessage(error)
    } finally {
      this.loading = false
    }
  }
}
```

`toUserMessage`、Loading 和空态组件优先复用对应 SDK 或模块现有能力。

### 跨模块协作

- 页面跳转和结果回传使用 `hm-yc-router`，不直接持有其他模块页面实例。
- 跨模块长期共享状态放到合适的 `commons/*` Manager，并定义清理时机。
- H5 与 Native 协作复用现有 Bridge，不为单一业务创建平行协议。
- 业务事件优先使用明确回调；只有真正的一对多全局事件才使用监听机制。
- 模块公开能力通过 `Index.ets` 暴露，未公开实现不得跨模块深路径引用。

## 登录模块作为风格参考

`features/login` 仅作为复杂业务模块样例，重点参考以下通用做法：

- 页面、ViewModel、Helper、Dialog、Tracer 按职责拆分。
- 多种入口最终收口到统一成功处理，避免复制流程尾部。
- 网络 Token、用户态、路由清栈分别由对应基础能力负责。
- Loading、异常提示、协议门禁和失败分支在页面编排中明确呈现。

不要把登录专属接口、BC 分流、游客规则、动画或身份选择流程复制到其他模块。

## 弹窗、Loading 与埋点

- Loading 必须在 `finally` 或等价完整分支中关闭。
- 复杂自定义弹窗使用 `hm-yc-popup`，可参考仓库已有 `*DialogHelper`。
- 标准提示优先使用 `hm-yc-uikit` / `hm-yc-utils` 已有能力。
- 埋点集中到 `Tracer`；页面只表达业务事件，不拼装公共参数。
- 埋点失败不得阻断业务主流程，除非产品协议明确要求。

## 资源、布局与适配

- 文案、颜色、尺寸和媒体资源按项目资源规范管理，禁止在多处散落相同常量。
- 开发页面时，颜色、字体、间距等样式优先使用 `hm-yc-uikit` 已有的 Design Token；按钮、导航栏、Loading、空态等优先使用已有组件，避免重复实现相同的 UI。
- 页面需考虑状态栏、底部安全区、横竖屏、Pad/Fold 和键盘遮挡；是否支持以产品要求和相邻模块为准。
- 图片明确占位、加载失败和尺寸策略，列表中避免重复解码大图。
- 用户可见文案不得由异常对象、接口字段或枚举值直接拼接。
- 可点击区域、禁用态和连续点击行为必须明确。

## 生命周期与性能

- 启动阶段只初始化全局必需能力，非关键任务延迟到对应业务首次使用。
- 避免在 `build()` 中执行请求、写存储或创建高成本对象。
- 频繁事件使用 `hm-yc-uikit` / `hm-yc-utils` 已有防抖节流能力。
- 大列表使用懒加载、稳定 key 和分页，不一次性构建全部节点。
- 图片、视频、PDF 和大文件遵循对应缓存/下载 Skill，不将大对象长期驻留页面状态。
- 注册监听、回调、定时器或资源句柄时，同步设计注销与释放路径。

## 可测试性与验证

- ViewModel 和 Helper 的输入输出保持明确，避免依赖不可替换的页面实例。
- 纯转换逻辑优先写成无副作用方法，便于单元测试。
- 修复缺陷时至少覆盖触发路径、失败路径和回归路径。
- 新页面验证首次进入、返回恢复、重复进入、无网、空数据和接口失败。
- 涉及用户态时验证退出、切号、Token 失效和冷启动。
- 根据改动规模运行模块构建、测试和 lint；不能执行时说明未验证项。

## 不可直接模板化的现有代码

以下内容仅是产品特例或历史实现，复制前必须重新确认：

- `features/demo` 下的登录演示。
- `product/phone/.../Index.ets` 中的网络调试代码。
- 登录页动画、Lottie、Pad/Fold 布局和 BC 产品分流。
- 游客身份的冷启动行为与正式用户登录后处理。
- 调试环境切换、扫码切号及硬编码测试数据。
- `catch` 后返回异常对象、未等待关键刷新请求等历史异步写法。

## 实现检查清单

开发前：

- [ ] 已阅读目标模块及相关 SDK Skill。
- [ ] 已确认代码应放在 App、Feature、Commons 还是 Library。
- [ ] 已找到可复用的 Manager、Helper、组件或真实调用示例。

编码时：

- [ ] 新增页面和组件已优先使用 `@ComponentV2` 及 V2 状态装饰器。
- [ ] 页面、业务编排、网络请求和共享状态职责清晰。
- [ ] 请求/响应有明确类型，无不必要的 `any`。
- [ ] Loading、异常、空数据、重复点击和页面销毁场景已处理。
- [ ] 路由参数、回调和页面栈行为明确。
- [ ] 未记录或持久化明文敏感信息。

提交前：

- [ ] 未引入等价 SDK 封装、无深路径导入和无关重构。
- [ ] 成功、失败、空数据、重复操作和状态恢复已验证。
- [ ] 新增页面已完成路由注册与构建插件配置。
- [ ] 新增埋点、远程开关或下载能力使用对应 SDK。
- [ ] 已运行与改动规模相符的构建、测试和 lint。

## 维护规则

- 人类规范以飞书文档为主；Agent 约束以本 Skill 为主。
- SDK API 发生变化时更新对应 `hm-yc-*` Skill，本文件只更新选型和组合关系。
- 工程分层或通用开发模式变化时，同步检查代表性 Feature、Commons、App 启动链和本 Skill。
- 新规范必须有本仓真实代码依据；无先例或存在多种方案时先询问维护者。
