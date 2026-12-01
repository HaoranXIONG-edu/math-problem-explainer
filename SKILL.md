---
name: math-problem-explainer
description: Use this skill whenever the user asks to create an HTML explanation page or interactive demo for specific math exam problems,压轴题, or student Q&A (试卷讲评 / 压轴题精讲 / 动点分类讨论演示). Distinct from math-interactive-courseware (which is for full 40-minute classroom lessons with covers and learning goals), this skill produces focused, zero-clutter single-file HTML explainers with dynamic parameter sliders, local zoom-in views, angle markings, and step-by-step derivations.
---

# 数学试题精讲交互式 HTML 生成规范

当用户要求为**具体某道/几道数学试题、压轴题或错题答疑**生成讲解 HTML 时，执行本规范（与用于整节课/学案的 `math-interactive-courseware` 区分开）。

---

## 一、定位与适用场景
- **本技能（`math-problem-explainer`）**：面向**试卷讲评、压轴题精讲、学生答疑**。打开即直奔题干与图形，**不加标准封面、学习目标、四环节阶段栏**等课堂教学冗余结构。
- **对比 `math-interactive-courseware`**：仅当用户明确要求基于 `.docx` 学案生成整节课堂课件或明确指定使用课堂课件规范时，才使用 `math-interactive-courseware`。

---

## 二、页面结构与交互设计铁律

### 1. 极简顶栏、大屏全屏自适应与“上题干+下左板书右图”布局
- **顶栏**：仅展示题目标题、必要的小问切换 Tab（单问精讲时不放多余 Tab）、**`✏️ 批注`** 按钮以及 **`⛶ 全屏`** 按钮，紧凑排布不溢出。
- **大屏全屏自适应（严禁在 2K/4K 大屏上左右留白缩成一团）**：
  - 主容器必须占满 `100%` 宽度（**不设固定 `max-width` 上限**），配合 `clamp()` 响应式字号，使板书红字随屏放大（1080p 约 `24~26px`，4K 约 `44~46px`）；`clamp()` 上界必须按“1080p 目标字号 × 2”给足，**不得卡在 25px 这类固定小值**。
  - **纵向撑满视口**：`body` 用 flex 纵向布局，`.page-wrap` 与 `.stage-grid` 设 `flex:1`，板书卡 `min-height: clamp(560px, calc(100vh - 300px), 2100px)`，1080p/2K/4K 下页面都必须铺满整屏纵向空间，**严禁页面底部留下大片灰白空白**。
  - **画布高清铁律（DPR + 等比字号）**：`#canvas` 的 backing store 必须为 `CSS 尺寸 × devicePixelRatio`（上限 3），每次重绘先用 `ctx.setTransform(s*dpr,0,0,s*dpr,0,0)` 重置变换；逻辑坐标系以 `880×600` 为基准（`s = cssW/880`，下限 0.85、上限 2.6），使 4K 屏上图形与标注字号一并放大；画布内字号/角弧半径/顶点半径必须经统一缩放函数（如 `F(px)`）换算，**严禁写死 `12px` 后在高分屏上变成蚂蚁字**。
- **上全宽题干 + 下左板书右图**：
  - **上方通栏题干卡**：100% 宽度展示原题题干（含必要的前问已知条件与原位填空槽），不与左栏挤压。
  - **左栏（板书区）**：
    - 顶部放置轻量进度圆点与控制按钮（`上一步` / `下一步 (空格)` / `全部展开` / `重置`）。
    - 下方采用**干净的大字号加粗红字（`#c81e1e`）直排板书**，**严禁小卡片套娃**，点击左区空白或按空格键逐行浮现。
    - **详尽无跳步**：每步必须写出完整几何依据、相似比例代入过程与代数化简结果，严禁跳跃关键推导步骤。
  - **右栏（交互图解区，`position: sticky`）**：
    - 保持 Canvas/SVG 图形大尺寸等比例呈现（推荐 `aspect-ratio: 880 / 600`），画布随右栏剩余高度伸展（`flex:1`），**不要留“图小、白边大”的空白**。
  - **键盘交互**：空格/`→`/`↓`/`PageDown` 推进，`←`/`↑`/`PageUp` 回退；`INPUT`/`TEXTAREA`/`SELECT` 聚焦时不拦截按键。
