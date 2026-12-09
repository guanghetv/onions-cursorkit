---
name: onion-network
description: >-
  Onion stack (com.yangcong345.platform.net): ServiceFactory.newService, OnionNetwork headers,
  CacheStrategy, Retrofit. Prefer Kotlin suspend; use Rx Observable/LiveData only when matching
  existing APIs. For new HTTP code, cache headers, or base URL usage — not business-specific error rules.
---

# 洋葱网络（Onion / ServiceFactory）通用约定

## 唯一推荐的创建方式

- **创建 Retrofit API 实例**：`ServiceFactory.newService(YourApi::class.java, url)`（仅此一种封装方式，不在此文档列举其他工厂类）。
- **Base URL**：应用启动时会 `ServiceFactory.setBaseUrl(...)`（见下方 `NetTask`）；**每次创建服务仍传入第二个参数 `url`**，其中业务常用域名已集中在 **`AppConfig`**；若出现**新域名/新环境**，由**使用方**自行传入对应 base URL 字符串，勿在 skill 中臆造地址。

## 接口形态（通用）

- **新接口优先** `suspend fun`，在 `ViewModel` / `Repository` 用协程作用域调用；返回 `T` 或 `retrofit2.Response<T>`（需要 HTTP 状态码时）。
- **存量接口**若已是 `io.reactivex.rxjava3.core.Observable<...>`，调用处负责 `subscribeOn` / `observeOn` 与 **Disposable** 生命周期，避免泄漏。
- 若工程已注册 **`LiveDataCallAdapterFactory`**，接口可返回 `LiveData<T>`；无需求时仍以 `suspend` 为主。
- **Retrofit 注解**遵循官方：`@GET` `@POST` `@PUT` `@DELETE` `@PATCH`，以及 `@Body` `@Query` `@Path` `@Header` `@Headers` 等，按接口文档选用。若用户要求先生成接口骨架但没有接口文档，默认使用 `@POST` + `@Body` request，占位路径和字段后续由人调整。

## 缓存：`CacheStrategy` 与 Header

策略定义见依赖库 **`com.yangcong345.platform.net.CacheStrategy`**（与下列说明一致）：

| 常量 | 含义 |
|------|------|
| `LOCAL_ONLY` | 只读本地缓存；无缓存则 400。 |
| `REMOTE_ONLY` | 只走网络。 |
| `LOCAL_FIRST` | 优先本地；无缓存再请求网络。 |
| `REMOTE_FIRST` | 优先网络；若网络为 4xx（除 401）、5xx，或请求失败（如无网），则回退本地；本地也无则 400。 |
| `LOCAL_FIRST_THEN_REFRESH_CACHE` | 先本地；失败再网络；使用本地后会在后台刷新缓存。可与 **`@Header(OnionNetwork.TIMED_REFRESH_INTERVAL) time: Long`** 控制刷新间隔（库内说明：未配置时默认每次都会刷新；示例默认 `6000L` 毫秒）。 |

在需要缓存的接口上，通过 **`OnionNetwork`** 提供的 Header 名传入策略与参数，例如：

- `@Header(OnionNetwork.CACHE) strategy: Int` → 取值为 `CacheStrategy.*`
- `@Header(OnionNetwork.REQUEST_TAG) tag: String` → 区分缓存维度（如用户、请求标识）；默认值常与**各业务模块已有常量**对齐，**不属于** `ServiceFactory` 的封装范畴。
- `@Header(OnionNetwork.MAX_AGE) maxAge: Int` → 与缓存时效相关；具体数值以项目内约定或常量为准。

**示例（形状参考；`Observable` / `suspend` 均可按存量风格选用。`tag`、`maxAge` 的默认值在业务代码里常写成各模块已有常量；此处用字面量仅示意，与 `ServiceFactory` 无关）：**

```kotlin
@GET("/study/course/{subsectionId}/subsection-with-topics")
fun getSubsection(
    @Header(OnionNetwork.CACHE) strategy: Int = CacheStrategy.REMOTE_FIRST,
    @Header(OnionNetwork.REQUEST_TAG) tag: String = "",
    @Header(OnionNetwork.MAX_AGE) maxAge: Int = -1,
    @Path("subsectionId") subsectionId: String
): Observable<Subsection>
```

`LOCAL_FIRST_THEN_REFRESH_CACHE` 需要控制后台刷新频率时，可在方法上增加：

