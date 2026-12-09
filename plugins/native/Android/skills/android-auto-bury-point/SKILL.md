---
name: android-auto-bury-point
description: >-
  洋葱 Android 批次埋点方法生成 Skill。Use when the user provides an ETS batch id,
  Feishu Sheets tracking document URL, asks to 拉取批次埋点, 读取埋点文档, 生成
  Android/Kotlin 埋点方法, 批量生成 PointManager.postPoint tracer 方法, or wants all
  batch/document events generated into one fixed tracer file for callers to invoke manually.
---

# Android Auto Bury Point

## 适用范围

用于 Android 项目中，根据埋点平台 ETS 批次 id 或飞书 Sheets 埋点文档拉取事件定义，并转换成 Kotlin tracer 方法。

这个 Skill 只负责生成可调用的埋点方法，不负责把方法接入具体页面、ViewModel、Adapter 或业务回调。调用方后续按业务场景自行决定在哪里调用。

## 开始前确认

开始前必须具备：

- 埋点批次 id，或飞书 Sheets 埋点文档链接（用户每次会提供新的飞书文档）。
- 目标 Kotlin tracer 文件。默认使用用户当前打开或明确指定的埋点类；如果当前打开文件不是埋点类，先询问用户方法要放到哪里。
- 如果输入是 ETS 批次 id：当前已登录 `onion-cli` 正式环境，且只做 `ets` 域只读查询。
- 如果输入是飞书 Sheets 文档：当前 `lark-cli` 具备 `sheets:spreadsheet:read` 用户授权，且只做表格只读查询。

如果缺少批次 id / 飞书文档链接或目标 tracer 文件，先问用户，不要自行猜测项目或模块归属。

当前打开文件只有满足以下任一条件时，才可以直接作为目标埋点类：

- 文件名或类名包含 `Tracer`、`Trace`、`Tracker`、`Point`、`BuryPoint` 等埋点语义。
- 文件内已有 `PointManager.postPoint(...)`、`SceneTracer` 或同类埋点调用。
- 用户明确说明“就放到当前文件”或明确指定该文件为埋点类。

如果当前打开文件是页面、ViewModel、Adapter、Repository、实体类或无法判断用途的普通 Kotlin 文件，不要直接写入；先询问用户目标 tracer 文件路径。

## 工作流

### 1. 判断输入来源

先判断用户提供的是哪类输入：

- UUID 形态的 ETS 批次 id：走“ETS 批次流程”。
- `feishu.cn/sheets/...`、`feishu.cn/spreadsheets/...`、`doubao.com/sheets/...` 或同类飞书电子表格链接：走“飞书 Sheets 文档流程”。

如果输入既不像批次 id，也不像飞书 Sheets 链接，先询问用户，不要自行猜测。

### 2. ETS 批次流程：校验登录态

先确认 `onion-cli` 可用并且正式环境 token 有效：

```bash
onion-cli auth status --verify
```

如果 token 过期或未登录，引导用户执行正式环境登录：

```bash
onion-cli auth login --base-url https://shadow.yangcong345.com/api --no-open
```

登录、授权、验证码等需要用户操作时，暂停等待用户完成。

### 3. ETS 批次流程：拉取批次事件

使用只读命令获取批次下事件关系：

```bash
onion-cli ets batch events <batch-id>
```

记录每个事件的：

- `eventId`
- `eventName`
- `eventDescription`
- `relationId`
- `devPassStatus`
- `qaPassStatus`
- `biPassStatus`

### 4. ETS 批次流程：拉取事件详情

对批次中的每个 `eventId` 拉取详情：

```bash
onion-cli ets event detail <event-id>
```

从详情中提取：

- 事件名：优先使用平台返回的 `eventName` / `name`。
- 描述：优先使用 `eventDescription` / `description`。
- category：优先使用平台事件详情里的 `category` 字段；如果详情没有 category，再沿用目标文件既有常量。
- 参数：优先使用 `eventParams`，兼容 `params` / `properties`。
- 参数名、类型、枚举值、展示名、是否必填。