- **黑板批注与尺规作图工具**：必须内联 `math-interactive-courseware/layers/annotation_components.js`（`InkAnnotationLayer`），在顶栏提供 `✏️ 批注` 开关，挂载全屏透明批注画布 `#inkOverlay`（**默认 `display: none`**，仅开启批注时显示），支持触控穿透、平滑画笔（含虚线）、荧光笔、8 种几何作图工具、橡皮擦与分 Tab 独立笔迹存储；初始化时**必须先渲染主体页面再 `try/catch` 挂载 `InkAnnotationLayer`**，且不重复绑定工具栏事件。
  - **悬浮坞皮肤必须由宿主页兜底**：批注库只装配 DOM 与笔迹，工具条的 flex 布局、按钮皮肤、`#inkSubMenu` 二级菜单定位都要在模板 CSS 中显式给出。缺 `display:flex` 会导致按钮竖向堆叠后被库内 `max-height:64px` 裁成一条**空白圆角条**；缺 `#inkSubMenu{position:absolute}` 会让调色板面板变成普通块并撑爆工具条。模板已内置这套兜底样式，迁移到新页面时必须一并带走。
  - **皮肤唯一**：统一用“紧凑横排工具条（单排、约 580~640px 宽、高 60px）+ 点击画笔/荧光笔/作图按钮弹出二级胶囊菜单”的方案；**禁止再叠加库内 `ink-simple` 竖排小轨道类**（两套皮肤的 `!important`/`max-height` 互相压制，是“空白圆角条”的根本原因）。
  - **交付断言**：`tools/check.py` 会实际点开批注，校验工具条尺寸（宽>380、高 50~90 单排）、工具按钮在条内、二级菜单可弹出、**批注模式下页面控件仍可点**。
  - **层叠顺序铁律（批注时仍要能翻页/拖滑块）**：
    - `#penLayer` 全屏批注画布固定在 `z-index:900`，且 `pointer-events:auto` 时会吞掉整页点击；
    - 顶栏、板书控制条、图区工具栏、滑块区必须 `position:relative; z-index:940`（高于批注层、低于批注坞 950），否则老师“边写边翻页/边拖滑块”全部变成笔迹；
    - **图区卡片严禁 `position: sticky`**：sticky 会自建层叠上下文，子元素再高的 z-index 也抬不到批注层之上——需要粘性布局时改为给控件单独加 `position:fixed` 或放弃 sticky；
    - 批注坞必须内置 `上一步 / 下一步` 按钮（触摸屏/一体机的主要翻页入口，不依赖键盘）；
    - 批注坞还必须内置“`调节` 胶囊”：缩放 `－ 100% ＋ ↺` + 参数滑块 + 临界预设 chips。它不依赖页面控件层叠，在 `⤢ 大图` 这类自建层叠上下文的模式下同样可用（否则大图批注时调不了缩放/滑块）。滑块与预设必须**复用页面原有控件**（`#paramRange.dispatchEvent('input')` / `#simPresets button.click()`），禁止另写一套状态。
  - **矮屏紧凑模式**：`@media (max-height:840px)` 下收紧内边距与最小高度、把批注坞按钮降到 38px，保证 1366×768 一体机一屏放下、少遮挡板书。

