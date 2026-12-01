# 试题交互式讲评（math-problem-explainer）

面向**试卷讲评、压轴题精讲、大屏互动教学与学生答疑**的单文件 HTML 生成 Pipeline。

> 与面向整节新授课/学案的 `math-interactive-courseware` 区分：本 Pipeline 去掉了封面、学习目标与课堂四环节阶段栏等冗余结构，打开即直奔题干与交互几何画布。

## 核心特性

1. **大屏全屏自适应与“上题干+下左板书右图”布局**：
   - 取消固定 `max-width` 限制，100% 铺满教室一体机或 2K/4K 大屏；
   - 上方通栏题干卡 + 左侧干净的大字号加粗红字直排板书（无小卡片套娃，每步推导详尽无跳步）+ 右侧等比例交互画布。
2. **动点滑块探索与原生自由缩放/平移**：
   - 涉及动点、平移、碰撞、翻折分类讨论时，提供参数滑块与临界点快捷预设；
   - 画布支持**鼠标滚轮以光标为中心矢量缩放（`50%~600%`）**、`＋`/`－`/`↺ 复位` 按钮及**左键/单指按住拖动平移**。
3. **全屏显示与“全屏画布”沉浸模式（`⛶ 全屏` / `⤢ 大图`）**：
   - 支持浏览器全屏授课；点击 `⤢ 大图` 可将题图铺满全屏（保留顶栏随时切题或批注），动态重设画布分辨率保证教室后排清晰可见。
4. **原汁原味 Goodnotes 悬浮批注与 8 种数学尺规工具**：
   - 完整集成 `InkAnnotationLayer` 双离屏压感画布、二级调色/粗细菜单、折叠迷你悬浮球、`Ctrl+Z` 撤销/重做、橡皮大小弹层以及坐标系四角手柄二次缩放/移动。
5. **数学教研排版铁律**：
   - 中西文零空格、几何顶点与代数变量使用 `Times New Roman` 斜体、叠置分式与带顶线根号、相似证明不附带括号判定简写、原题方位 1:1 还原且状态标签外置零遮挡。

## 目录结构

```text
math-problem-explainer/
├── SKILL.md                                  # 试题交互式讲评生成规范
├── layers/
│   ├── annotation_components.js              # 黑板批注与 8 种数学尺规作图组件库
│   └── ink_floating.css                      # Goodnotes 浮动批注坞与悬浮球样式
├── tools/
│   └── check.py                              # 交付自检（可复现 / 单文件 / JS 语法 / 无头浏览器冒烟）
└── examples/
    └── 20261127_q7_q9/
        ├── build_explainer.py                # 示例构建脚本（第7题(2)② & 第9题）
        └── 第7题与第9题_试题精讲.html          # 生成的单文件离线讲评页面
```

## 快速构建示例

```bash
python3 examples/20261127_q7_q9/build_explainer.py
```

生成的 `第7题与第9题_试题精讲.html` 为零外部依赖的单文件 HTML，双击即可在任意浏览器中离线打开使用。

## 字体规范（跨平台一致）

正文中文统一**宋体**、字母/数字/运算符统一 **Times New Roman**，字体栈：`"Times New Roman", "MPE Songti", "SimSun", "Songti SC", "STSong", serif`。

- **宋体已内嵌**：`layers/fonts/mpe-songti-{regular,bold}.woff2` 为 Noto Serif SC 子集（SIL OFL 1.1，可随页面分发），构建时 base64 注入 `@font-face`，Windows / macOS / 一体机字形与字宽完全一致，不再依赖系统 SimSun / Songti SC。
- 子集字符集 = 页面用字 ∪ GB2312 一级汉字（3755），约 1.5MB；内嵌后单文件约 **2.2MB**。改了题面且出现生僻字时重跑 `python3 tools/build_font_subset.py --download`，`tools/check.py` 会校验覆盖率。
- `<var>` 变量与几何顶点斜体；数字、单位、`Rt`、判定缩写正体；`f₁/f₂` 用 `<sub>` 而非 Unicode 下标；Canvas 混排标签（`篮板BC(3.22)`、`A(2.78)`、`r=0.12`）由 `drawRuns()` 分段绘制。
- **界面图标全部内联 SVG**（`ICON` 常量），不使用 emoji / ⛶⤢↺⠿ 等符号字符，避免各平台 emoji 字体差异与缺字方框。

## 大屏适配与画质

- **字号随屏放大**：板书 `clamp(19px, 1.36vw, 46px)`，1080p 约 26px、4K 约 46px；`clamp()` 上界按 1080p 目标字号 ×2 给足。
- **纵向铺满**：`body` 纵向 flex + `.stage-grid{flex:1}`，板书卡与图区等高吃掉剩余视口高度，页面底部不留大片空白。
- **画布高清**：backing store 为 `CSS 尺寸 × devicePixelRatio`（≤3），逻辑坐标系固定 `880×600` 基准（`s = cssW/880`），画布内字号/角弧/顶点半径统一经 `F(px)` 等比放大——4K 投影下图形与标注一起变大且不发虚。
- **全屏画布避让**：`--topbar-h` 由 JS 实测顶栏高度并同步，顶栏换行时 `⤢ 大图` 也不会压住顶栏。
- **批注不挡操作**：批注层（z:900）之上的顶栏/板书控制条/图区工具栏/滑块区统一 `z-index:940`，批注模式下仍可翻页、拖滑块、切视图；批注坞内置“上一步/下一步”，以及“调节”胶囊（缩放 + 参数滑块 + 临界预设，大图模式下同样可用）；矮屏（≤840px 高）自动进入紧凑模式。

## 交付自检

```bash
python3 tools/check.py --build
```

自动校验：产物与脚本可复现、单文件零外链、占位符已替换、内联 JS 过 `node --check`、关键能力存在、批注坞/二级菜单尺寸、无头浏览器打开无 console error 且板书/画布/页面高度正常。全部 `PASS` 才可交付。

## 构建瘦身

`layers/annotation_components.js` 里的 `@demo-only:start … @demo-only:end` 区段（`STANDALONE_INK_CSS` + `injectStyles` + `createInteractiveDemo`）只服务于独立预览页，`build_explainer.py` 在生成单文件时会自动裁掉，产物由约 183KB 降到约 150KB；库文件本身保持完整，单独引用仍可挂载演示组件。
