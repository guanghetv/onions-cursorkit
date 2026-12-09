---
name: yc-login-android
description: >-
  洋葱 Android 登录库 uiLogin2/uiLoginApi：LoginModuleService、LoginService、LoginABService、
  LoginClient、LoginFactory、LoginListener、游客登录、退出后登录、Pad 登录、一键登录、登录回调。
  用于新增或修改登录入口、登录状态回调、登录库依赖和登录相关初始化。
---

# 洋葱 Android 登录库（uiLogin2 / uiLoginApi）

源码参考：`/Users/yueshuai/workspace/code/Android/project/login`。对外依赖由两个模块组成：

- `ui-login-api`：接口层，发布为 `com.yangcong345.android:login-api`，业务工程通常用 `libs.uiLoginApi`。
- `ui-login2`：实现层，发布为 `com.yangcong345.android:login2`，业务工程通常用 `libs.uiLogin2`，内部依赖 `ui-login-api`。

在业务模块只需要调用登录能力时，优先依赖 `uiLoginApi` 并通过 `YcRouter` 获取 service；只有需要登录实现、页面或宿主 App 集成时才依赖 `uiLogin2`。

## Gradle 依赖

消费方已有版本目录示例：

```toml
uiLogin2 = { module = "com.yangcong345.android:login2", version.ref = "ui_login" }
uiLoginApi = { module = "com.yangcong345.android:login-api", version.ref = "ui_login" }
```

按使用范围添加依赖：

```kotlin
implementation(libs.uiLoginApi)
implementation(libs.uiLogin2)
```

不要手写 Maven 坐标版本；以目标工程的 version catalog 为准。

## 对外入口

登录库通过 ARouter / `YcRouter` 暴露能力。调用前必须确保应用已完成 `ARouter.init(...)`。

| 接口 | 作用 | 实现 |
|------|------|------|
| `LoginModuleService` | 打开登录页、游客模式登录、注册登录回调、获取三方渠道信息 | `LoginModuleServiceImpl`，route `/login2/LoginModuleService` |
| `LoginService` | 内部登录成功分发、保存登录页 `Activity` 弱引用、隐私协议富文本、跳回登录首屏 | `LoginServiceImpl`，route `/loginC/impl` |
| `LoginABService` | 登录 AB、是否 V2、隐私协议同意状态 | `LoginABImp`，route `/login2/LoginABService` |
| `LoginV1Service` | 旧登录兜底能力 | 仅旧登录路径需要，V2 默认不直接调用 |

常规业务打开登录页时优先使用：

```kotlin
YcRouter.getServiceNotNull(LoginModuleService::class.java)
    .goLoginFromIntro(context, deepLinkUri)
```

游客模式只能用：

```kotlin
YcRouter.getServiceNotNull(LoginModuleService::class.java)
    .goLoginFromVisitor(activity, fromPageName)
```

`goLoginFromVisitor` 需要 `Activity`，用于游客态转登录，并携带来源页名；普通登录不要误用这个方法。

`fromPageName` 用业务上稳定、可读的来源页名，优先沿用周边已有命名；不要随手传空字符串或临时调试文案。

退出/异地登录后拉起登录页可用：

```kotlin
YcRouter.getServiceNotNull(LoginModuleService::class.java)
    .goLogin(context, isLogoutByOther, otherLoginMessage)
```

## 宿主初始化

宿主 App 需要完成三类初始化：

1. Router 初始化后初始化登录 AB：

```kotlin
val loginABService = YcRouter.getServiceNotNull(LoginABService::class.java)
loginABService.initLoginRandom()
```

2. 配置宿主能力给登录库：

```kotlin
LoginClient.onCreate(object : LoginClientInterface {
    override fun checkImportantNotice() { /* 宿主实现 */ }
    override fun setAgreePrivacy(agreePrivacy: Boolean) { /* 同步协议状态 */ }
    override fun isAcceptUserAgreement(): Boolean = /* 宿主协议状态 */
    override fun isCustomPad(): Boolean = /* 是否定制 Pad */
    override fun openPadLoginPage(context: Context) { /* 打开 Pad 登录 */ }
    override fun isRewardHandler(deepLink: Uri): Boolean = /* deeplink 奖励处理 */
    override fun checkIsTeacher(userInfo: UserEntity?): Boolean = /* 教师账号处理 */
})
```

注意：`LoginClientInterface` 当前在源码里没有 `package`，使用时会出现 `import LoginClientInterface`，不要擅自改包名或移动文件。

3. 配置登录 API：

```kotlin
val loginApi = LoginFactory.createLoginApi()
loginApi.initLogin(application)
loginApi.setChannel(PackageMeta.getChannel())
loginApi.setPlatform(isQQEnable(), isWechatEnable(), isHuaweiEnable())
loginApi.setTeacherRegisterEnable(isTeacherRegisterEnable())
loginApi.addLoginListener(loginListener)
```

