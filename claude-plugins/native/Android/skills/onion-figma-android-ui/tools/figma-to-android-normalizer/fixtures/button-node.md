# Figma 节点获取结果：圆形按钮 huge / yellow

## 来源

- Figma 文件：`C端基础组件4.0.0`
- URL：`https://www.figma.com/design/vcvQuwJylhH27Mr3R6VwSs/C%E7%AB%AF%E5%9F%BA%E7%A1%80%E7%BB%84%E4%BB%B64.0.0?node-id=1-1580&m=dev`
- `fileKey`：`vcvQuwJylhH27Mr3R6VwSs`
- `nodeId`：`1:1580`

## 获取到的内容概览

这个节点是一个 Figma `COMPONENT`，属于组件集 `圆形按钮`。

- 组件名称：`size=huge, type=default, disabled=no, theme=yellow, ShowArrow=no, icon=no`
- 组件集：`圆形按钮`
- 节点类型：`COMPONENT`
- 子节点：一个文本节点 `文案`
- 背景色：`#FFD633`
- 文本色：`#2E2E3A`
- 圆角：`999px`
- 高度：`120px`
- 横向 padding：`80px`
- 文本字体：`Alibaba PuHuiTi 2.0`
- 字重：`800`
- 字号：`44`

## 结构化内容

```yaml
metadata:
  name: C端基础组件4.0.0
  components:
    1:1580:
      id: 1:1580
      key: d0cda538b23d6a99146270576c5283fb5c6086a7
      name: size=huge, type=default, disabled=no, theme=yellow, ShowArrow=no, icon=no
      componentSetId: 1:1579
  componentSets:
    1:1579:
      id: 1:1579
      key: 4f5eb5f727eb8ac27efc3682400adb4fe2fd6096
      name: 圆形按钮
      description: ''
nodes:
  - id: 1:1580
    name: size=huge, type=default, disabled=no, theme=yellow, ShowArrow=no, icon=no
    type: COMPONENT
    layout: layout_MP52LT
    fills: fill_LF127D
    borderRadius: 999px
    children:
      - id: 1:1581
        name: 文案
        type: TEXT
        layout: layout_NOMTL6
        text: 文案
        textStyle: style_JW7EOF
        fills: fill_CAVI0D
globalVars:
  styles:
    layout_MP52LT:
      mode: row
      justifyContent: center
      alignItems: center
      gap: 10px
      padding: 0px 80px
      sizing:
        horizontal: hug
        vertical: fixed
      dimensions:
        height: 120
    fill_LF127D:
      - '#FFD633'
    layout_NOMTL6:
      mode: none
      sizing:
        horizontal: hug
        vertical: hug
    style_JW7EOF:
      fontFamily: Alibaba PuHuiTi 2.0
      fontStyle: 95 ExtraBold
      fontWeight: 800
      fontSize: 44
      textAlignHorizontal: LEFT
      textAlignVertical: TOP
    fill_CAVI0D:
      - '#2E2E3A'
```

## 可映射到本地 Token 的字段

| Figma 字段 | Figma 值 | 本地可映射方向 |
| --- | --- | --- |
| `name.size` | `huge` | `tokenProvider.button.sizeHg` |
| `name.theme` | `yellow` | `GlobalTokens.colorYellow50` |
| `layout_MP52LT.dimensions.height` | `120px` | 按当前项目约定换算后设置按钮高度，例如 `customHeight` |
| `layout_MP52LT.padding` | `0px 80px` | 按换算结果设置左右 padding |
| `fill_LF127D` | `#FFD633` | 黄色按钮背景 |
| `borderRadius` | `999px` | 胶囊按钮圆角，可用 drawable shape 或自定义背景实现 |
| `style_JW7EOF.fontSize` | `44` | 按换算结果设置文字字号 |
| `style_JW7EOF.fontWeight` | `800` | 映射到粗体字重 |
| `fill_CAVI0D` | `#2E2E3A` | `GlobalTokens.colorGray50` |

## 说明

这次 MCP 读取的是 URL 中指定的单个节点 `1:1580`，不是整份组件库。因此返回内容只包含该按钮组件、它所属的组件集信息，以及该组件直接用到的布局、填充和文本样式变量。