不要只凭事件名猜参数。平台详情里没有的参数不要自行补。

### 5. 飞书 Sheets 文档流程

飞书文档读取必须遵守 `lark-sheets` / `lark-shared` 的授权与读取规则：

1. 读取 `lark-sheets` skill，并按要求先读取 `lark-shared` skill。
2. 先执行工作簿信息读取，获取真实 sheet 列表，不要猜 `Sheet1`：

```bash
lark-cli sheets +workbook-info --url "<feishu-sheets-url>"
```

3. 如果只有一个明显包含埋点表头的 sheet，直接读取；如果多个 sheet 都可能包含埋点定义，先询问用户使用哪个 sheet。
4. 读取表头附近的全列数据，优先寻找包含以下列名的表头行：
   - `事件名称（必填）`
   - `category（必填）`
   - `事件描述（必填）`
   - `埋点状态（new/update）`
   - `属性名称`
   - `数据类型`
   - `属性显示名`
   - `枚举值&枚举值描述`
5. 读取有效数据行。默认只生成 `new` 和 `update` 状态；跳过 `unchange` 和空事件行，并在最终结果说明跳过数量或事件名。
6. 文档中 `事件名称（必填）` 视为 `eventkey`，它是事件唯一标识。方法名默认也使用这个 eventkey，保持大小写，不翻译、不改写。
7. 一行多参数通常以换行分隔。解析 `属性名称`、`数据类型`、`属性显示名`、`枚举值&枚举值描述` 时按行对齐：
   - 参数名为空的条目不要生成。
   - 类型缺失时按 `String` 生成，并在注释中标记“文档未明确类型”。
   - 枚举值为空或 `[none]` 时不臆造枚举。
8. 如果必填字段（eventkey、category、事件描述）缺失或列含义无法判断，先询问用户，不要猜。

### 6. eventkey 唯一标识与冲突处理

统一使用 `eventkey` 作为唯一标识：

- ETS 批次：`eventName` / `name` 就是 eventkey。
- 飞书 Sheets 文档：`事件名称（必填）` 就是 eventkey。
- `PointManager.postPoint("<eventkey>", ...)` 的第一个参数必须严格等于 eventkey。
- 方法名默认等于 eventkey，保持平台或文档大小写，不翻译、不改写。

检查目标文件已有代码时，不只按方法名判断，还要搜索已有 `PointManager.postPoint("<eventkey>", ...)`：

- 如果已有同一 eventkey，无论方法名是否相同，都按最新事件定义更新该埋点方法的注释、参数和 `postPoint` 调用。
- 不要保留旧参数兼容层。
- 如果无法可靠定位 eventkey 对应的完整方法范围，先询问用户，不要盲目追加重复方法。

同一个批次里可能出现 eventName 只差大小写的事件，例如 `QRcode` / `QRCode`。

处理规则：

- 生成时按平台返回顺序保留第一个事件。
- 后续大小写近似、会造成调用方困惑的事件跳过生成。
- 在最终结果中列出跳过的事件名和原因。
- 如果用户明确要求全部保留，再按用户要求生成。

同一个飞书文档里如果出现重复 eventkey，保留平台或文档顺序中的第一个，后续重复项先跳过并在最终结果说明；如果用户明确要求覆盖，再按用户要求处理。

### 7. 选择 category 写法

生成 `PointManager.postPoint` 的 category 时按以下顺序处理：

1. 如果目标文件已有可复用常量，例如 `CATEGORY_SITE`、`CATEGORY_OPERATE`、`PointMeta.CATEGORY_SITE`，且值与平台 category 语义一致，优先使用已有常量。
2. 如果没有可复用常量，但平台事件详情或飞书文档返回了 category，从该 category 抽取为文件内常量。
3. 如果平台详情 / 飞书文档没有 category，且目标文件也没有可复用常量，先询问用户，不要臆造。