`LoginFactory.createLoginApi()` 会根据 `LoginABService` 选择 V2 的 `Login2ApiImpl` 或旧登录 `LoginV1Service`，业务代码不要直接 new `Login2ApiImpl` 作为常规入口。

## 登录结果监听

如果只需要注册/登录成功回调，优先使用 `LoginModuleService.addLoginListener`：

```kotlin
YcRouter.getServiceNotNull(LoginModuleService::class.java)
    .addLoginListener(
        registerCallBck = { /* 注册成功 */ },
        loginCallBck = { /* 登录成功 */ }
    )
```

如果宿主需要完整 `UserEntity`、`Activity?` 或失败回调，使用 `LoginApi.addLoginListener(LoginListener)`。成功后通常还需要刷新用户、权限、设备上报、业务状态等，参考宿主工程的 `LoginTask`，不要只处理 UI 跳转。

回调注册建议放在宿主初始化或模块初始化阶段。不要在按钮点击、页面 `onResume` 等可能重复执行的位置反复调用 `addLoginListener`，否则会重复触发回调；`LoginModuleService` 对外只提供添加回调，不提供移除接口。

## LoginRootActivity 入口

`LoginRootActivity` 是登录主页面，但它不是 ARouter 页面。外部不要通过 path 打开它，应通过：

- `LoginModuleService.goLoginFromIntro(...)`
- `LoginModuleService.goLoginFromVisitor(...)`
- `LoginModuleService.goLogin(...)`
- 或内部的 `LoginRootActivity.navigate(...)` / `navigateFromVisitor(...)`

`LoginRootActivity` 使用 Intent extras：`KEY_LOGIN_TYPE`、`KEY_DEEP_LINK`、`KEY_FROM_PAGE_NAME`。游客来源页名会影响登录流程与埋点。

## 一键登录与三方登录

- 一键登录配置集中在 `ShanYanConfigManager`、`ShanYanLoginUiConfigUtils`，类型为 `ShanYanType.LOGIN`、`BIND`、`ACCOUNT_BIND`。
- `ShanYanConfigManager` 负责一键登录 UI config、session、提示文案、返回拦截、手机号缓存与资源释放。
- 三方登录通过 `OauthLoginApiFactory`、`AuthPlatform`、`OtherWayLoginViewModel` 等内部实现；外部通常只配置 `LoginApi.setPlatform(...)` 控制 QQ/微信/华为入口是否可见。
- 一键登录初始化不要放回 `Login2ApiImpl.initLogin`；源码注释说明曾因小米设备初始化失败而迁移到宿主初始化链路。

## Retrofit 与命名陷阱

有两个名字相近但语义不同的类：

- `com.yangcong345.foundation.login.route.LoginService`：ARouter `IProvider`，对外分发登录能力。
- `com.yangcong345.foundation.login2.ui.data.Login2Service`：Retrofit 接口，定义 `/user/v3/login`、`/login/visitor`、`/user/shanyan/loginTokenVerify` 等 HTTP API。

新增网络接口时不要放到 ARouter 的 `LoginService`；应在实现模块的 Retrofit service / repository 层按现有结构处理。`LoginRepository` 使用 `ServiceFactory.newService(..., AppConfig.BASE_API_URL)`。

## 资源与页面约定

- `ui-login2` 设置了 `resourcePrefix = "login2"`，新增资源名保持 `login2_` 前缀。
- `ui-login2` 使用 `androidx.navigation.safeargs.kotlin`，登录页内部跳转优先使用生成的 `Directions`，例如 `PrivacyFragmentDirections`、`Login2NavDirections`。
- `ui-login2` manifest 声明了 `LoginRootActivity`、闪验相关 Activity、读书郎授权 Activity、`CountryCodeActivity`；新增页面前先确认 manifest 与导航图是否已有入口。

## 常见错误

- 业务代码直接启动 `LoginRootActivity` 或猜 ARouter path；应走 `LoginModuleService`。
- 普通登录误用 `goLoginFromVisitor`；该方法只用于游客模式。
- 在点击登录按钮时重复注册 `addLoginListener`，导致一次登录触发多次业务回调。
- 只依赖 `uiLogin2` 或只依赖 `uiLoginApi`，却调用了另一层能力；按使用范围补正确依赖。
- 混淆 `LoginService` 与 `Login2Service`，把 HTTP API 写进 ARouter service。
- 忽略 `LoginClient.onCreate(...)`，导致 Pad、协议状态、教师账号、deeplink 奖励等宿主能力为空。
- 新增资源未使用 `login2_` 前缀。
- 在非 V2 场景没有考虑 `LoginV1Service` 兜底。