### 2. 动点、参数与自由缩放平移规范（先动态展示，再自由放大精讲）
- 凡涉及**动点（如点 $P$ 运动）、参数平移（如前移 $s$）、碰撞反弹、翻折变化**的题目：
  1. **先做动态探索视图**：提供大尺寸滑块、播放/暂停/重播按钮，以及**临界点快捷预设按钮**（例如 `情形1`、`临界点`、`情形2`），实时显示关键长度/坐标与当前分类状态，让学生直观看到**为什么会分成两类、分界点在哪里**。
  2. **画布原生自由缩放、拖拽平移与“全屏画布”沉浸模式（Pan & Zoom + Expand）**：右侧交互画布**必须支持鼠标滚轮以光标为中心矢量缩放（`50% ~ 600%`）、`＋`/`－`/`↺ 复位` 按钮、左键/单指拖拽平移**，以及 **`⤢ 大图`（全屏画布沉浸模式，保留顶栏可见以便随时切题或开启批注，按真实视口动态重设画布逻辑分辨率并支持 `Esc` 退出）**，让教室后排学生也能看清任意细节，**避免使用写死裁剪框的“局部聚焦”按钮**（仅尺度悬殊 10 倍以上的题如篮筐半径 `0.12m` 可额外提供一键特写）。
  3. **拖拽平移工程铁律（防失效/防卡顿）**：
     - `#canvas` 必须设置 `cursor: grab; touch-action: none; user-select: none; -webkit-user-select: none;`；
     - `pointerdown` 时仅响应主键左键或触控，调用 `e.preventDefault()`、用 `try/catch` 包裹 `setPointerCapture` 并记录 `activePointerId`；
     - `pointermove`、`pointerup`、`pointercancel` **必须绑定在 `window` 上**（按 `e.pointerId === activePointerId` 过滤），确保快速拖动或指针移出画布边界时不中断。

### 3. 几何标注、原题还原与零遮挡铁律
- **原题方位 1:1 还原**：几何图形的顶点方位（如 `A` 左 `C` 右、`D` 上 `B` 下）必须与原题试卷保持一致，严禁为省事随意旋转翻转导致师生对照困难。
- **状态提示外置**：动态状态标签（如当前分类情形、实时 `EF` 长度）必须放置在画布外部顶部的 `.visual-header` 胶囊（`#statusBadge`）中，**严禁在 Canvas 内部叠加浮动状态框遮挡几何图形**。
- **等角必标**：涉及全等、相似、角平分线或倒角推导时，**必须在图上用角弧（配合数字角 `∠1, ∠2` 或度数）把相等的角清晰标出**，并用不同浅色填充区分相似/全等三角形。
- **1:1 等比例坐标系（`equalAspect`）**：绘制圆、抛物线、几何图形时，x/y 轴必须等比例缩放，严禁将圆拉成椭圆。
- **几何坐标确定性**：所有顶点、垂足、交点、对称点坐标必须由几何关系或方程精确计算得出，严禁目测硬编码坐标。
- **幽灵轨迹必须标注**：为展示对称/延长关系而画出的虚线（如“撞板前轨迹延长线”“翻折前的原位置”），必须在图上给出图例文字或小样线条说明；**严禁出现无标注、看起来像“穿过实物”的虚线**。

---

## 三、数学排版与用语规范（对齐全局 `AGENTS.md`）
1. **中西文零空格**：中文与字母、数字、运算符、单位之间严禁手动加空格（如 `篮球半径0.12m`、`前移s米`）。
2. **正斜体规范**：
   - 几何顶点、线段字母、代数变量（如 `AB`、`x`、`y`、`s`）：`Times New Roman` **斜体**（`<var>` 或 `<i class="m">`）。
   - 数字、计量单位（`m`、`cm`）、运算符、`Rt`、全等判定（`SAS`、`AAS` 等）：`Times New Roman` **正体**。
