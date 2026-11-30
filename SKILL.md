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
  - 主容器必须占满 `100%` 宽度（**不设固定 `max-width` 上限**），配合 `clamp()` 响应式字号，使板书红字在大屏上自动放大至 `22px~25px`、画布自适应撑满右侧空间。
- **上全宽题干 + 下左板书右图**：
  - **上方通栏题干卡**：100% 宽度展示原题题干（含必要的前问已知条件与原位填空槽），不与左栏挤压。
  - **左栏（板书区）**：
    - 顶部放置轻量进度圆点与控制按钮（`上一步` / `下一步 (空格)` / `全部展开` / `重置`）。
    - 下方采用**干净的大字号加粗红字（`#c81e1e`）直排板书**，**严禁小卡片套娃**，点击左区空白或按空格键逐行浮现。
    - **详尽无跳步**：每步必须写出完整几何依据、相似比例代入过程与代数化简结果，严禁跳跃关键推导步骤。
  - **右栏（交互图解区，`position: sticky`）**：
    - 保持 Canvas/SVG 图形大尺寸等比例呈现（推荐 `aspect-ratio: 880 / 600`），无多余外框干扰。
- **黑板批注与尺规作图工具**：必须内联 `math-interactive-courseware/layers/annotation_components.js`（`InkAnnotationLayer`），在顶栏提供 `✏️ 批注` 开关，挂载全屏透明批注画布 `#inkOverlay`（**默认 `display: none`**，仅开启批注时显示），支持触控穿透、平滑画笔（含虚线）、荧光笔、8 种几何作图工具、橡皮擦与分 Tab 独立笔迹存储；初始化时**必须先渲染主体页面再 `try/catch` 挂载 `InkAnnotationLayer`**，且不重复绑定工具栏事件。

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

---

## 三、数学排版与用语规范（对齐全局 `AGENTS.md`）
1. **中西文零空格**：中文与字母、数字、运算符、单位之间严禁手动加空格（如 `篮球半径0.12m`、`前移s米`）。
2. **正斜体规范**：
   - 几何顶点、线段字母、代数变量（如 `AB`、`x`、`y`、`s`）：`Times New Roman` **斜体**（`<var>` 或 `<i class="m">`）。
   - 数字、计量单位（`m`、`cm`）、运算符、`Rt`、全等判定（`SAS`、`AAS` 等）：`Times New Roman` **正体**。
3. **结构化公式**：
   - HTML 中严禁裸写单行斜杠分式 `a/b` 或无顶线根号 `√(...)`，必须使用 `.fraction` 叠置分式与 `.sqrt` 带水平顶线根号。
   - **相似证明禁令**：相似（`∽` / “相似”）后严禁附加 `（AA）`、`（SAS）` 等括号记号。
4. **严谨用语**：严禁出现“秒杀”、“秒得”、“秒解”、“大招”等口语化词汇。

---

## 四、性能与交付自检清单
1. 输出**单文件自包含 HTML**（零外部 CDN 依赖，双击即可在浏览器离线打开）。
2. **事件驱动按需重绘**：严禁使用 60fps 无限空转 `requestAnimationFrame` 循环导致大屏交互卡顿或卡死（仅动画播放期间临时启用 `rAF`，播完即停）。
3. 生成后必须核查：
   - 所有滑块范围、临界值、分类讨论判定逻辑与数学推导 100% 一致；
   - 图形标签、状态提示胶囊与几何顶点无重叠遮挡；
   - 左键/单指拖拽平移、滚轮缩放、`⤢ 大图`、`⛶ 全屏` 与 `✏️ 批注` 互不冲突；
   - JavaScript 经 `node --check` 与 Node + Mock DOM 模拟运行均无语法错误、TDZ 异常或运行时异常。
