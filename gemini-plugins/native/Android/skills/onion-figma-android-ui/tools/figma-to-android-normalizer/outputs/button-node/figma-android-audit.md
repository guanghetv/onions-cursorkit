# Figma Android 字段核对

## 1. 输入

| 项 | 值 |
| --- | --- |
| Figma URL | <https://www.figma.com/design/vcvQuwJylhH27Mr3R6VwSs/C%E7%AB%AF%E5%9F%BA%E7%A1%80%E7%BB%84%E4%BB%B64.0.0?node-id=1-1580&m=dev> |
| fileKey | `vcvQuwJylhH27Mr3R6VwSs` |
| nodeId | `1:1580` |
| Figma 文件 | `C端基础组件4.0.0` |
| 密度策略 | `2x` |
| 目标 | `component` |
| 输入路径 | `tools/figma-to-android-normalizer/fixtures/button-node.md` |

## 2. 元素清单

| nodeId | name | type | role | parentId | componentSet | variant |
| --- | --- | --- | --- | --- | --- | --- |
| `1:1580` | `size=huge, type=default, disabled=no, theme=yellow, ShowArrow=no, icon=no` | `COMPONENT` | `button` |  | `圆形按钮` | `{"size":"huge","type":"default","disabled":"no","theme":"yellow","ShowArrow":"no","icon":"no"}` |
| `1:1581` | `文案` | `TEXT` | `text` | `1:1580` | `` | `{}` |

## 3. 提取字段

| nodeId | layout | text | fills | radius |
| --- | --- | --- | --- | --- |
| `1:1580` | `{"ref":"layout_MP52LT","mode":"row","height":120,"padding":"0px 80px","gap":"10px"}` | `{"characters":null,"styleRef":null,"fontFamily":null,"fontWeight":null,"fontSize":null}` | `{"ref":"fill_LF127D","fills":["#FFD633"]}` | `999px` |
| `1:1581` | `{"ref":"layout_NOMTL6","mode":"none","height":null,"padding":null,"gap":null}` | `{"characters":"文案","styleRef":"style_JW7EOF","fontFamily":"Alibaba PuHuiTi 2.0","fontWeight":800,"fontSize":44}` | `{"ref":"fill_CAVI0D","fills":["#2E2E3A"]}` |  |

## 4. 展开引用

| nodeId | field | ref | status |
| --- | --- | --- | --- |
| `1:1580` | `layout` | `layout_MP52LT` | `resolved` |
| `1:1580` | `fills` | `fill_LF127D` | `resolved` |
| `1:1581` | `layout` | `layout_NOMTL6` | `resolved` |
| `1:1581` | `textStyle` | `style_JW7EOF` | `resolved` |
| `1:1581` | `fills` | `fill_CAVI0D` | `resolved` |

## 5. 未知字段

没有未知字段。

## 6. 当前阶段

这份字段核对由 Figma MCP Normalizer 生成，只能证明已保存的 MCP 输出被整理成了结构化模型。

它不能证明 Token 匹配、Android 代码生成或视觉还原已经完成。
