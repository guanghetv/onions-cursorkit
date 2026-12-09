# 仓库与 App 映射

## 本地根目录

不要写死某个用户的家目录。优先读 skill 根目录 [`config.local.json`](../config.local.json)：

- `ios_root` → `$IOS_ROOT`（主工程）
- `yclibrary_root` → `$YCLIBRARY_ROOT`（子库）

完整优先级与字段说明见 [config.md](config.md)、[clone-repos.md](clone-repos.md)。

## 主工程

| App_name（飞书） | 目录名 | GitLab |
|------------------|--------|--------|
| 洋葱学园 | `YCMath-iOS` | `ios/apps/YCMath-iOS` |
| 教师版 | `onionTeacher-iOS` | `teacher/iOS/onionTeacher-iOS` |
| 合作校 | `onionschool-ios` | `teacher/iOS/onionschool-ios` |

同目录下可能还有 `YCMath-iOS 2`、`YCMath-iOS5` 等副本：**默认用无后缀规范名**。规范目录不存在时 **clone 规范名**，不要自动改用带后缀副本（用户明确指定除外）。

## 跳过的 App_name

无对应三主工程时 **跳过**：

- Pico
- 洋葱星球-平板
- Mac桌面应用

## 子库

组件化 Pod 源码在 `$YCLIBRARY_ROOT`。定位：

1. 主工程 `Podfile` 搜 Pod 名；有 `:path` 则以 path 为准。
2. 无 path 时在 `$YCLIBRARY_ROOT/<Pod名>` 查找。
3. 本地缺失 → [clone-repos.md](clone-repos.md) + [clone-urls.tsv](clone-urls.tsv)；仍无则在 https://gitlab.yc345.tv/ios 与 https://gitlab.yc345.tv/teacher/iOS 及其子组搜索。

子库默认基线：`master`，否则 `main`。

## 远程

GitLab：`gitlab.yc345.tv`。MR 目标分支与建分支基线一致。
