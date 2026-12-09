---
name: onion-image-loader
description: >-
  洋葱 Android 项目图片加载约定：YCImageLoader / ImageLoader、ImageView.loadImage、
  loadRoundImage、ImageLoader.builder、GlideImageLoaderStrategy、LoaderResultCallBack、
  占位图、圆角、scaleType、缓存、预加载和直接 Glide 例外。Use when adding, modifying,
  reviewing, or explaining image loading code for avatars, banners, covers, dialogs,
  PhotoView, GIF, rounded images, or Glide usage.
---

# 洋葱图片加载（ImageLoader）用法

## 适用范围

项目图片加载优先使用洋葱封装：

```kotlin
import com.yangcong345.foundation.imageloader.core.loadImage
import com.yangcong345.foundation.imageloader.core.loadRoundImage
import com.yangcong345.foundation.imageloader.core.ImageLoader
```

封装底层当前使用 `GlideImageLoaderStrategy`，内部会检查 `Activity` / `FragmentActivity` 是否已销毁，避免常见生命周期崩溃。

## 优先级

新增业务代码按以下优先级选择：

1. 普通图片：`ImageView.loadImage(...)`
2. 圆角图片：`ImageView.loadRoundImage(...)`
3. 需要 `scaleType`、占位图、缓存、圆形、模糊、回调等高级能力：`ImageLoader.builder(...)`
4. 只有特殊控件或封装无法满足时才直接使用 `Glide.with(...)`，例如 `PhotoView` 特殊监听、测试代码、特殊 target。

不要在普通业务列表、头像、banner、封面里直接写 Glide。

## 普通图片

最常见写法：

```kotlin
imageView.loadImage(url)
```

带占位图：

```kotlin
imageView.loadImage(avatarUrl, R.drawable.my_avatar_rounded)
```

指定 `scaleType`：

```kotlin
imageView.loadImage(imageUrl, ImageView.ScaleType.FIT_CENTER)
```

加载本地 drawable 资源：

```kotlin
imageView.loadImage(R.drawable.some_image)
```

`loadImage(url)` 的 `url` 可以为 null，封装会转为空字符串；但如果业务语义上空 URL 不应展示图片，先做显隐控制，避免复用 View 显示旧状态。

## 圆角图片

统一圆角，单位是 dp：

```kotlin
imageView.loadRoundImage(url, 8f)
imageView.loadRoundImage(url, 12f, null)
```

四角不同圆角：

```kotlin
imageView.loadRoundImage(url, leftTop = 12, rightTop = 12, leftBottom = 0, rightBottom = 0)
```

实现里会把 dp 转成 px；不要在调用 `loadRoundImage` 时手动传 px。

## Builder 高级用法

需要更多配置时使用 builder：

```kotlin
ImageLoader.builder(imageView, url)
    .placeholder(R.drawable.placeholder)
    .scaleType(ImageView.ScaleType.CENTER_INSIDE)
    .show()
```

常用配置：

- `.placeholder(resId)`：占位图。
- `.error(resId)`：加载失败图。
- `.scaleType(ImageView.ScaleType.CENTER_CROP/FIT_CENTER/CENTER_INSIDE)`：对应 Glide transformation。
- `.imageRadiusDp(radius)`：统一圆角。
- `.imageRadiusDp(leftTop, rightTop, leftBottom, rightBottom)`：四角圆角。
- `.isCircle()`：圆形裁剪。
- `.blurImage(true).blurValue(value)`：高斯模糊。
- `.override(width, height)`：指定加载尺寸。
- `.asGif(true)`：按 GIF 加载。
- `.isSkipMemoryCache(true)`：跳过内存缓存。
- `.diskCacheStrategy(...)`：磁盘缓存策略。
- `.listener(callback)`：监听加载结果。

示例：需要 `adjustViewBounds` 生效时，项目中已有跳过内存缓存写法：

```kotlin
imageView.setAdjustViewBounds(true)
ImageLoader.builder(imageView, imageUrl)
    .scaleType(ImageView.ScaleType.FIT_CENTER)
    .isSkipMemoryCache(true)
    .show()
```