新增 category 常量示例：

```kotlin
private const val CATEGORY_SITE = "site"
```

常量名建议使用 `CATEGORY_` + 大写 category，例如：

- `site` -> `CATEGORY_SITE`
- `operate` -> `CATEGORY_OPERATE`
- `learn` -> `CATEGORY_LEARN`

如果文件已有导入常量，例如：

```kotlin
import com.yangcong345.foundation.login2.ui.LoginTracer.CATEGORY_SITE
```

直接沿用该常量，不要重复定义。

### 8. 生成 Kotlin 方法

方法格式参考：

```kotlin
/**
 * 注册登录流程，实验分组随机分配完成
 *
 * [flagKey] padexperimental-实验组，padcontrol-对照组
 * [from] 实验名称（传中文）
 */
fun getAppInitialGroupAssignment(flagKey: String, from: String) {
    val map = mapOf("flagKey" to flagKey, "from" to from)
    PointManager.postPoint("getAppInitialGroupAssignment", CATEGORY_SITE, map)
}
```

生成规则：

- 方法名默认等于 eventkey，保持平台或文档大小写，不翻译、不改写。
- 注释第一行使用平台或文档里的事件描述。
- 参数注释使用 `[paramName]` 格式，写清楚枚举值和中文含义。
- 有参数时生成 `val map = mapOf(...)`，key 必须严格等于平台或文档里的参数名。
- 无参数事件生成无参方法，并调用 `PointManager.postPoint("<eventkey>", category)`。
- 参数类型按平台或文档类型映射：
  - `string` -> `String`
  - `number` / `double` / `float` -> `Double`
  - `int` / `integer` / `long` -> `Long`，如果同文件同类代码使用 `Int`，可沿用 `Int`
  - `boolean` / `bool` -> `Boolean`
  - 未知类型 -> 先用 `String`，并在注释中标记“平台或文档未明确类型”
- 如果平台或文档的参数字段名为空、类型为空或明显异常，默认按无参数事件处理，并在最终结果中标记“参数异常，已按无参生成”。
- 不在方法里补公共参数、设备参数、用户信息、token、手机号等敏感字段。
- 不自动把方法接入业务调用点。

### 9. 文件编辑规则

编辑目标 Kotlin 文件前先读取完整文件，理解：

- package 和 import。
- 当前类或 object 结构。
- 既有 category 常量或导入。
- 既有 `PointManager.postPoint` 风格。
- 是否已有同一 eventkey 的 `PointManager.postPoint("<eventkey>", ...)`，以及是否已有同名方法。

目标文件选择规则：

- 如果用户当前打开的是埋点类，把方法添加到当前埋点类中。
- 如果用户当前打开的不是埋点类，必须询问用户目标埋点类路径。
- 如果用户明确指定了目标文件，优先使用用户指定文件，但仍需确认它适合作为 tracer 文件；不适合时先说明风险并询问。

只修改目标 tracer 文件。不要因为批次事件看起来属于多个模块，就拆到多个项目或多个文件。

如果目标文件还没有 `PointManager` 导入，添加：

```kotlin
import com.yangcong345.platform.points.PointManager
```

不要做无关格式化，不要重排无关 import。

### 10. 校验

完成编辑后执行 IDE 诊断检查目标文件。

移动端项目默认不主动执行 Gradle 下载、完整编译或 assemble。如果用户明确要求编译，再按项目约定确认后执行。

## 最终回复

完成后用中文简要说明：

- 使用的批次 id 或飞书文档链接 / sheet 名称。
- 目标 tracer 文件路径。
- 新增或更新的方法数量。
- 跳过的事件和原因。
- category 处理方式。
- IDE 诊断结果。
- 是否未执行 Gradle 编译。

如果没有完成，说明卡在哪一步，例如 token 过期、批次无权限、事件详情异常或目标文件缺失。
