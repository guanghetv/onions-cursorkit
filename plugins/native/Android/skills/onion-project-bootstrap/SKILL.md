---
name: onion-project-bootstrap
description: >-
  洋葱系 Android 工程 Gradle 脚手架：根目录 build.gradle(.kts) 插件、settings 里 version catalog、
  gradle/libs.versions.toml 与洋葱自研库坐标。新人搭工程或老项目加模块时对照；新建模块/项目前必须先问用户要加哪些库。
---

# 洋葱通用工程 / 模块配置（Gradle）

**适用**：新人搭建工程、老项目**新增模块**时，对齐洋葱体系的 Gradle 与依赖方式。

**必须先做（Agent）**：在**新建工程**或**新加 module** 并添加依赖前，**向用户确认要接入哪些洋葱库/能力**（网络、偏好、路由、Web 容器等）；**不要默认全选**。需求或模块边界仍不明确时，**先问再改文件**。

---

## 1. 根目录 `build.gradle` / `build.gradle.kts`

本仓库示例：**`build.gradle.kts`**（根目录）。

- **`apply(from = "./localSource.gradle.kts")`** 等本地脚本：私服、源码替换、签名等**以仓库已有文件为准**，不在 skill 里写具体密钥或路径。
- **`plugins { }`**：声明 Android、Kotlin、KSP 等插件及**版本**，通常 **`apply false`**，由子模块按需 `id(...)` 应用。
- **`buildscript { dependencies { classpath(...) } }`**：部分洋葱/三方 **Gradle 插件**通过 `classpath` 引入（如发布、Riki、method-trace、华为、booster 等），**与主工程版本对齐**，不要随意抬版本。
- **`subprojects { }`**：若存在 **依赖替换 / 本地源码覆盖远程 AAR**（如 `dependencySubstitution`），新模块需遵守同一规则，避免 `duplicate class`。

具体键名、开关（如 `padModuleBuild`）以**当前仓库根 `build.gradle.kts`** 为准。

---

## 2. `settings.gradle.kts`：仓库源与 Version Catalog

- **`pluginManagement` / `dependencyResolutionManagement` 的 `repositories`**：镜像、Google、**团队私服**等按项目已有配置；**凭据不写进 skill**，用仓库内既有方式（如 `localSource`）。
- **双套版本目录（本仓库现状）**：
  1. **远程 catalog**：`versionCatalogs { create("commonLibs") { from("com.yangcong345.plugin:version-catalog:…") } }`  
     → 子模块里常见 **`commonLibs.versions.compileSdk`**、**`minSdk`**、**`targetSdk`** 等与全工程对齐。
  2. **本地 `gradle/libs.versions.toml`**  
     → Gradle 默认生成 **`libs`** catalog，根工程与子模块里常见 **`libs.xxx`**（插件、业务库坐标）。

新建工程/模块时：**先对照本仓库 `settings.gradle.kts`**，再决定新模块用 `commonLibs` + `libs` 的写法，不要混用未定义的 catalog 名。

---

## 3. `gradle/libs.versions.toml`

- 文件路径：**`gradle/libs.versions.toml`**。
- **`[versions]`**：集中放版本号，供 `[libraries]` 里 `version.ref` 引用。
- **`[libraries]`**：
  - **洋葱自研库**：仓库内通常有 **`#洋葱库` / `#中台` / `# srv` 等注释块**，`module = "com.yangcong345...."` 或简写坐标字符串。
  - **三方库**：单独分区（如 `#-----------------------------------------------------三方库`），与洋葱库区分。
- **新增一条依赖的常规步骤**：
  1. 在 **`[libraries]`**（必要时 **`[versions]`**）增加别名与坐标；
  2. 在**目标 module** 的 `dependencies { }` 里使用 **`implementation(libs.别名)`** 或 **`api(...)`**（按模块可见性要求）。

**版本号与坐标以仓库内 `gradle/libs.versions.toml` 为准**；下列附录说明各 **catalog 别名**的常见用途，便于选型。`toml` 增删别名时以文件为准，并酌情同步本附录。

---

## 4. 附录：`libs.versions.toml` 中 `com.yangcong345.*` 库（别名 → 作用说明）

> 表中为 **catalog 别名**（`libs.xxx`），不是完整 Maven 坐标；同一 artifact 可能对应多个别名（如 `ycToast` 与 `toast` 均为 `om-toast`）。

### Gradle 插件 / 构建

| 别名 | 作用说明 |
|------|----------|
| `publishPlugin` | 洋葱发布/组件上传相关 Gradle 插件。 |
| `rikiPlugin` | Riki（JSBridge/Web 容器）相关 Gradle 插件。 |
| `method-trace` | 方法级耗时/调用链追踪 Gradle 插件。 |