## Compose 页面复用 ImageLoader

当前项目 Compose 页面如果需要复用现有图片加载封装，可以用 `AndroidView` 承载 `ImageView`，再调用 `ImageLoader.builder(...)`。这样可以继续使用统一占位图、错误图、圆形裁剪和生命周期保护，不要为了示例页面直接引入 Glide 调用。

```kotlin
@Composable
private fun PageAvatar(avatarUrl: String) {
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
}
```

如果目标项目已经统一接入 Coil/Compose 图片组件，按目标项目现有封装；没有统一封装时，优先用上面的 `AndroidView + ImageLoader` 方式保持和 XML 页面一致。

## 加载回调

使用 `LoaderResultCallBack<T>`：

```kotlin
imageView.loadImage(
    url,
    object : LoaderResultCallBack<Drawable>(Drawable::class.java) {
        override fun onSucc(resourceType: Drawable?) {
            // success
        }

        override fun onFail(t: Throwable?) {
            LogUtils.e("load image failed: ${t?.message}")
        }
    }
)
```

回调类型由 `clazz` 决定；普通图片通常用 `Drawable::class.java`。不要在回调里持有长生命周期对象或 Activity 强引用做异步延迟操作。

## 预加载、下载和缓存

预加载：

```kotlin
ImageLoader.preload(context, url)
```

同步下载：

```kotlin
val drawable = ImageLoader.download(context, url, Drawable::class.java)
```

`download(...)` 是阻塞调用，必须在子线程中执行。

清理内存缓存：

```kotlin
ImageLoader.cleanMemory(context)
```

清理磁盘缓存：

```kotlin
ImageLoader.clearDisCache(context)
```

磁盘缓存清理是阻塞操作，应在后台线程执行。页面生命周期暂停/恢复图片请求可使用：

```kotlin
ImageLoader.pause(context)
ImageLoader.resume(context)
```

## 直接 Glide 的例外

只有在封装不满足需求时才直接使用 Glide。项目中已有例外：

- `PhotoView` 预览图需要监听显示进度/错误态。
- 预加载测试页面。
- 特殊 Lottie/PNG 分支的历史代码。

直接 Glide 时仍需注意生命周期，优先使用 `Glide.with(fragment)` 或 `Glide.with(view)`，不要无脑使用 application context 加载到页面 View。

## 列表和复用注意事项

- Adapter 里加载头像、奖品图、任务图、排行图，优先 `holder.getView<ImageView>(...).loadImage(url)`。
- 对可能为空的 URL，先决定是否隐藏 ImageView 或设置默认图。
- 列表 item 中不要在图片回调里启动重型逻辑。
- 圆角、模糊、override 都会增加处理成本，高频列表里谨慎使用。
- 占位图要符合业务默认态，避免 RecyclerView 复用时短暂显示旧图。

## 初始化说明

库提供：

```kotlin
ImageLoader.init(context, ImageLoaderConfig.Builder(LoaderEnum.GLIDE, GlideImageLoaderStrategy()).build())
```

但当前实现当未显式初始化时也会 fallback 到 `GlideImageLoaderStrategy`。新增普通业务代码不需要重复初始化；只有接入新图片加载策略或全局配置时才改初始化。

## 修改检查清单

新增或修改图片加载前后检查：

- 普通图片是否使用 `loadImage` / `loadRoundImage`，而不是直接 Glide。
- Compose 页面是否优先复用 `AndroidView + ImageLoader` 或目标项目已有 Compose 图片封装。
- 是否需要占位图或错误图，尤其是头像、banner、弹窗图片。
- scaleType 是否明确，避免图片裁剪不符合设计。
- 圆角单位是否传 dp。
- 是否处理空 URL 和 View 复用问题。
- 是否避免在已销毁页面继续加载或在回调里持有 Activity。
- 是否只有特殊需求才使用 `isSkipMemoryCache(true)`、`override(...)`、模糊或直接 Glide。
