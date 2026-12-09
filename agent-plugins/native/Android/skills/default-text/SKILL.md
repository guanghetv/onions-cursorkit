---
name: default-text
description: >-
  DefaultText 字体库（com.yangcong345.platform:default-text）：DefaultText、DefaultButton、
  AppTextTypeHelper、AppTypeFace、typefaceName、typefaceStyle、新旧字体枚举映射。用于新增或修改
  Android XML/Kotlin 文本控件、字体、字重或 default-text 依赖。
---

# DefaultText 字体库用法

依赖：`com.yangcong345.platform:default-text:1.4.0`，本仓库版本目录里的别名是 **`libs.defalutText`**（保留现有拼写，不改成 `defaultText`）。

## 什么时候用

- XML 新增或修改文本控件：优先用 `com.yangcong345.defaulttext.DefaultText`，按钮/输入框等按周边代码选 `DefaultButton`、`DefaultEditText`、`DefaultCheckBox`、`DefaultCheckedText`。
- Kotlin 里查找 XML 中的 `DefaultText`：类型也写 `DefaultText`，不要写成普通 `TextView`。
- 动态创建文本控件：若属于项目统一字体体系，优先 `DefaultText(context)`。
- 需要设置字体或字重：优先使用 `app:typefaceName`、`app:typefaceStyle`，或 Kotlin 中的 `AppTextTypeHelper` / `AppTypeFace`。

仅在周边同类组件明确使用普通 `TextView`、第三方/平台 API 要求 `TextView`，或代码立即通过 `AppTextTypeHelper` 补齐字体时，才保留普通 `TextView`。

## Gradle 依赖

目标模块如果 inflate 了 `com.yangcong345.defaulttext.*` 控件，必须确认模块已声明：

```kotlin
implementation(libs.defalutText)
```

只给当前需要的模块补依赖，不顺手改其它模块。

## XML 示例

```xml
<com.yangcong345.defaulttext.DefaultText
    android:layout_width="wrap_content"
    android:layout_height="wrap_content"
    android:textColor="#393548"
    android:textSize="16sp" />
```

需要指定字体或字重时，优先参考周边 XML 的写法：

```xml
app:typefaceStyle="Bold"
app:typefaceName="AlibabaPuHuiTiBlack"
```

不要仅因为个人偏好批量替换 `sp/dp`、颜色、约束或 XML 格式。

## Kotlin 示例

```kotlin
import com.yangcong345.defaulttext.DefaultText

private val title by lazy { findViewById<DefaultText>(R.id.title) }
```

程序里改字体时使用字体库 helper：

```kotlin
import android.graphics.Typeface
import com.yangcong345.defaulttext.AppTextTypeHelper
import com.yangcong345.defaulttext.AppTypeFace

textView.typeface = AppTextTypeHelper.getTypeFace(context, AppTypeFace.AlibabaPuHuiTiBlack)
textView.paint.isFakeBoldText = true
```

选中/未选中状态切换字体时，两边都要重置：`Typeface.BOLD/NORMAL` 与 `paint.isFakeBoldText` 不要只设选中分支。

## 当前新字体枚举

7.10.4 版本后，字体库只保留下列新枚举。字体实际使用时先查这张表，不要恢复已删除的旧字体枚举。

| 新枚举 | 对应字体文件 | 对应字重 |
|------|------|------|
| `AlibabaPuHuiTiRegular` | `AlibabaPuHuiTi-2-55-Regular.otf` | 400 |
| `AlibabaPuHuiTiMedium` | `AlibabaPuHuiTi-2-65-Medium.otf` | 500 |
| `AlibabaPuHuiTiBOLD` | `AlibabaPuHuiTi-2-85-Bold.otf` | 800 |
| `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` | 1000 |

## 老枚举到新枚举映射

之前因为字体侵权删除了侵权字体。字体库属于底层库，涉及组件多，所以不是简单删除旧枚举，而是把旧枚举映射到新字体。遇到老枚举时按下表替换或理解其实际字体。

| 老枚举 | 新枚举 | 对应字体文件 |
|------|------|------|
| `AlibabaPuHuiTiRegular` | `AlibabaPuHuiTiRegular` | `AlibabaPuHuiTi-2-55-Regular.otf` |
| `AlibabaPuHuiTiHeavy` | `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` |
| `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` |
| `YouShe` | `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` |
| `AvenirNextLTProBold` | `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` |
| `AvenirNextLTProBoldCn` | `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` |
| `AvenirNextLTProBoldCnIt` | `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` |
| `AvenirNextLTProBoldIt` | `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` |
| `AvenirNextLTProDemi` | `AlibabaPuHuiTiMedium` | `AlibabaPuHuiTi-2-65-Medium.otf` |
| `AvenirNextLTProDemiIt` | `AlibabaPuHuiTiMedium` | `AlibabaPuHuiTi-2-65-Medium.otf` |
| `AvenirNextLTProHeavy` | `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` |
| `AvenirNextLTProHeavyIt` | `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` |
| `AvenirNextLTProMedium` | `AlibabaPuHuiTiBlack` | `AlibabaPuHuiTi-2-115-Black.otf` |
| `AvenirNextLTProMediumIt` | `AlibabaPuHuiTiRegular` | `AlibabaPuHuiTi-2-55-Regular.otf` |
| `AvenirNextLTProRegular` | `AlibabaPuHuiTiRegular` | `AlibabaPuHuiTi-2-55-Regular.otf` |
| `AvenirNextLTProRegularIt` | `AlibabaPuHuiTiRegular` | `AlibabaPuHuiTi-2-55-Regular.otf` |
| `AvenirNextLTProUltLt` | `AlibabaPuHuiTiRegular` | `AlibabaPuHuiTi-2-55-Regular.otf` |
| `AvenirNextLTProUltLtIt` | `AlibabaPuHuiTiRegular` | `AlibabaPuHuiTi-2-55-Regular.otf` |

## 初始化背景

应用启动时 `AppTypeFaceTask` 会初始化 `AppTextTypeHelper`，默认字体是 `AppTypeFace.AlibabaPuHuiTiRegular`，并用 `TypefaceUtil.replaceSystemDefaultFont` 做全局替换补充。注释里说明过：OPPO、VIVO 等机型上全局替换不一定生效，因此项目用 `DefaultText` 这类控件作为主要兜底方式。

## 常见错误

- 新布局直接写普通 `TextView` / `Button`，导致字体体系不一致。
- Gradle 里写成 `libs.defaultText`；正确是 `libs.defalutText`。
- 看到老字体枚举就恢复旧字体文件；应按“老枚举到新枚举映射”处理。
- 只设置 `android:textStyle="bold"`，但周边代码用的是 `app:typefaceStyle`、`app:typefaceName` 或 `AppTextTypeHelper`。
- 只在选中状态设置粗体，未选中状态没有恢复 normal。
- 未确认 `AppTypeFaceTask` 就改全局字体初始化逻辑。