3. **字体族（无屏幕例外、跨平台一致）**：中文一律正体**宋体**，拉丁字母/数字/运算符一律 `Times New Roman`：
   `font-family: "Times New Roman", "MPE Songti", "SimSun", "Songti SC", "STSong", serif;`
   - **宋体必须内嵌**：`layers/fonts/mpe-songti-{regular,bold}.woff2` 是 Noto Serif SC（SIL OFL 1.1，可随页面分发）子集，构建时以 base64 注入 `@font-face`（family `"MPE Songti"`，400/700 两档）。这样 Windows（SimSun）与 macOS（Songti SC）字形、字宽完全一致；`SimSun/Songti SC` 只作最后兜底。
   - 子集字符集 = 页面实际用字 ∪ GB2312 一级汉字（3755），体积约 1.5MB，内嵌后单文件约 2.2MB。**改了题面且出现生僻字时**必须重跑：`python3 tools/build_font_subset.py --download`（或在 `--source-dir` 指定 NotoSerifSC-Regular/Bold.otf）；`tools/check.py` 会校验子集覆盖页面全部可见字符。
   - **严禁**给内容区使用 `PingFang SC / Microsoft YaHei` 等黑体；`button/input/select/textarea` 必须 `font-family: inherit`。
   - **界面图标一律内联 SVG**：不得使用 emoji（🔍🏀📐📖🎨✏️）或生僻符号字符（⛶ ⤢ ⤡ ↺ ⠿ ▸ ✕）做按钮图标——这些字符会回落到各平台 emoji/符号字体，导致“同一份 HTML 在不同机器上长得不一样”，甚至缺字显示方框。图标统一走 `ICON` 常量 + `.lb-ico` 样式（24 viewBox、`currentColor`、`stroke-width:2`）。
   - **上标/下标**：`²` 可直接用字符；`f₁/f₂` 这类数字下标必须用 `<sub>` 元素（Times 正体、0.72em、`top:.34em`），**禁止**直接用 Unicode 下标字符 `₁/₂`（宋体回退会变成全角宽度，中文之间出现空隙）。
   - **画布内文字同样适用**：Canvas 不能混排，必须分段绘制——中文/数字/运算符用 `fontOf(px)`（Times+宋体正体），变量与顶点字母用 `fontOf(px, true)`（Times 斜体），并提供 `drawRuns(runs, x, y, align, halo)` 统一排版（见 `build_explainer.py`）。例如 `篮板BC(3.22)` 拆成 `篮板`+`BC`(斜体)+`(3.22)`，`A(2.78)` 拆成 `A`(斜体)+`(2.78)`。
   - **零空格同样适用于 UI 文案**：滑杆标题、判定徽标、预设按钮、视图标签中的字母变量也要用 `<var>` 包起来并去掉手写空格（如 `前移距离<var>s</var>=0.20m`、`临界<var>E</var>∈<var>AC</var>`）。
4. **结构化公式**：
   - HTML 中严禁裸写单行斜杠分式 `a/b` 或无顶线根号 `√(...)`，必须使用 `.fraction` 叠置分式与 `.sqrt` 带水平顶线根号。
   - **相似证明禁令**：相似（`∽` / “相似”）后严禁附加 `（AA）`、`（SAS）` 等括号记号。
5. **严谨用语**：严禁出现“秒杀”、“秒得”、“秒解”、“大招”等口语化词汇。
6. **相似链顶点对应**：`△A∽△B∽△C` 的链式写法要求三组顶点一一对应；逐三角形推导时若对应关系无法串成一条链，必须拆成两个式子分别书写，并补注“对应顶点：A↔D↔D，O↔C↔O，B↔B↔C”，**不得沿用原题中可能存在的错位字母顺序**。

---

## 四、性能与交付自检清单
1. 输出**单文件自包含 HTML**（零外部 CDN 依赖，双击即可在浏览器离线打开）。
2. **事件驱动按需重绘**：严禁使用 60fps 无限空转 `requestAnimationFrame` 循环导致大屏交互卡顿或卡死（仅动画播放期间临时启用 `rAF`，播完即停）。
3. 生成后必须执行仓库自检脚本（自动覆盖构建可复现、单文件无外链、`node --check`、关键能力抽查与无头浏览器冒烟测试）：

   ```bash
   python3 tools/check.py --build
   ```

   全部 `PASS` 才可交付；`FAIL` 项必须逐条修复，禁止手工跳过。
4. 生成后必须核查：
   - 所有滑块范围、临界值、分类讨论判定逻辑与数学推导 100% 一致；
   - 图形标签、状态提示胶囊与几何顶点无重叠遮挡；
   - 左键/单指拖拽平移、滚轮缩放、`⤢ 大图`、`⛶ 全屏` 与 `✏️ 批注` 互不冲突；
   - JavaScript 经 `node --check` 与 Node + Mock DOM 模拟运行均无语法错误、TDZ 异常或运行时异常。