### 登录 / 预考 / 用户体系

| 别名 | 作用说明 |
|------|----------|
| `uiLogin2` | 登录业务 UI 实现（login2）。 |
| `uiLoginApi` | 登录模块对外 API（login-api），供其它模块依赖解耦。 |
| `uiPreExam` | 预考业务 UI。 |
| `uiPreExamApi` | 预考模块 API。 |
| `supDialog` | 通用弹窗组件（sup-dialog）。 |
| `supIdentifier` | 设备/标识相关（identifier，与 MSA 版本对齐）。 |
| `msaMathcer` | MSA 补充能力（mathcer，拼写以 toml 为准）。 |
| `supOneLogin` | 一键登录能力封装（与创蓝闪验等配合）。 |
| `supUser` | 用户中心业务实现（sup-user）。 |
| `supUserApi` | 用户中心对外 API（sup-user-api）。 |

### `srv-*` 服务层

| 别名 | 作用说明 |
|------|----------|
| `srvJump` | 跳转/路由服务封装（srv-jump）。 |
| `srvBusiness` | 业务服务聚合实现（srv-business）。 |
| `srv_business_api` | 业务服务接口层（srv-business-api）。 |
| `srvOauth` | OAuth 相关服务（srv-oauth）。 |
| `srvWeb` | Web 相关 srv 能力（srv-web）。 |

### 调试 / 后门

| 别名 | 作用说明 |
|------|----------|
| `backDoor` | 调试后门、开发辅助入口（仅 Debug/内测场景按需接入）。 |

### Foundation / `om-*` 基础能力

| 别名 | 作用说明 |
|------|----------|
| `omUtil` | 通用工具类、元数据（om-util）。 |
| `omView` | 通用 UI 组件（om-view）。 |
| `omPermission` | 权限申请与封装（om-permission）。 |
| `omScaffold` | MVP/脚手架与页面基类（om-scaffold）。 |
| `omPoint` | 积分/埋点（points）。 |
| `coreAssetui` | 资源/UI 相关基础（om-assetui）。 |
| `coreStatistic` | 统计上报（om-statistic）。 |
| `coreNetstate` | 网络状态监听（om-netstate）。 |
| `coreFunction` | 通用功能扩展（core-function）。 |
| `imageloader` | 图片加载封装（om-imageloader）。 |
| `ycToast` / `toast` | 全局 Toast 封装（om-toast，两别名指向同一坐标）。 |
| `ycAiSdk` | AI 相关 SDK 封装（aisdk）。 |
| `ycCamera` | 相机能力封装（camera）。 |
| `nativeUtil` | Native/JNI 工具（native-util）。 |

### Platform 中台（网络、路由、上下文等）

| 别名 | 作用说明 |
|------|----------|
| `platformNet` | 洋葱网络栈（Retrofit/OkHttp 等，与 `onion-network` skill 对应）。 |
| `corePreferences` | 偏好存储（preferences，与 `onion-preferences` skill 对应）。 |
| `coreUtils` | 通用工具（utils）。 |
| `coreViewUtils` | 视图与屏幕工具（view-utils）。 |
| `coreSystemUtils` | 系统信息与 Build 等（system-utils）。 |
| `coreSwitchController` | 远程开关/实验配置（switch_controller）。 |
| `ycRouter` | 模块间路由（yc_router）。 |
| `platformContextProvider` | 全局 `Application` 上下文提供（context_provider）。 |
| `webConfig` | H5/Web URL 配置 Gradle 插件配套库（weburlconfig）。 |
| `platformImportantNotice` | 重要通知/强提醒（important-notice）。 |
| `platformImageSelector` / `pictureselector` | 图片选择（image-selector，两别名同坐标不同版本段时需以 toml 为准）。 |
| `platformZxing` | 扫码（zxing）。 |
| `platformKatexwebview` | KaTeX 公式 WebView（katexwebview）。 |
| `platformUpdateManager` | 应用内更新（update-manager）。 |
| `platformDownload` | 下载组件（download）。 |
| `platformUiPay` | 支付相关 UI（ui-pay）。 |
| `platformPush` | 推送封装（push）。 |
| `liulishuoOkdownload` | 基于流利说分支的下载封装（okdownload）。 |
| `platformPlayer` | 播放器视图（videoview）。 |
| `playerModule` | 播放器业务模块（player module）。 |
| `netMonito` | 网络监控（net-monitor）。 |
| `customDns` | 自定义 DNS（custom-dns）。 |
| `shapeView` | 形状/矢量背景 View（shape-view）。 |
| `defalutText` | 默认文本样式组件（default-text，别名拼写以 toml 为准）。 |
| `pooolimg` | 图片池/图片加载辅助（pooolimg）。 |
| `pdfviewpager` | PDF 大文件预览 ViewPager（pdfviewpager）。 |
| `ycPointPlus` | 积分增强（points-plus）。 |
| `hzSdk` | 航智等定制平板相关 SDK 封装（hz_sdk）。 |
| `privacyMonitor` | 隐私合规监控（privacy_monitor）。 |
| `privacyMonitorNoop` | 隐私监控空实现（privacymonitor-no-op），用于无监控变体构建。 |