`@Header(OnionNetwork.TIMED_REFRESH_INTERVAL) time: Long = 6000L`（数值按产品/接口约定调整）。

## 其他通用 Header（库能力）

`NetworkUtils`（`com.yangcong345.platform.net`）里与「无 Token 是否仍发请求 / 错误是否弹 Toast」相关的是**两套不同 Header**，拦截器分别读取，按需组合使用。

| 用途 | Header 键值常量 | 含义（与拦截器约定） |
|------|------------------|----------------------|
| 无 Token 时仍发起请求 | `KEY_IGNORE_TOKEN` + `VALUE_IGNORE_TOKEN`（`ignore-token: ignore`） | **未**加该 Header 时：若当前用户 **Token 为空**，`CommonInterceptor` 会**取消本次请求**（不真正发出）。加上后：表示**允许在无 Token 情况下照常发起**（如登录前、公开接口等）。有 Token 时仍会按原逻辑附带。 |
| 错误时不弹 Toast | `KEY_IGNORE_TOAST` + `VALUE_IGNORE_TOAST`（`ignore-toast: ignore`） | 统一错误处理里若会弹 Toast，可通过该 Header **抑制**（与 Token 是否为空无关）。 |

声明方式示例：

```kotlin
@Headers("${NetworkUtils.KEY_IGNORE_TOKEN}:${NetworkUtils.VALUE_IGNORE_TOKEN}")
```

```kotlin
@Headers("${NetworkUtils.KEY_IGNORE_TOAST}:${NetworkUtils.VALUE_IGNORE_TOAST}")
```

若某接口既要**无 Token 也能发**又要**失败不弹 Toast**，需**同时**加上上述两类 Header（或按接口文档只加其一）。

## 生命周期与线程（通用）

- 网络调用放在 **ViewModel** / **Repository**；协程使用 **`viewModelScope`** / **`lifecycleScope`**；Rx 注意 **CompositeDisposable** 等在适当时机释放。
- 如果只是新同学示例、接口骨架或很薄的一层 DTO 转换，可以由 ViewModel 直接持有 Retrofit service，避免为了演示而新增空壳 Repository。真实业务若请求链路复杂、数据来源多、需要缓存或复用，再抽 Repository。
- 不生成 `MockXxxApiService` / `FakeXxxApiService` 这类 Retrofit 接口实现类。需要默认页面数据时，把默认 Domain 数据放到 ViewModel 私有方法或模型默认值中，不要伪装成网络接口实现。

示例工程推荐形态：

```kotlin
data class PageDetailRequest(val id: String)

interface PageApiService {
    @POST("/demo/page/detail")
    @Headers("${NetworkUtils.KEY_IGNORE_TOKEN}:${NetworkUtils.VALUE_IGNORE_TOKEN}")
    suspend fun getPageDetail(@Body request: PageDetailRequest): PageDetailResponse
}

class PageViewModel : ViewModel() {
    private val apiService: PageApiService = ServiceFactory.newService(PageApiService::class.java, AppConfig.BASE_API_URL)

    private suspend fun getPageDetail(): PageDetail {
        return apiService.getPageDetail(PageDetailRequest(id)).toDomain()
    }
}
```

DTO 转 Domain 可以写在 response class 的 `toDomain()` 中；页面只消费 Domain Model，不直接依赖接口 DTO。

## 应用初始化（了解即可，日常写接口通常无需关心）

应用启动时会执行 **`app-math/src/main/java/com/yangcong345/android/phone/application/tasks/NetTask.kt`** 中 `initNet` 的注册逻辑，例如：`OnionNetwork.setInterceptorProvider`、`OnionNetwork.setNetWorkInterceptorProvider`、`ServiceFactory.setBaseUrl(AppConfig.BASE_API_URL)`、`OnionNetwork.addCallAdapterFactory`（如 `LiveDataCallAdapterFactory`）、以及缓存/证书/日志等拦截器、DNS、事件监听等。**编写 Retrofit 接口与 `ServiceFactory.newService` 调用时，一般不需要修改该文件**；仅在排查全局网络行为时参考其实现。

## 不明确时

- 以 **`com.yangcong345.platform.net`** 与**本仓库真实用法**为准。
- **业务错误码、Toast、埋点、具体接口契约**等与业务强相关的内容**不写入本 skill**；实现前请对照接口文档或向维护者确认。