### 诊断 / 崩溃 / 覆盖率

| 别名 | 作用说明 |
|------|----------|
| `omDiagnosisRemote` | 远程诊断上报（diagnosis）。 |
| `diagnosisNetmonitor` | 诊断与弱网监控结合（diagnosis-netmonitor）。 |
| `omDiagnosisAnno` | 诊断注解（diagnosis_annotaions）。 |
| `bugly` | 对接 Bugly 的洋葱封装 SDK（非腾讯官方 artifact）。 |
| `coverageSls` | 覆盖率与日志服务相关（coverage-sls）。 |

### 分享 / 社交

| 别名 | 作用说明 |
|------|----------|
| `platformSocialize` | 分享总入口（socialize）。 |
| `platformSocializeQq` / `platformSocializeSina` / `platformSocializeWechat` / `platformSocializeDingtalk` | QQ、微博、微信、钉钉分享适配。 |

### 闪验 / 登录三方

| 别名 | 作用说明 |
|------|----------|
| `shanyanSDK` | 创蓝闪验本机号一键登录（shanyan，版本号与闪验一致）。 |

### Web 容器 / Riki / Bridge

| 别名 | 作用说明 |
|------|----------|
| `webcontainer` | WebView 容器内核（ycwebview）。 |
| `webPage` | Web 页面扩展（ycwebpage）。 |
| `bridgeCore` | JSBridge 核心（bridge-core）。 |
| `bridgeFunction` | Bridge 业务扩展（bridge-function）。 |
| `rikiCore` | Riki 运行时核心（riki-core）。 |
| `rikiCompiler` | Riki 注解处理器（APT）（riki-compiler）。 |
| `rikiCompilerKsp` | Riki KSP 插件（riki-plugin-ksp）。 |
| `rikiAnnotation` | Riki 注解定义（riki-annotation）。 |
| `rikiFunction` | Riki 功能模块（riki-function）。 |
| `webFunctionCallBack` | Web 与 Native 回调桥（webFunctionCallBack）。 |
| `thiredCore` | 与第三方通信桥（thired-core，拼写以 toml 为准）。 |

### 网络检测 / 其它 SDK

| 别名 | 作用说明 |
|------|----------|
| `netcheckApi` | 网络检测页 API 模块（netcheck-api）。 |
| `netcheck` | 网络检测页实现（netcheck）。 |
| `netchekApi` | 与本地依赖对齐的 netcheck-api 另一版本声明（见 toml 注释「本地依赖」）。 |
| `sign` | 签名/验签相关 SDK（sign）。 |

---

## 5. 新建 module 或新建工程时的推荐流程

1. **向用户确认**：模块类型（`application` / `library`）、包名、`namespace`、是否要 **API 壳模块**（`*-api`）等。
2. **向用户确认要接入的库**（示例维度，按需问）：网络（`platform.net`）、偏好（`preferences`）、路由（`yc_router`）、Web 容器、支付、推送等——**禁止未确认就批量粘贴依赖**。
3. 在 **`settings.gradle.kts`** 中 **`include(":新模块名")`**。
4. 新建 **`新模块/build.gradle.kts`**：
   - `plugins { id("com.android.library")` 或 `application` 等，与主工程 Kotlin/AGP 版本一致；
   - `android { compileSdk = commonLibs.versions.compileSdk.get().toInt() ... }` 等**与同仓库其它模块一致**；
   - `dependencies { implementation(libs.xxx) }` 仅加入**已确认**的项。

---

## 6. 与本仓库其它 Skill 的关系

- 运行时初始化（`Application`、`NetTask`、`PreferencesTask` 等）**不放在本 skill**；需要时参考 **`onion-network`**、**`onion-preferences`** 及主工程 `MainApplication`。

---

## 7. 不明确时

- 私服是否可达、是否必须用某 catalog 版本、新库是否已发布：**先问用户或查团队文档**。
- **任何未在 `libs.versions.toml` 中出现的洋葱坐标**：不要编造，**先确认**再写入。
