import base64
import pathlib
import re

LAYERS_DIR = pathlib.Path(__file__).resolve().parents[2] / "layers"
FONTS_DIR = LAYERS_DIR / "fonts"
INK_CSS = (LAYERS_DIR / "ink_floating.css").read_text(encoding="utf-8")


def font_license_comment() -> str:
    """把 OFL 许可全文放进 HTML 注释，保证单文件分发时也满足字体授权要求。"""
    license_path = FONTS_DIR / "OFL.txt"
    text = license_path.read_text(encoding="utf-8") if license_path.exists() else "SIL Open Font License 1.1"
    return "<!--\n" + text.replace("--", "- -") + "-->" if text else ""


def embedded_font_css() -> str:
    """把 Noto Serif SC 子集以 base64 内嵌，保证 Windows/macOS/一体机字形一致。

    字体为 SIL OFL 1.1（见 layers/fonts/OFL.txt），可随页面分发；
    子集由 tools/build_font_subset.py 生成（字符集 = 页面实际用字 ∪ GB2312 一级字）。
    """
    faces = []
    for weight, name in ((400, "mpe-songti-regular.woff2"), (700, "mpe-songti-bold.woff2")):
        path = FONTS_DIR / name
        if not path.exists():
            raise SystemExit(
                f"缺少内嵌字体 {path}\n"
                "请先运行：python3 tools/build_font_subset.py --download"
            )
        payload = base64.b64encode(path.read_bytes()).decode("ascii")
        faces.append(
            "@font-face {\n"
            '  font-family: "MPE Songti";\n'
            "  font-style: normal;\n"
            f"  font-weight: {weight};\n"
            "  font-display: swap;\n"
            f'  src: url(data:font/woff2;base64,{payload}) format("woff2");\n'
            "}"
        )
    return "\n".join(faces)


def load_annotation_js() -> str:
    """读取批注库，并裁掉只有独立预览页才用到的演示组件。

    `layers/annotation_components.js` 里 `@demo-only:start ... @demo-only:end`
    区段（STANDALONE_INK_CSS + injectStyles + createInteractiveDemo，约 30KB）
    只服务于 component_library_preview.html；讲评页不挂载该演示，裁掉后单文件
    体积从约 175KB 降到约 145KB，且不影响任何笔迹/工具条功能。
    库文件本身保持完整，单独使用时仍可挂载演示。
    """
    js = (LAYERS_DIR / "annotation_components.js").read_text(encoding="utf-8")
    js, n_region = re.subn(
        r"[ \t]*/\* @demo-only:start.*?/\* @demo-only:end \*/[ \t]*\n?",
        "",
        js,
        flags=re.S,
    )
    lines = js.splitlines(keepends=True)
    kept = [ln for ln in lines if "@demo-only:export" not in ln]
    if n_region != 1 or len(lines) - len(kept) != 2:
        raise SystemExit(
            f"批注库 demo-only 标记异常：区段 {n_region} 个、导出条目 {len(lines) - len(kept)} 行（应为 1 和 2）"
        )
    return "".join(kept)


ANN_JS = load_annotation_js()
ORIG_INK_CSS = INK_CSS

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>20261127作业1 · 第7题(2)②与第9题精讲</title>
  <!--
    本页内嵌 Noto Serif SC 子集字体（family "MPE Songti"）。
    Copyright 2012 Google Inc. All Rights Reserved.
    Licensed under the SIL Open Font License, Version 1.1（全文如下，亦见 layers/fonts/OFL.txt）。
  -->
  __FONT_LICENSE__
  <style>
    /* ===== 内嵌宋体子集（跨平台字形一致，SIL OFL 1.1） ===== */
    __EMBED_FONT_CSS__

    :root {
      --bg: #f1f5f9;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #64748b;
      --border: #e2e8f0;
      --primary: #2563eb;
      --red: #c81e1e;
      --purple: #7c3aed;
      --green: #16a34a;
      --orange: #ea580c;
      /* 顶栏实测高度，供“全屏画布”模式与自定义偏移复用（JS 会持续同步） */
      --topbar-h: 52px;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }

    /* 表单控件默认不继承字体，这里统一成宋体/Times，避免工具栏出现黑体 */
    button, input, select, textarea, output { font-family: inherit; }

    html, body {
      width: 100%;
      min-height: 100vh;
      /* 中文正体宋体、数字/字母/运算符 Times New Roman 正体（全局规范） */
      font-family: "Times New Roman", "MPE Songti", "SimSun", "Songti SC", "STSong", serif;
      background: var(--bg);
      color: var(--text);
      overflow-x: hidden;
    }

    /* 纵向撑满：顶栏 + 题干 + 板书/图区三段式，板书与图区等高吃掉剩余视口高度 */
    body {
      display: flex;
      flex-direction: column;
    }

    /* 极简顶栏 */
    .topbar {
      background: #0f172a;
      color: #fff;
      padding: 10px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
    }

    .topbar-title {
      font-size: clamp(14px, 1.02vw, 30px);
      font-weight: 700;
      display: flex;
      align-items: center;
      gap: 8px;
      white-space: nowrap;
    }

    .topbar-badge {
      background: var(--orange);
      font-size: clamp(11px, .75vw, 20px);
      padding: 2px 8px;
      border-radius: 6px;
      font-weight: 700;
    }

    .topbar-right {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }

    .tabs {
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
    }

    .tab-btn {
      background: rgba(255,255,255,0.08);
      color: #cbd5e1;
      border: 1px solid rgba(255,255,255,0.16);
      padding: 5px 10px;
      border-radius: 7px;
      font-size: clamp(12px, 0.85vw, 24px);
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s;
    }

    .tab-btn:hover { background: rgba(255,255,255,0.18); color: #fff; }
    .tab-btn.active { background: var(--primary); color: #fff; border-color: #3b82f6; }

    #pen, #fsBtn {
      background: rgba(255,255,255,0.14);
      color: #fff;
      border: 1px solid rgba(255,255,255,0.28);
      padding: 5px 12px;
      border-radius: 7px;
      font-size: clamp(12px, 0.85vw, 24px);
      font-weight: 700;
      cursor: pointer;
    }
    #pen.pen-active { background: #ef4444; border-color: #f87171; }
    #fsBtn.fs-active { background: var(--primary); border-color: #60a5fa; }

    /* 页面主体：上全宽题干 + 下左板书右图 */
    .page-wrap {
      width: 100%;
      padding: 14px 22px 22px;
      flex: 1 1 auto;
      display: flex;
      flex-direction: column;
      min-height: 0;
    }

    .stem-card {
      background: #ffffff;
      border: 1px solid var(--border);
      border-left: 5px solid var(--primary);
      border-radius: 12px;
      padding: 13px 18px;
      margin-bottom: 14px;
      font-size: clamp(15.5px, 1.12vw, 40px);
      line-height: 1.65;
      box-shadow: 0 2px 10px rgba(15,23,42,0.04);
    }

    .stem-tag {
      display: inline-block;
      background: var(--primary);
      color: #fff;
      font-size: 0.8em;
      font-weight: 700;
      padding: 1px 8px;
      border-radius: 5px;
      margin-right: 8px;
    }

    .stage-grid {
      display: grid;
      grid-template-columns: 1.12fr 0.88fr;
      gap: 18px;
      align-items: stretch;
      flex: 1 1 auto;
      min-height: 0;
    }

    @media (max-width: 980px) {
      .stage-grid { grid-template-columns: 1fr; }
    }

    /* 左侧：详尽规范红字直排板书 */
    .board-card {
      background: #ffffff;
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px 22px 24px;
      /* 至少铺满视口内可用高度；4K 一体机上随屏幕放大，避免“缩成一团” */
      min-height: clamp(560px, calc(100vh - 300px), 2100px);
      box-shadow: 0 4px 18px rgba(15,23,42,0.04);
      cursor: pointer;
    }

    .ctrl-pill-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 10px;
      padding-bottom: 12px;
      margin-bottom: 14px;
      border-bottom: 1px solid var(--border);
      cursor: default;
    }

    .step-dots {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: clamp(13px, .9vw, 24px);
      font-weight: 700;
      color: var(--muted);
    }

    .step-dot {
      width: clamp(28px, 1.9vw, 48px);
      height: clamp(28px, 1.9vw, 48px);
      border-radius: 50%;
      border: 1px solid #cbd5e1;
      background: #fff;
      color: #475569;
      font-size: clamp(13px, .9vw, 24px);
      font-weight: 700;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }

    .step-dot.done { background: #dbeafe; border-color: #93c5fd; color: var(--primary); }
    .step-dot.active { background: var(--primary); border-color: var(--primary); color: #fff; }

    .ctrl-actions { display: flex; gap: 8px; }

    .ctrl-btn {
      border: 1px solid var(--border);
      background: #f8fafc;
      color: var(--text);
      padding: 5px 13px;
      border-radius: 8px;
      font-size: clamp(13px, .88vw, 24px);
      font-weight: 600;
      cursor: pointer;
    }
    .ctrl-btn:hover { background: #e2e8f0; }
    .ctrl-btn.primary { background: var(--primary); border-color: var(--primary); color: #fff; }

    .board-hint {
      color: #94a3b8;
      font-size: clamp(18px, 1.35vw, 44px);
      font-weight: 700;
      padding: 24px 0;
    }

    .board-lines {
      display: flex;
      flex-direction: column;
      gap: 11px;
    }

    .board-line {
      /* 上界 46px：2K/4K 一体机上板书随屏等比放大，不靠固定小字号 */
      font-size: clamp(19px, 1.36vw, 46px);
      font-weight: 700;
      color: var(--red);
      line-height: 1.6;
      animation: fadeSlide 0.2s ease;
    }

    @keyframes fadeSlide {
      from { opacity: 0; transform: translateY(5px); }
      to { opacity: 1; transform: translateY(0); }
    }

    /* 界面图标：统一用内联 SVG（不依赖任何系统 emoji/符号字体，跨平台完全一致） */
    .lb-ico {
      width: 0.95em;
      height: 0.95em;
      margin-right: 0.32em;
      vertical-align: -0.12em;
      fill: none;
      stroke: currentColor;
      stroke-width: 2;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    /* 批注坞拖拽柄的 ⠿ 用 CSS 点阵绘制，避免依赖 braille 字符 */
    html body #inkToolbar.ink-floating #inkDrag .ink-grip { display: none; }
    html body #inkToolbar.ink-floating #inkDrag::before {
      content: "";
      width: 14px;
      height: 14px;
      flex: none;
      background-image: radial-gradient(circle, currentColor 1.6px, transparent 1.7px);
      background-size: 7px 7px;
      background-position: 0 0;
    }
    #inkQuickPanel .qk-btn svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 2; }

    /* 数学格式 */
    var {
      font-family: "Times New Roman", Times, serif;
      font-style: italic;
      font-weight: 700;
    }
    .math-rm { font-family: "Times New Roman", Times, serif; font-style: normal; }
    /* 下标（f 的下标 1/2）：Times 正体小字，避免直接用 Unicode 下标字符造成空隙 */
    sub {
      font-family: "Times New Roman", Times, serif;
      font-style: normal;
      font-size: 0.72em;
      line-height: 0;
      position: relative;
      top: 0.34em;
      vertical-align: baseline;
    }
    .fraction {
      display: inline-flex;
      flex-direction: column;
      align-items: center;
      vertical-align: middle;
      margin: 0 2px;
      line-height: 1.08;
      font-size: 0.86em;
    }
    .fraction .num { border-bottom: 1.8px solid currentColor; padding: 0 3px 1px; }
    .fraction .den { padding: 1px 3px 0; }
    .sqrt { display: inline-flex; align-items: center; vertical-align: middle; }
    .sqrt::before { content: "√"; font-family: "Times New Roman", serif; font-size: 1.12em; line-height: 1; }
    .sqrt .radicand { border-top: 1.8px solid currentColor; padding: 1px 3px 0 2px; line-height: 1.1; }
    .blank-slot {
      display: inline-block;
      min-width: 96px;
      border-bottom: 2px solid var(--primary);
      text-align: center;
      color: var(--primary);
      font-weight: 700;
      padding: 0 6px;
    }

    /* 右侧：图形与交互控件 */
    .visual-card {
      background: #ffffff;
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 14px 16px;
      box-shadow: 0 4px 18px rgba(15,23,42,0.04);
      /* 不能用 position: sticky：sticky 元素会自建层叠上下文，
         使图区控件被困在该上下文内，无法抬到全屏批注层（z:900）之上。 */
      display: flex;
      flex-direction: column;
      min-height: 0;
    }

    .visual-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 10px;
      flex-wrap: wrap;
    }

    .view-bar {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }

    .view-btn {
      font-size: clamp(12.5px, .85vw, 22px);
      padding: 5px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #f8fafc;
      cursor: pointer;
      font-weight: 600;
      color: #475569;
    }
    .view-btn.active { background: var(--primary); color: #fff; border-color: var(--primary); }

    .status-badge {
      font-size: clamp(12.5px, .85vw, 22px);
      font-weight: 700;
      padding: 4px 11px;
      border-radius: 999px;
      background: #f8fafc;
      border: 1.5px solid var(--border);
      display: none;
    }
    .status-badge.show { display: inline-block; }

    .zoom-ctrls {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      background: #f8fafc;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 2px 4px;
      margin-left: auto;
    }
    .zoom-btn {
      border: none;
      background: transparent;
      color: var(--text);
      font-size: clamp(12.5px, .85vw, 22px);
      font-weight: 700;
      padding: 3px 8px;
      border-radius: 6px;
      cursor: pointer;
    }
    .zoom-btn:hover { background: #e2e8f0; }
    .zoom-label {
      font-size: clamp(12px, .8vw, 22px);
      font-weight: 700;
      color: var(--muted);
      min-width: 40px;
      text-align: center;
      font-variant-numeric: tabular-nums;
    }

    #canvas {
      width: 100%;
      /* 画布随右栏剩余高度伸展：大屏上图形本身吃满整列，避免“图小、白边大” */
      flex: 1 1 auto;
      aspect-ratio: 880 / 600;
      height: auto;
      min-height: 320px;
      display: block;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: #fff;
      cursor: grab;
      touch-action: none;
      user-select: none;
      -webkit-user-select: none;
    }
    #canvas.dragging { cursor: grabbing; }

    /* 全屏画布看图模式（保留顶栏可见以便随时切题或批注） */
    .visual-card.canvas-expanded {
      position: fixed;
      left: 0;
      right: 0;
      top: var(--topbar-h, 52px);
      bottom: 0;
      height: calc(100vh - var(--topbar-h, 52px));
      width: 100vw;
      z-index: 800;
      border-radius: 0;
      padding: 12px 20px;
      display: flex;
      flex-direction: column;
      background: #ffffff;
    }
    .visual-card.canvas-expanded #canvas {
      flex: 1;
      min-height: 0;
      aspect-ratio: auto;
      width: 100%;
      height: 100%;
    }
    .zoom-btn.active {
      background: var(--primary);
      color: #fff;
    }

    .sim-bar {
      margin-top: 12px;
      padding: 12px 14px;
      background: #f8fafc;
      border: 1px solid var(--border);
      border-radius: 10px;
      display: none;
    }
    .sim-bar.show { display: block; }

    .sim-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: clamp(13.5px, .92vw, 26px);
      font-weight: 700;
      margin-bottom: 8px;
    }

    .sim-bar input[type="range"] { width: 100%; height: clamp(8px, .55vw, 12px); accent-color: var(--primary); cursor: pointer; }

    .sim-presets { display: flex; gap: 8px; margin-top: 8px; flex-wrap: wrap; }
    .sim-presets button {
      flex: 1;
      min-width: clamp(90px, 7vw, 190px);
      padding: 6px 10px;
      font-size: clamp(12.5px, .85vw, 22px);
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #fff;
      cursor: pointer;
      font-weight: 600;
    }
    .sim-presets button.active-preset { background: #eff6ff; border-color: var(--primary); color: var(--primary); }

    /* 全屏批注画布 */
    #inkToolbar, #inkBubble { z-index: 950 !important; }
    /* 原版全屏批注画布与浮动批注坞样式 */
    #penLayer {
      position: fixed;
      inset: 0;
      width: 100vw;
      height: 100vh;
      z-index: 900;
      display: none;
      pointer-events: none;
      touch-action: none;
    }
    #penLayer.visible { display: block; }
    #penLayer.enabled { pointer-events: auto; }
    body #inkToolbar, body #inkToolbar.ink-floating, #inkBubble { z-index: 950 !important; }

    /* ===== 批注层（#penLayer z:900）之上仍需可点击的讲评控件 =====
       批注时整页被透明批注画布覆盖，若不抬高层级，老师“边写边翻页/拖滑块/切视图”
       全部会被吞成笔迹。只抬“控件条”，板书文字与图形区保持可批注。 */
    .topbar,
    .ctrl-pill-bar,
    .visual-header,
    .sim-bar {
      position: relative;
      z-index: 940;
    }
    /* 批注坞内置翻页按钮（触摸屏/翻页笔之外的兜底入口） */
    html body #inkToolbar.ink-floating #inkPrevStep,
    html body #inkToolbar.ink-floating #inkNextStep {
      width: 46px;
      height: 46px;
      border-radius: 12px;
      font-size: 15px;
      font-weight: 700;
    }
    html body #inkToolbar.ink-floating #inkPrevStep svg,
    html body #inkToolbar.ink-floating #inkNextStep svg { width: 20px; height: 20px; }

    /* ===== 批注坞“调节”胶囊：批注时也能缩放图形 / 拖参数滑块 / 点临界预设 =====
       不依赖把页面控件抬到批注层之上，全部动作在批注坞内部完成。 */
    html body #inkToolbar.ink-floating #inkQuickBtn {
      width: 46px;
      height: 46px;
      border-radius: 12px;
    }
    html body #inkToolbar.ink-floating #inkQuickBtn.selected { background: #e4eef4; border-color: #7faab6; color: #246873; }
    html body #inkToolbar.ink-floating #inkQuickPanel {
      position: absolute;
      bottom: calc(100% + 12px);
      left: 50%;
      transform: translateX(-50%);
      display: none;
      flex-direction: column;
      gap: 9px;
      padding: 11px 14px;
      border-radius: 14px;
      background: #fff;
      border: 1px solid #c4d0df;
      box-shadow: 0 12px 30px rgba(15, 23, 42, .22);
      width: max-content;
      max-width: min(92vw, 430px);
      z-index: 30;
      color: #22314a;
      font-family: 'Microsoft YaHei', sans-serif;
    }
    html body #inkToolbar.ink-floating #inkQuickPanel.quick-open { display: flex; }
    html body #inkToolbar.ink-floating #inkQuickPanel.flip-down { bottom: auto; top: calc(100% + 12px); }
    #inkQuickPanel .qk-row { display: flex; align-items: center; gap: 8px; }
    #inkQuickPanel .qk-label { font-size: 13px; font-weight: 700; color: #475569; min-width: 46px; }
    #inkQuickPanel .qk-btn {
      width: 34px;
      height: 34px;
      padding: 0;
      border-radius: 9px;
      border: 1px solid #d2dce8;
      background: #f8fafc;
      color: #22314a;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    #inkQuickPanel .qk-btn:hover { background: #eef2f7; }
    #inkQuickPanel .qk-zoom-val { font-size: 13px; font-weight: 700; color: #0f172a; min-width: 46px; text-align: center; font-variant-numeric: tabular-nums; }
    #inkQuickPanel input[type="range"] { flex: 1; min-width: 150px; accent-color: #2563eb; cursor: pointer; }
    #inkQuickPanel .qk-val { font-size: 13px; font-weight: 700; color: #2563eb; min-width: 54px; text-align: right; font-variant-numeric: tabular-nums; }
    #inkQuickPanel .qk-presets { display: flex; gap: 6px; flex-wrap: wrap; }
    #inkQuickPanel .qk-presets:empty { display: none; }
    #inkQuickPanel .qk-chip {
      border: 1px solid #d2dce8;
      background: #fff;
      border-radius: 8px;
      padding: 4px 9px;
      font-size: 12px;
      font-weight: 600;
      color: #40536e;
      cursor: pointer;
    }
    #inkQuickPanel .qk-chip:hover { background: #eef2f7; }
    #inkQuickPanel .qk-chip.active { background: #eff6ff; border-color: #2563eb; color: #2563eb; }

    /* ===== 矮屏（1366×768 一体机/笔记本）紧凑模式：整页一屏放下，无需滚动 ===== */
    @media (max-height: 840px) {
      .page-wrap { padding: 8px 14px 12px; }
      .stem-card { padding: 10px 14px; margin-bottom: 10px; line-height: 1.5; }
      .board-card { min-height: calc(100vh - 196px); padding: 10px 16px 14px; }
      .board-line { font-size: clamp(17px, 1.28vw, 40px); line-height: 1.5; }
      .visual-card { padding: 10px 12px; }
      .stage-grid { gap: 12px; }
      /* 矮屏上批注坞缩小一档，尽量少遮挡板书 */
      html body #inkToolbar.ink-floating { padding: 5px 8px !important; min-height: 50px; gap: 5px; }
      html body #inkToolbar.ink-floating #inkDrag { width: 22px !important; height: 36px !important; }
      html body #inkToolbar.ink-floating [data-ink-tool],
      html body #inkToolbar.ink-floating #inkUndo,
      html body #inkToolbar.ink-floating #inkRedo,
      html body #inkToolbar.ink-floating #inkClear,
      html body #inkToolbar.ink-floating #inkPrevStep,
      html body #inkToolbar.ink-floating #inkNextStep,
      html body #inkToolbar.ink-floating #inkQuickBtn {
        width: 38px !important;
        height: 38px !important;
        min-height: 38px !important;
        border-radius: 10px !important;
      }
      html body #inkToolbar.ink-floating [data-ink-tool="pen"],
      html body #inkToolbar.ink-floating [data-ink-tool="highlight"],
      html body #inkToolbar.ink-floating [data-ink-tool="shape"] { width: 44px !important; }
      html body #inkToolbar.ink-floating .ink-float-head button { width: 26px; height: 26px; }
      html body #inkToolbar.ink-floating [data-ink-tool] > svg:first-child,
      html body #inkToolbar.ink-floating #inkUndo svg,
      html body #inkToolbar.ink-floating #inkRedo svg,
      html body #inkToolbar.ink-floating #inkClear svg { width: 19px !important; height: 19px !important; }
    }
    __ORIG_INK_CSS__

    /* ================= 批注悬浮坞：工具条皮肤与二级菜单布局兜底 =================
       批注库只负责 DOM 装配与笔迹渲染，悬浮坞的 flex 布局、按钮皮肤与
       #inkSubMenu 定位必须由宿主页提供；缺任意一项都会出现“空白圆角条”
       （按钮竖向堆叠后被 max-height:64px 裁掉）或“调色板面板撑爆工具栏”。 */
    html body #inkToolbar.ink-floating {
      font-family: "Times New Roman", "MPE Songti", "SimSun", "Songti SC", serif;
      display: flex;
      flex-direction: row;
      flex-wrap: nowrap;
      align-items: center;
      justify-content: flex-start;
      gap: 6px;
      width: auto !important;
      height: auto !important;
      min-height: 60px;
      max-height: none !important;
      overflow: visible;
      padding: 7px 10px !important;
    }
    html body #inkToolbar.ink-floating .ink-float-head {
      display: flex;
      flex: none;
      align-items: center;
      gap: 6px;
      width: auto;
      padding: 0;
      border: 0;
    }
    html body #inkToolbar.ink-floating #inkDrag { flex: none; color: #64748b; }
    html body #inkToolbar.ink-floating #inkDrag > span:not(.ink-grip) { display: none; }
    html body #inkToolbar.ink-floating #inkDrag .ink-grip { font-size: 18px; line-height: 1; }
    html body #inkToolbar.ink-floating .ink-group,
    html body #inkToolbar.ink-floating .ink-group:first-of-type,
    html body #inkToolbar.ink-floating .ink-group:has([data-ink-tool]) {
      display: flex;
      flex-direction: row;
      flex-wrap: nowrap;
      grid-template-columns: none;
      align-items: center;
      gap: 7px;
      width: auto;
    }
    html body #inkToolbar.ink-floating .ink-divider { display: none; }
    html body #inkToolbar.ink-floating > label,
    html body #inkToolbar.ink-floating #inkMode,
    html body #inkToolbar.ink-floating #inkMore,
    html body #inkToolbar.ink-floating #inkClose { display: none !important; }
    html body #inkToolbar.ink-floating button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex: none;
      padding: 0;
      background: #fff;
      border: 1px solid #d2dce8;
      color: #22314a;
      cursor: pointer;
    }
    html body #inkToolbar.ink-floating button:hover { background: #eef2f7; }
    html body #inkToolbar.ink-floating button.selected { background: #e4eef4; border-color: #7faab6; color: #246873; }
    html body #inkToolbar.ink-floating button svg { width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 2.1; }
    html body #inkToolbar.ink-floating .ink-float-head button { width: 30px; height: 30px; background: #edf2f7; border: 0; border-radius: 8px; }
    html body #inkToolbar.ink-floating .ink-float-head button svg { width: 18px; height: 18px; }
    html body #inkToolbar.ink-floating [data-ink-tool] { position: relative; }
    html body #inkToolbar.ink-floating .ink-tool-color-bar { position: absolute; display: block; }
    html body #inkToolbar.ink-floating .ink-tool-caret { position: absolute; }
    /* 二级胶囊菜单：#inkSubMenu 在 DOM 中是普通 div，缺定位样式会占满整行并撑爆悬浮坞 */
    html body #inkToolbar.ink-floating #inkSubMenu {
      position: absolute;
      bottom: calc(100% + 12px);
      left: var(--dock-arrow-x, 50%);
      transform: translateX(-50%);
      display: none;
      align-items: center;
      gap: 10px;
      padding: 8px 14px;
      border-radius: 999px;
      background: rgba(24, 34, 52, .94);
      border: 1.5px solid rgba(255, 255, 255, .55);
      box-shadow: 0 10px 28px rgba(15, 23, 42, .38);
      width: max-content;
      max-width: min(92vw, 900px);
      color: #fff;
      z-index: 30;
    }
    html body #inkToolbar.ink-floating #inkSubMenu.palette-open { display: flex; }
    html body #inkToolbar.ink-floating #inkSubMenu.flip-down { bottom: auto; top: calc(100% + 12px); }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-shape-presets,
    html body #inkToolbar.ink-floating #inkSubMenu .ink-stroke-presets,
    html body #inkToolbar.ink-floating #inkSubMenu .ink-palette { display: flex; align-items: center; gap: 7px; }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-shape-presets { display: none; }
    html body #inkToolbar.ink-floating #inkSubMenu.shape-mode .ink-shape-presets { display: flex; }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-sub-divider { width: 1px; height: 24px; background: rgba(255, 255, 255, .2); }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-shape-btn,
    html body #inkToolbar.ink-floating #inkSubMenu .ink-stroke-btn {
      width: 40px;
      height: 40px;
      padding: 0;
      border-radius: 11px;
      background: transparent;
      border: 1.5px solid transparent;
      color: rgba(255, 255, 255, .9);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
    }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-shape-btn:hover,
    html body #inkToolbar.ink-floating #inkSubMenu .ink-stroke-btn:hover { background: rgba(255, 255, 255, .14); }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-shape-btn.selected,
    html body #inkToolbar.ink-floating #inkSubMenu .ink-stroke-btn.selected { background: rgba(56, 189, 248, .28); border-color: #7dd3fc; color: #fff; }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-shape-btn svg,
    html body #inkToolbar.ink-floating #inkSubMenu .ink-stroke-btn svg { width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 2.1; }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-swatch { width: 26px; height: 26px; min-height: 26px; padding: 0; border-radius: 50%; border: 2px solid rgba(255, 255, 255, .75); background: var(--swatch); }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-swatch.selected { box-shadow: 0 0 0 2px #7dd3fc; }
    html body #inkToolbar.ink-floating #inkSubMenu #inkCustomColor { width: 26px; height: 26px; padding: 0; border-radius: 50%; border: 2px solid rgba(255, 255, 255, .65); background: transparent; }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-custom-plus {
      width: 26px;
      height: 26px;
      padding: 0;
      border-radius: 50%;
      background: rgba(255, 255, 255, .16);
      border: 1.5px dashed rgba(255, 255, 255, .7);
      color: #fff;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    html body #inkToolbar.ink-floating #inkSubMenu .ink-custom-plus svg { width: 14px; height: 14px; }
  </style>
</head>
<body>
  <div class="topbar">
    <div class="topbar-title">
      <span class="topbar-badge">试题精讲</span>
      <span>20261127作业1 · 第7题(2)② &amp; 第9题</span>
    </div>
    <div class="topbar-right">
      <div class="tabs">
        <button class="tab-btn active" data-tab="q7">第7题(2)②</button>
        <button class="tab-btn" data-tab="q9_1">第9题(1)</button>
        <button class="tab-btn" data-tab="q9_2_1">第9题(2)①</button>
        <button class="tab-btn" data-tab="q9_2_2">第9题(2)②</button>
        <button class="tab-btn" data-tab="q9_3_0">第9题(3)动点</button>
        <button class="tab-btn" data-tab="q9_3_1">第9题(3)①</button>
        <button class="tab-btn" data-tab="q9_3_2">第9题(3)②</button>
      </div>
      <button id="pen" aria-expanded="false">批注</button>
      <button id="fsBtn" title="切换网页全屏">全屏</button>
    </div>
  </div>

  <div class="page-wrap">
    <div class="stem-card" id="stemCard"></div>

    <div class="stage-grid">
      <!-- 左侧：详尽规范红字直排板书 -->
      <div class="board-card" id="boardCard">
        <div class="ctrl-pill-bar" id="ctrlPillBar">
          <div class="step-dots" id="stepDots"></div>
          <div class="ctrl-actions">
            <button class="ctrl-btn" id="prevBtn">上一步</button>
            <button class="ctrl-btn primary" id="nextBtn">下一步 (空格)</button>
            <button class="ctrl-btn" id="allBtn">全部展开</button>
            <button class="ctrl-btn" id="resetBtn">重置</button>
          </div>
        </div>
        <div id="boardHint" class="board-hint">点击此处空白或按空格键逐步呈现详细解答过程</div>
        <div class="board-lines" id="boardLines"></div>
      </div>

      <!-- 右侧：零遮挡高清图解（支持自由缩放与拖拽平移） -->
      <div class="visual-card">
        <div class="visual-header" id="visualHeader">
          <div class="view-bar" id="viewBar"></div>
          <span class="status-badge" id="statusBadge"></span>
          <div class="zoom-ctrls" title="滚轮缩放，左键拖动平移">
            <button class="zoom-btn" id="zoomOutBtn" title="缩小">－</button>
            <span class="zoom-label" id="zoomLabel">100%</span>
            <button class="zoom-btn" id="zoomInBtn" title="放大">＋</button>
            <button class="zoom-btn" id="zoomResetBtn" title="复位视角">复位</button>
            <button class="zoom-btn" id="expandCanvasBtn" title="全屏画布看图">大图</button>
          </div>
        </div>
        <canvas id="canvas" width="880" height="600"></canvas>
        <div class="sim-bar" id="simBar">
          <div class="sim-row">
            <span id="sliderTitle"></span>
            <span id="judgeBadge"></span>
          </div>
          <input type="range" id="paramRange" />
          <div class="sim-presets" id="simPresets"></div>
        </div>
      </div>
    </div>
  </div>

  <!-- 原版全屏批注画布与浮动工具栏 -->
  <canvas id="penLayer" width="1600" height="900" aria-label="课堂批注画布"></canvas>
  <section id="inkToolbar" aria-label="课堂批注工具" hidden>
    <div class="ink-group">
      <button data-ink-tool="pen" title="随速度或触控笔压力变化">钢笔</button>
      <button data-ink-tool="highlight">荧光笔</button>
      <button data-ink-tool="eraser">橡皮擦</button>
    </div>
    <span class="ink-divider"></span>
    <div class="ink-group ink-palette">
      <button type="button" class="ink-swatch" data-ink-color="#d94040" style="--swatch:#d94040" aria-label="红色" title="红色" aria-pressed="false"></button>
      <button type="button" class="ink-swatch" data-ink-color="#384d8f" style="--swatch:#384d8f" aria-label="靛蓝" title="靛蓝" aria-pressed="false"></button>
      <button type="button" class="ink-swatch" data-ink-color="#118575" style="--swatch:#118575" aria-label="绿色" title="绿色" aria-pressed="false"></button>
      <button type="button" class="ink-swatch" data-ink-color="#252b37" style="--swatch:#252b37" aria-label="黑色" title="黑色" aria-pressed="false"></button>
      <button type="button" class="ink-swatch" data-ink-color="#e29a19" style="--swatch:#e29a19" aria-label="橙色" title="橙色" aria-pressed="false"></button>
      <button type="button" class="ink-swatch" data-ink-color="#9652ae" style="--swatch:#9652ae" aria-label="紫色" title="紫色" aria-pressed="false"></button>
      <input type="color" id="inkCustomColor" value="#d94040" aria-label="自选笔迹颜色" title="自选颜色">
    </div>
    <span class="ink-divider"></span>
    <label>粗细<input id="inkSize" type="range" min="2" max="12" step="1" value="5" aria-label="笔迹粗细"><output id="inkSizeValue">5</output></label>
    <div class="ink-group">
      <button id="inkUndo" title="撤销 Ctrl+Z">撤销</button>
      <button id="inkRedo" title="重做 Ctrl+Shift+Z">重做</button>
      <button id="inkClear">清空本页</button>
      <button id="inkClose">完成</button>
    </div>
    <div id="inkMode" aria-live="polite"></div>
  </section>

  <script>
__ANNOTATION_COMPONENTS_JS__
  </script>

  <script>
    const canvas = document.getElementById('canvas');
    const ctx = canvas.getContext('2d');
    /* 场景坐标系：view 逻辑尺寸固定在 880×600 基准附近，s 为“逻辑像素→CSS 像素”倍率，
       画布 backing store 再乘 devicePixelRatio。这样 4K 屏上图形与标注字号一起放大且清晰，
       而所有绘图代码仍按原有 880×600 的坐标习惯书写。 */
    let SCENE = { w: 880, h: 600, s: 1, dpr: 1 };
    const stemCard = document.getElementById('stemCard');
    const boardCard = document.getElementById('boardCard');
    const stepDots = document.getElementById('stepDots');
    const boardHint = document.getElementById('boardHint');
    const boardLines = document.getElementById('boardLines');
    const visualHeader = document.getElementById('visualHeader');
    const viewBar = document.getElementById('viewBar');
    const statusBadge = document.getElementById('statusBadge');
    const zoomLabel = document.getElementById('zoomLabel');
    const simBar = document.getElementById('simBar');
    const sliderTitle = document.getElementById('sliderTitle');
    const judgeBadge = document.getElementById('judgeBadge');
    const paramRange = document.getElementById('paramRange');
    const simPresets = document.getElementById('simPresets');

    let activeTab = 'q7';
    let currentStep = 0;
    let viewMode = 'zoom';
    let sVal = 0.20;
    let bpVal = 1.50;
    let animT = 1.0;
    let animRafId = null;
    let camZoom = 1.0;
    let camPanX = 0;
    let camPanY = 0;
    let isDraggingCanvas = false;
    let activePointerId = null;
    let dragLastX = 0;
    let dragLastY = 0;

    /* 界面图标（内联 SVG，保证任何系统上字形一致） */
    const ICON = {
      pen: '<svg class="lb-ico" viewBox="0 0 24 24"><path d="M4 20l4-1 10-10-3-3L5 16z"/><path d="M14 6l3 3"/></svg>',
      full: '<svg class="lb-ico" viewBox="0 0 24 24"><path d="M9 4H4v5M15 4h5v5M9 20H4v-5M15 20h5v-5"/></svg>',
      unfull: '<svg class="lb-ico" viewBox="0 0 24 24"><path d="M4 9h5V4M20 9h-5V4M4 15h5v5M20 15h-5v5"/></svg>',
      expand: '<svg class="lb-ico" viewBox="0 0 24 24"><path d="M4 10V4h6M20 14v6h-6M4 4l6 6M20 20l-6-6"/></svg>',
      collapse: '<svg class="lb-ico" viewBox="0 0 24 24"><path d="M10 4v6H4M14 20v-6h6M10 10L4 4M14 14l6 6"/></svg>',
      rotate: '<svg class="lb-ico" viewBox="0 0 24 24"><path d="M20 12a8 8 0 1 1-2.4-5.7"/><path d="M20 4v5h-5"/></svg>',
      book: '<svg class="lb-ico" viewBox="0 0 24 24"><path d="M4 5a2 2 0 0 1 2-2h13v18H6a2 2 0 0 1-2-2z"/><path d="M8 3v18"/></svg>',
      zoom: '<svg class="lb-ico" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6"/><path d="M16 16l4 4"/></svg>',
      ball: '<svg class="lb-ico" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><path d="M4 12h16M12 4v16M6.3 6.3l11.4 11.4M17.7 6.3L6.3 17.7"/></svg>',
      palette: '<svg class="lb-ico" viewBox="0 0 24 24"><path d="M12 3a9 9 0 1 0 0 18h1.5a2 2 0 0 0 0-4H13a2 2 0 0 1 0-4h3.5A4.5 4.5 0 0 0 21 8.5C21 5 17 3 12 3z"/></svg>',
      angle: '<svg class="lb-ico" viewBox="0 0 24 24"><path d="M4 20L12 4l8 16z"/><path d="M8.6 13.4h6"/></svg>'
    };

    // 详尽规范的逐行卷面解答步骤（无跳步）
    const DATA = {
      q7: {
        stem: `<span class="stem-tag">第7题(2)②</span>小锟想试试“篮板球”（篮球过最高点后落下撞击篮板<var>BC</var>，反弹后进入球筐，篮筐边缘与篮板之间的距离忽略不计）。已知篮球直径为<span class="math-rm">0.24m</span>，篮筐直径<var>AB</var>为<span class="math-rm">0.44m</span>，小锟在原来投篮位置往前移动距离<var>s</var>米（运动轨迹往右平移<var>s</var>），想要篮球经篮板反弹一次后不碰到篮筐直接进球，求<var>s</var>的取值范围。（前问已知：原轨迹<var>y</var>=-<span class="math-rm">0.4</span>(<var>x</var>-<span class="math-rm">2</span>)²+<span class="math-rm">3.3</span>，篮筐中心(<span class="math-rm">3</span>,<span class="math-rm">2.9</span>)）`,
        views: [
          { id: 'zoom', label: ICON.zoom + ' 篮筐特写(<var>r</var>=0.12m)' },
          { id: 'full', label: ICON.ball + ' 全景轨迹' }
        ],
        slider: {
          min: 0, max: 0.50, step: 0.01, val: () => sVal,
          presets: [
            { v: 0.05, label: '太靠后(0.05m)' },
            { v: 0.20, label: '最佳空心(0.20m)' },
            { v: 0.40, label: '太靠前(0.40m)' }
          ],
          hasPlay: true
        },
        steps: [
          `①由第(1)问知原抛物线为<var>y</var>=-<span class="math-rm">0.4</span>(<var>x</var>-<span class="math-rm">2</span>)²+<span class="math-rm">3.3</span>，往前移动<var>s</var>米（向右平移<var>s</var>个单位），得撞板前球心轨迹<var>f</var><sub>2</sub>：<var>y</var>=-<span class="math-rm">0.4</span>(<var>x</var>-<span class="math-rm">2</span>-<var>s</var>)²+<span class="math-rm">3.3</span>；又∵篮筐中心在(<span class="math-rm">3</span>,<span class="math-rm">2.9</span>)，篮筐直径<var>AB</var>=<span class="math-rm">0.44m</span>（半径<span class="math-rm">0.22m</span>），且右缘<var>B</var>紧贴篮板<var>BC</var>，∴左缘<var>A</var>在<var>x</var>=<span class="math-rm">2.78</span>，篮板<var>BC</var>在直线<var>x</var>=<span class="math-rm">3</span>+<span class="fraction"><span class="num">0.44</span><span class="den">2</span></span>=<span class="math-rm">3.22</span>；`,
          `②∵篮球直径为<span class="math-rm">0.24m</span>（半径<span class="math-rm">0.12m</span>），当球面撞击篮板<var>x</var>=<span class="math-rm">3.22</span>时，球心在篮板左侧<span class="math-rm">0.12m</span>处，∴撞板前后轨迹关于直线<var>x</var>=<span class="math-rm">3.22</span>-<span class="math-rm">0.12</span>=<span class="math-rm">3.1</span>对称；`,
          `③<var>f</var><sub>2</sub>顶点横坐标为<span class="math-rm">2</span>+<var>s</var>，关于<var>x</var>=<span class="math-rm">3.1</span>对称得<var>f</var><sub>1</sub>新顶点横坐标为<span class="math-rm">2</span>×<span class="math-rm">3.1</span>-(<span class="math-rm">2</span>+<var>s</var>)=<span class="math-rm">4.2</span>-<var>s</span>，∴撞板后轨迹<var>f</var><sub>1</sub>：<var>y</var>=-<span class="math-rm">0.4</span>(<span class="math-rm">4.2</span>-<var>x</var>-<var>s</var>)²+<span class="math-rm">3.3</span>；`,
          `④篮筐高度<var>y</var>=<span class="math-rm">2.9</span>，要不碰左右框直接进球，球心需距左缘<var>A</var>、右缘<var>B</var>均大于半径<span class="math-rm">0.12m</span>，即<span class="math-rm">2.78+0.12&lt;</span><var>x</var><span class="math-rm">&lt;3.22-0.12</span>⇒<span class="math-rm">2.9&lt;</span><var>x</var><span class="math-rm">&lt;3.1</span>；令<var>y</var>=<span class="math-rm">2.9</span>代入<var>f</var><sub>1</sub>得(<span class="math-rm">4.2</span>-<var>x</var>-<var>s</var>)²=<span class="math-rm">1</span>，因球向左下方落入（<var>x</var>&lt;<span class="math-rm">4.2</span>-<var>s</span>），取<span class="math-rm">4.2</span>-<var>x</var>-<var>s</var>=<span class="math-rm">1</span>即<var>s</var>=<span class="math-rm">3.2</span>-<var>x</span>，将<var>x</var>=<span class="math-rm">2.9</span>、<span class="math-rm">3.1</span>代入得<var>s</var>=<span class="math-rm">0.3</span>、<span class="math-rm">0.1</span>，故<span class="math-rm">0.1&lt;</span><var>s</var><span class="math-rm">&lt;0.3</span>。`
        ]
      },
      q9_1: {
        stem: `<span class="stem-tag">第9题(1)·问题初探</span>小紫将两个斜边相等的三角板拼接成四边形<var>ABCD</var>，连接<var>BD</var>，证明∠<var>ABD</var>=∠<var>CBD</var>：作<var>DM</var>⊥<var>AB</var>，<var>DN</var>⊥<var>BC</var>，垂足分别为<var>M</var>、<var>N</var>。∵∠<var>DAB</var>=<span class="math-rm">45°+60°=105°</span>，∴∠<var>DAM</var>=<span class="math-rm">75°</span>；∵∠<var>BCD</var>=<span class="math-rm">30°+45°=75°</span>，∴<span class="blank-slot" id="b1">______</span>，又<var>AD</var>=<var>CD</var>，∴△<var>ADM</var>≌△<var>CDN</var><span class="math-rm">(AAS)</span>，∴<span class="blank-slot" id="b2">______</span>，∴<var>BD</var>平分∠<var>ABC</var>，即∠<var>ABD</var>=∠<var>CBD</var>。`,
        views: [],
        steps: [
          `①如图，过点<var>D</var>作<var>DM</var>⊥<var>AB</var>交<var>BA</var>延长线于<var>M</var>，作<var>DN</var>⊥<var>BC</var>交<var>BC</var>延长线于<var>N</var>；`,
          `②∵∠<var>DAB</var>=∠<var>DAC</var>+∠<var>BAC</var>=<span class="math-rm">45°+60°=105°</span>，∴∠<var>DAM</var>=<span class="math-rm">180°-105°=75°</span>；又∠<var>BCD</var>=∠<var>ACD</var>+∠<var>ACB</var>=<span class="math-rm">30°+45°=75°</span>，∴<span style="color:#1d4ed8">∠<var>DAM</var>=∠<var>BCD</var></span>；`,
          `③在△<var>ADM</var>与△<var>CDN</var>中，∠<var>AMD</var>=∠<var>CND</var>=<span class="math-rm">90°</span>，∠<var>DAM</var>=∠<var>BCD</var>，<var>AD</var>=<var>CD</var>，∴△<var>ADM</var>≌△<var>CDN</var><span class="math-rm">(AAS)</span>，∴<span style="color:#1d4ed8"><var>DM</var>=<var>DN</var></span>；又<var>DM</var>⊥<var>AB</var>，<var>DN</var>⊥<var>BC</var>，由角平分线判定定理得<var>BD</var>平分∠<var>ABC</var>，即∠<var>ABD</var>=∠<var>CBD</var>。`
        ]
      },
      q9_2_1: {
        stem: `<span class="stem-tag">第9题(2)①·深入探究</span>如图4，在四边形<var>ABCD</var>中，∠<var>ADC</var>=∠<var>ABC</var>=<span class="math-rm">90°</span>，<var>AD</var>=<var>CD</var>，对角线<var>AC</var>与<var>BD</var>交于点<var>O</var>。图4中存在多对相似三角形，如：△<var>AOB</var>∽△<var>DCO</var>，请按上述格式直接写出图中其余所有的相似三角形。`,
        views: [
          { id: 'g1', label: ICON.palette + ' 高亮第一组(3个)', syncStep: 2 },
          { id: 'g2', label: ICON.palette + ' 高亮第二组(3个)', syncStep: 3 }
        ],
        steps: [
          `①∵∠<var>ADC</var>=<span class="math-rm">90°</span>且<var>AD</var>=<var>CD</var>，∴△<var>ADC</var>为等腰直角三角形，∠<var>DAC</var>=∠<var>DCA</var>=<span class="math-rm">45°</span>；又∠<var>ADC</var>+∠<var>ABC</var>=<span class="math-rm">180°</span>，仿(1)作双垂线可证<var>BD</var>平分∠<var>ABC</var>，∴∠<var>ABD</var>=∠<var>CBD</var>=<span class="math-rm">45°</span>；`,
          `②<b>第一组相似：</b>由∠<var>ABO</var>=∠<var>DCO</var>=<span class="math-rm">45°</span>及对顶角∠2（∠<var>AOB</var>=∠<var>DOC</var>）得△<var>AOB</var>∽△<var>DOC</var>，进而∠1（∠<var>BAO</var>=∠<var>CDO</var>）相等；又∠<var>CBD</var>=∠<var>DCO</var>=<span class="math-rm">45°</span>及公共角∠<var>BDC</var>得△<var>DCB</var>∽△<var>DOC</var>，故<span style="color:#1d4ed8">△<var>AOB</var>∽△<var>DCB</var>∽△<var>DOC</var></span>（对应顶点：<var>A</var>↔<var>D</var>↔<var>D</var>，<var>O</var>↔<var>C</var>↔<var>O</var>，<var>B</var>↔<var>B</var>↔<var>C</var>）；`,
          `③<b>第二组相似：</b>由∠<var>OAD</var>=∠<var>OBC</var>=<span class="math-rm">45°</span>及对顶角∠4得△<var>AOD</var>∽△<var>BOC</var>，进而∠3（∠<var>ADB</var>=∠<var>BCA</var>）相等；又∠<var>OAD</var>=∠<var>ABD</var>=<span class="math-rm">45°</span>及公共角∠<var>ADB</var>得△<var>AOD</var>∽△<var>BAD</var>，故<span style="color:#16a34a">△<var>AOD</var>∽△<var>BOC</var>∽△<var>BAD</var></span>。`
        ]
      },
      q9_2_2: {
        stem: `<span class="stem-tag">第9题(2)②·深入探究</span>在图4中，若<var>AB</var>=<var>m</var>，<var>BC</var>=<var>n</var>，请求出<span class="fraction"><span class="num"><var>OD</var></span><span class="den"><var>OB</var></span></span>的值。`,
        views: [],
        steps: [
          `①如图，过点<var>D</var>作<var>DE</var>∥<var>BC</var>交<var>AC</var>于点<var>E</var>，作<var>DF</var>⊥<var>AC</var>于点<var>F</var>；`,
          `②在<span class="math-rm">Rt</span>△<var>ABC</var>中，∠<var>ABC</var>=<span class="math-rm">90°</span>，<var>AB</var>=<var>m</var>，<var>BC</var>=<var>n</var>，由勾股定理得<var>AC</var>=<span class="sqrt"><span class="radicand"><var>m</var>²+<var>n</var>²</span></span>；∵∠<var>ADC</var>=<span class="math-rm">90°</span>，<var>AD</var>=<var>CD</var>，<var>DF</var>⊥<var>AC</var>，∴<var>DF</var>为等腰<span class="math-rm">Rt</span>△<var>ADC</var>斜边中线，<var>DF</var>=<span class="fraction"><span class="num">1</span><span class="den">2</span></span><var>AC</var>=<span class="fraction"><span class="num"><span class="sqrt"><span class="radicand"><var>m</var>²+<var>n</var>²</span></span></span><span class="den">2</span></span>；`,
          `③∵<var>DE</var>∥<var>BC</var>，∴∠<var>DEF</var>=∠<var>ACB</var>（图中∠1），又∠<var>ABC</var>=∠<var>DFE</var>=<span class="math-rm">90°</span>，∴△<var>ABC</var>∽△<var>DFE</var>，由相似比得<span class="fraction"><span class="num"><var>DE</var></span><span class="den"><var>AC</var></span></span>=<span class="fraction"><span class="num"><var>DF</var></span><span class="den"><var>AB</var></span></span>，又<var>DF</var>=<span class="fraction"><span class="num">1</span><span class="den">2</span></span><var>AC</var>，∴<var>DE</var>=<span class="fraction"><span class="num"><var>AC</var>²</span><span class="den">2<var>AB</var></span></span>=<span class="fraction"><span class="num"><var>m</var>²+<var>n</var>²</span><span class="den">2<var>m</var></span></span>；`,
          `④∵<var>DE</var>∥<var>BC</var>，∴∠<var>DEO</var>=∠<var>BCO</var>，∠<var>EDO</var>=∠<var>CBO</var>，∴△<var>DOE</var>∽△<var>BOC</var>，由相似比得<span class="fraction"><span class="num"><var>OD</var></span><span class="den"><var>OB</var></span></span>=<span class="fraction"><span class="num"><var>DE</var></span><span class="den"><var>BC</var></span></span>=<span class="fraction"><span class="num"><var>m</var>²+<var>n</var>²</span><span class="den">2<var>m</var></span></span>÷<var>n</var>=<span class="fraction"><span class="num"><var>m</var>²+<var>n</var>²</span><span class="den">2<var>mn</var></span></span>。`
        ]
      },
      q9_3_0: {
        stem: `<span class="stem-tag">第9题(3)·动点探索</span>在(2)的四边形<var>ABCD</var>中有<span class="math-rm">3</span><var>OA</var>=<span class="math-rm">4</span><var>OC</var>，<var>P</var>为<var>BC</var>边上一动点，将△<var>ABP</var>沿<var>AP</var>翻折，点<var>B</var>对应点为<var>E</var>，射线<var>PE</var>交<var>AC</var>于点<var>F</var>，其中<var>AC</var>=<span class="math-rm">15</span>，<var>EF</var>=<span class="math-rm">5</span>，求线段<var>BP</var>的长。`,
        views: [
          { id: 'full', label: ICON.angle + ' 全图动点探索' }
        ],
        slider: {
          min: 0.50, max: 8.50, step: 0.05, val: () => bpVal,
          presets: [
            { v: 1.50, label: '情形1(<var>BP</var>=1.5)' },
            { v: 4.00, label: '临界<var>E</var>∈<var>AC</var>(<var>BP</var>=4)' },
            { v: 6.86, label: '情形2(<var>BP</var>=<span class="fraction"><span class="num">48</span><span class="den">7</span></span>)' }
          ],
          hasPlay: false
        },
        steps: [
          `①∵<span class="math-rm">3</span><var>OA</var>=<span class="math-rm">4</span><var>OC</var>，∴<span class="fraction"><span class="num"><var>OA</var></span><span class="den"><var>OC</var></span></span>=<span class="fraction"><span class="num">4</span><span class="den">3</span></span>；由(2)知<var>BD</var>平分∠<var>ABC</var>，由角平分线性质得<span class="fraction"><span class="num"><var>AB</var></span><span class="den"><var>BC</var></span></span>=<span class="fraction"><span class="num"><var>OA</var></span><span class="den"><var>OC</var></span></span>=<span class="fraction"><span class="num">4</span><span class="den">3</span></span>；设<var>AB</var>=<span class="math-rm">4</span><var>k</var>，<var>BC</var>=<span class="math-rm">3</span><var>k</var>，在<span class="math-rm">Rt</span>△<var>ABC</var>中，(<span class="math-rm">4</span><var>k</var>)²+(<span class="math-rm">3</span><var>k</var>)²=<span class="math-rm">15</span>²⇒<var>k</var>=<span class="math-rm">3</span>，∴<var>AB</var>=<span class="math-rm">12</span>，<var>BC</var>=<span class="math-rm">9</span>；`,
          `②拖动右侧动点<var>BP</var>：当<span class="math-rm">0&lt;</span><var>BP</var><span class="math-rm">&lt;4</span>时，点<var>E</var>在<var>AC</var>下方，即<span style="color:#2563eb">点<var>E</var>在线段<var>PF</var>上（<var>PF</var>=<var>PE</var>+<var>EF</var>）</span>；`,
          `③当<var>BP</var>=<span class="math-rm">4</span>时，点<var>E</var>恰好落在<var>AC</var>上（<var>EF</var>=<span class="math-rm">0</span>）；当<span class="math-rm">4&lt;</span><var>BP</var><span class="math-rm">&lt;9</span>时，点<var>E</var>越过<var>AC</var>到上方，即<span style="color:#16a34a">点<var>E</var>在<var>PF</var>延长线上（<var>PF</var>=<var>PE</var>-<var>EF</var>）</span>，故需分两类讨论。`
        ]
      },
      q9_3_1: {
        stem: `<span class="stem-tag">第9题(3)①·情形1精讲</span>已知<var>AB</var>=<span class="math-rm">12</span>，<var>BC</var>=<span class="math-rm">9</span>，<var>AC</var>=<span class="math-rm">15</span>，当点<var>E</var>在线段<var>PF</var>上时，<var>EF</var>=<span class="math-rm">5</span>，求<var>BP</var>的长。`,
        views: [],
        steps: [
          `①设<var>BP</var>=<var>x</var>，则<var>CP</var>=<span class="math-rm">9</span>-<var>x</var>；由翻折性质得<var>AE</var>=<var>AB</var>=<span class="math-rm">12</span>，<var>EP</var>=<var>BP</var>=<var>x</var>，∠<var>AEP</var>=∠<var>ABC</var>=<span class="math-rm">90°</span>；`,
          `②当点<var>E</var>在<var>PF</var>上时，∠<var>AEF</var>=<span class="math-rm">180°</span>-∠<var>AEP</var>=<span class="math-rm">90°</span>，<var>PF</var>=<var>EP</var>+<var>EF</var>=<var>x</var>+<span class="math-rm">5</span>；在<span class="math-rm">Rt</span>△<var>AEF</var>中，<var>AF</var>=<span class="sqrt"><span class="radicand">12²+5²</span></span>=<span class="math-rm">13</span>，∴<var>CF</var>=<var>AC</var>-<var>AF</var>=<span class="math-rm">15-13=2</span>；`,
          `③过点<var>F</var>作<var>FG</var>⊥<var>BC</var>于点<var>G</var>，则∠<var>FGC</var>=∠<var>ABC</var>=<span class="math-rm">90°</span>，又∠<var>FCG</var>=∠<var>ACB</var>，∴△<var>FCG</var>∽△<var>ACB</var>，由相似比得<span class="fraction"><span class="num"><var>FG</var></span><span class="den">12</span></span>=<span class="fraction"><span class="num"><var>CG</var></span><span class="den">9</span></span>=<span class="fraction"><span class="num"><var>CF</var></span><span class="den">15</span></span>=<span class="fraction"><span class="num">2</span><span class="den">15</span></span>，解得<var>FG</var>=<span class="fraction"><span class="num">8</span><span class="den">5</span></span>，<var>CG</var>=<span class="fraction"><span class="num">6</span><span class="den">5</span></span>，∴<var>PG</var>=<var>CP</var>-<var>CG</var>=(<span class="math-rm">9</span>-<var>x</var>)-<span class="fraction"><span class="num">6</span><span class="den">5</span></span>=<span class="fraction"><span class="num">39</span><span class="den">5</span></span>-<var>x</var>；`,
          `④在<span class="math-rm">Rt</span>△<var>PFG</var>中，由勾股定理<var>PG</var>²+<var>FG</var>²=<var>PF</var>²，即(<span class="fraction"><span class="num">39</span><span class="den">5</span></span>-<var>x</var>)²+(<span class="fraction"><span class="num">8</span><span class="den">5</span></span>)²=(<var>x</var>+<span class="math-rm">5</span>)²，展开化简得<span class="fraction"><span class="num">128</span><span class="den">5</span></span><var>x</var>=<span class="fraction"><span class="num">192</span><span class="den">5</span></span>⇒<var>x</var>=<span class="fraction"><span class="num">3</span><span class="den">2</span></span>，即<var>BP</var>=<span class="fraction"><span class="num">3</span><span class="den">2</span></span>。`
        ]
      },
      q9_3_2: {
        stem: `<span class="stem-tag">第9题(3)②·情形2精讲</span>当点<var>E</var>在<var>PF</var>的延长线上（即<var>F</var>在<var>P</var>、<var>E</var>之间）时，<var>EF</var>=<span class="math-rm">5</span>，求<var>BP</var>的长并总结。`,
        views: [
          { id: 'c2', label: ICON.angle + ' 情形2：<var>E</var>在<var>PF</var>延长线上' },
          { id: 'c1', label: ICON.angle + ' 对比情形1：<var>E</var>在<var>PF</var>上' }
        ],
        steps: [
          `①当点<var>E</var>在<var>PF</var>延长线上（<var>F</var>在<var>P</var>、<var>E</var>之间）时，仍有<var>AE</var>=<span class="math-rm">12</span>，<var>EF</var>=<span class="math-rm">5</span>，∠<var>AEF</var>=<span class="math-rm">90°</span>，∴<var>AF</var>=<span class="math-rm">13</span>，<var>CF</var>=<span class="math-rm">2</span>；`,
          `②过点<var>F</var>作<var>FG</var>⊥<var>BC</var>于点<var>G</var>，同理由△<var>FCG</var>∽△<var>ACB</var>得<var>FG</var>=<span class="fraction"><span class="num">8</span><span class="den">5</span></span>，<var>CG</var>=<span class="fraction"><span class="num">6</span><span class="den">5</span></span>，<var>PG</var>=<span class="fraction"><span class="num">39</span><span class="den">5</span></span>-<var>x</var>；`,
          `③此时<var>PF</var>=<var>PE</var>-<var>EF</var>=<var>x</var>-<span class="math-rm">5</span>，在<span class="math-rm">Rt</span>△<var>PFG</var>中由勾股定理得(<span class="fraction"><span class="num">39</span><span class="den">5</span></span>-<var>x</var>)²+(<span class="fraction"><span class="num">8</span><span class="den">5</span></span>)²=(<var>x</var>-<span class="math-rm">5</span>)²，展开化简得<span class="fraction"><span class="num">28</span><span class="den">5</span></span><var>x</var>=<span class="fraction"><span class="num">192</span><span class="den">5</span></span>⇒<var>x</var>=<span class="fraction"><span class="num">48</span><span class="den">7</span></span>，即<var>BP</var>=<span class="fraction"><span class="num">48</span><span class="den">7</span></span>；综上所述，线段<var>BP</var>的长为<span class="fraction"><span class="num">3</span><span class="den">2</span></span>或<span class="fraction"><span class="num">48</span><span class="den">7</span></span>。`
        ]
      }
    };

    function stopQ7Anim() {
      if (animRafId !== null) { cancelAnimationFrame(animRafId); animRafId = null; }
    }

    function startQ7Anim() {
      stopQ7Anim();
      animT = 0;
      let prev = null;
      function tick(ts) {
        if (activeTab !== 'q7') { animRafId = null; return; }
        if (prev === null) prev = ts;
        const dt = (ts - prev) / 1000;
        prev = ts;
        animT += dt * 0.35;
        if (animT >= 1) { animT = 1; drawScene(); animRafId = null; return; }
        drawScene();
        animRafId = requestAnimationFrame(tick);
      }
      animRafId = requestAnimationFrame(tick);
    }

    function setStatusBadge(text, color) {
      if (!text) {
        statusBadge.classList.remove('show');
        return;
      }
      statusBadge.innerHTML = text;
      statusBadge.style.color = color;
      statusBadge.style.borderColor = color;
      statusBadge.classList.add('show');
    }

    function resetCamera() {
      camZoom = 1.0;
      camPanX = 0;
      camPanY = 0;
      if (zoomLabel) zoomLabel.textContent = '100%';
    }

    function applyZoom(factor, pivotX, pivotY) {
      const nextZoom = Math.max(0.5, Math.min(6.0, camZoom * factor));
      if (Math.abs(nextZoom - camZoom) < 1e-4) return;
      const ratio = nextZoom / camZoom;
      const cx = SCENE.w / 2, cy = SCENE.h / 2;
      camPanX = (pivotX - cx) - ((pivotX - cx) - camPanX) * ratio;
      camPanY = (pivotY - cy) - ((pivotY - cy) - camPanY) * ratio;
      camZoom = nextZoom;
      if (zoomLabel) zoomLabel.textContent = Math.round(camZoom * 100) + '%';
      drawScene();
    }

    function loadTab(tabKey) {
      stopQ7Anim();
      resetCamera();
      activeTab = tabKey;
      const d = DATA[tabKey];
      currentStep = 0;

      document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tabKey));
      stemCard.innerHTML = d.stem;
      setStatusBadge('', '');

      visualHeader.style.display = 'flex';
      if (d.views && d.views.length > 0) {
        viewMode = d.views[0].id;
        viewBar.innerHTML = d.views.map(v => `<button class="view-btn ${v.id === viewMode ? 'active' : ''}" data-view="${v.id}">${v.label}</button>`).join('');
        viewBar.querySelectorAll('.view-btn').forEach(btn => {
          btn.addEventListener('click', () => {
            viewMode = btn.dataset.view;
            resetCamera();
            const vObj = d.views.find(x => x.id === viewMode);
            if (vObj && vObj.syncStep && currentStep < vObj.syncStep) {
              currentStep = vObj.syncStep;
            }
            viewBar.querySelectorAll('.view-btn').forEach(b => b.classList.toggle('active', b.dataset.view === viewMode));
            renderSteps();
            drawScene();
          });
        });
      } else {
        viewBar.innerHTML = '';
      }

      if (d.slider) {
        simBar.classList.add('show');
        paramRange.min = d.slider.min;
        paramRange.max = d.slider.max;
        paramRange.step = d.slider.step;
        paramRange.value = d.slider.val();
        simPresets.innerHTML = d.slider.presets.map(p => `<button data-v="${p.v}">${p.label}</button>`).join('') +
          (d.slider.hasPlay ? `<button id="playAnimBtn" style="background:var(--primary);color:#fff;border-color:var(--primary);">▶ 重播投篮</button>` : '');
        simPresets.querySelectorAll('button[data-v]').forEach(b => {
          b.addEventListener('click', () => {
            const v = parseFloat(b.dataset.v);
            if (activeTab === 'q7') { sVal = v; paramRange.value = v; syncSliderUI(); startQ7Anim(); }
            else if (activeTab === 'q9_3_0') { bpVal = v; paramRange.value = v; syncSliderUI(); drawScene(); }
          });
        });
        if (d.slider.hasPlay) {
          document.getElementById('playAnimBtn').addEventListener('click', startQ7Anim);
          animT = 1.0;
        }
        syncSliderUI();
      } else {
        simBar.classList.remove('show');
      }

      renderSteps();
      drawScene();
      if (typeof restoreInk === 'function') restoreInk();
    }

    function syncSliderUI() {
      if (activeTab === 'q7') {
        sliderTitle.innerHTML = `前移距离<var>s</var>=<span style="color:var(--primary)">${sVal.toFixed(2)}</span>m`;
        const entryX = (3.2 - sVal).toFixed(2);
        if (sVal > 0.1 && sVal < 0.3) {
          judgeBadge.innerHTML = `空心入框！(球心<var>x</var>=${entryX}m)`;
          judgeBadge.style.color = 'var(--green)';
        } else {
          judgeBadge.innerHTML = sVal <= 0.1 ? `太靠后：碰右框(<var>x</var>=${entryX}m)` : `太靠前：碰左框(<var>x</var>=${entryX}m)`;
          judgeBadge.style.color = 'var(--red)';
        }
        simPresets.querySelectorAll('button[data-v]').forEach(b => b.classList.toggle('active-preset', Math.abs(parseFloat(b.dataset.v) - sVal) < 0.005));
      } else if (activeTab === 'q9_3_0') {
        sliderTitle.innerHTML = `动点<var>BP</var>=<span style="color:var(--primary)">${bpVal.toFixed(2)}</span>`;
        if (Math.abs(bpVal - 4.0) <= 0.05) {
          judgeBadge.innerHTML = `临界：点<var>E</var>在<var>AC</var>上(<var>EF</var>=0)`;
          judgeBadge.style.color = 'var(--purple)';
        } else if (bpVal < 4.0) {
          judgeBadge.innerHTML = `情形1：点<var>E</var>在线段<var>PF</var>上`;
          judgeBadge.style.color = 'var(--primary)';
        } else {
          judgeBadge.innerHTML = `情形2：点<var>E</var>在<var>PF</var>延长线上`;
          judgeBadge.style.color = 'var(--green)';
        }
        simPresets.querySelectorAll('button[data-v]').forEach(b => b.classList.toggle('active-preset', Math.abs(parseFloat(b.dataset.v) - bpVal) < 0.03));
      }
    }

    /* 板书排版：把“∵ 因为”和“∴ 所以”拆成独立行，学生一眼看清推理链条 */
    function formatBoardLine(html) {
      let out = String(html);
      // 每个“∴”另起一行（行首的 ∴ 不动）
      out = out.replace(/([^\n>])∴/g, '$1<br>∴');
      // 分句后的“又”属于新的“因为”，也另起一行
      out = out.replace(/；又/g, '；<br>又').replace(/，又/g, '，<br>又');
      // 分句后的“∵”另起一行
      out = out.replace(/；∵/g, '；<br>∵').replace(/，∵/g, '，<br>∵');
      return out;
    }

    function renderSteps() {
      const steps = DATA[activeTab].steps;
      stepDots.innerHTML = `<span>${ICON.book} 讲解进度</span>` + steps.map((_, idx) => {
        const sNum = idx + 1;
        const cls = sNum === currentStep ? 'active' : (sNum < currentStep ? 'done' : '');
        return `<button class="step-dot ${cls}" data-step="${sNum}">${sNum}</button>`;
      }).join('');
      stepDots.querySelectorAll('.step-dot').forEach(btn => {
        btn.addEventListener('click', (e) => {
          e.stopPropagation();
          currentStep = parseInt(btn.dataset.step, 10);
          renderSteps();
          drawScene();
        });
      });

      boardHint.style.display = currentStep === 0 ? 'block' : 'none';
      boardLines.innerHTML = steps.slice(0, currentStep).map(html => `<div class="board-line">${formatBoardLine(html)}</div>`).join('');

      if (activeTab === 'q9_1') {
        const b1 = document.getElementById('b1');
        const b2 = document.getElementById('b2');
        if (b1) b1.textContent = currentStep >= 2 ? '∠DAM=∠BCD' : '______';
        if (b2) b2.textContent = currentStep >= 3 ? 'DM=DN' : '______';
      }
    }

    function advanceStep(delta) {
      const total = DATA[activeTab].steps.length;
      const next = Math.max(0, Math.min(total, currentStep + delta));
      if (next !== currentStep) {
        currentStep = next;
        renderSteps();
        drawScene();
      }
    }

    boardCard.addEventListener('click', (e) => {
      if (e.target.closest('button')) return;
      advanceStep(1);
    });
    document.getElementById('prevBtn').addEventListener('click', (e) => { e.stopPropagation(); advanceStep(-1); });
    document.getElementById('nextBtn').addEventListener('click', (e) => { e.stopPropagation(); advanceStep(1); });
    document.getElementById('allBtn').addEventListener('click', (e) => {
      e.stopPropagation();
      currentStep = DATA[activeTab].steps.length;
      renderSteps();
      drawScene();
    });
    document.getElementById('resetBtn').addEventListener('click', (e) => {
      e.stopPropagation();
      currentStep = 0;
      renderSteps();
      drawScene();
    });

    window.addEventListener('keydown', (e) => {
      const tag = (e.target && e.target.tagName) || '';
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(tag)) return;
      if (e.code === 'Space' || e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'PageDown') {
        e.preventDefault();
        advanceStep(1);
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp' || e.key === 'PageUp') {
        e.preventDefault();
        advanceStep(-1);
      }
    });

    paramRange.addEventListener('input', (e) => {
      const v = parseFloat(e.target.value);
      if (activeTab === 'q7') sVal = v;
      else if (activeTab === 'q9_3_0') bpVal = v;
      syncSliderUI();
      drawScene();
    });

    document.querySelectorAll('.tab-btn').forEach(btn => btn.addEventListener('click', () => loadTab(btn.dataset.tab)));

    /* 画布内字号随画布逻辑尺寸等比放大，避免“图变大、标注相对变小” */
    function F(px) {
      const k = Math.max(1, Math.min(SCENE.h / 600, SCENE.w / 880, 1.7));
      return Math.round(px * k);
    }

    // ==================== 零遮挡 1:1 等比例绘图工具（支持自由缩放与拖拽平移） ====================
    function makeVP(xMin, xMax, yMin, yMax, pad = 36) {
      const w = SCENE.w - pad * 2, h = SCENE.h - pad * 2;
      const baseScale = Math.min(w / (xMax - xMin), h / (yMax - yMin));
      const scale = baseScale * camZoom;
      const cx = SCENE.w / 2, cy = SCENE.h / 2;
      const midX = (xMin + xMax) / 2, midY = (yMin + yMax) / 2;
      const ox = cx + camPanX - midX * scale;
      const oy = cy + camPanY + midY * scale;
      return { scale, toPx: (x, y) => [ox + x * scale, oy - y * scale] };
    }

    /* 画布混排：中文宋体正体、字母变量 Times 斜体、数字/运算符 Times 正体 */
    const CANVAS_SERIF = '"Times New Roman", "MPE Songti", "SimSun", "Songti SC", serif';
    function fontOf(px, italic, weight) {
      return `${weight || 'bold'}${italic ? ' italic' : ' '} ${px || 15}px ${CANVAS_SERIF}`;
    }
    /* 按 run 绘制混排文本（halo 为白描边宽度，先统一描边再填充） */
    function drawRuns(runs, x, y, align = 'left', halo = 0) {
      const widths = [], fonts = [];
      let total = 0;
      runs.forEach(([t, o = {}]) => {
        const f = fontOf(o.px, o.italic, o.weight);
        fonts.push(f); ctx.font = f;
        const w = ctx.measureText(t).width;
        widths.push(w); total += w;
      });
      const startX = align === 'center' ? x - total / 2 : (align === 'right' ? x - total : x);
      ctx.textAlign = 'left';
      if (halo) {
        let sx = startX;
        ctx.strokeStyle = 'rgba(255,255,255,0.95)'; ctx.lineWidth = halo;
        runs.forEach(([t], i) => { if (t) { ctx.font = fonts[i]; ctx.strokeText(t, sx, y); } sx += widths[i]; });
      }
      let sx = startX;
      runs.forEach(([t], i) => { if (t) { ctx.font = fonts[i]; ctx.fillText(t, sx, y); } sx += widths[i]; });
      return total;
    }

    function drawAngleArc(vp, v, p1, p2, label, color, radius = 30) {
      const kk = F(100) / 100;
      radius = radius * kk;
      const [vx, vy] = vp.toPx(v[0], v[1]);
      const [x1, y1] = vp.toPx(p1[0], p1[1]);
      const [x2, y2] = vp.toPx(p2[0], p2[1]);
      let a1 = Math.atan2(y1 - vy, x1 - vx), a2 = Math.atan2(y2 - vy, x2 - vx);
      let diff = a2 - a1;
      while (diff <= -Math.PI) diff += Math.PI * 2;
      while (diff > Math.PI) diff -= Math.PI * 2;
      const ccw = diff < 0;

      ctx.save();
      ctx.beginPath(); ctx.moveTo(vx, vy); ctx.arc(vx, vy, radius, a1, a2, ccw); ctx.closePath();
      ctx.fillStyle = color + '22'; ctx.fill();
      ctx.beginPath(); ctx.arc(vx, vy, radius, a1, a2, ccw);
      ctx.strokeStyle = color; ctx.lineWidth = 2.2; ctx.stroke();
      if (label) {
        const mid = a1 + diff / 2, lr = radius + 16 * kk;
        ctx.fillStyle = color; ctx.font = fontOf(F(14));
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(label, vx + Math.cos(mid) * lr, vy + Math.sin(mid) * lr);
      }
      ctx.restore();
    }

    function drawPt(vp, p, label, dx = 0, dy = -14, color = '#0f172a', r = 4.5) {
      const kk = F(100) / 100;
      r *= kk; dx *= kk; dy *= kk;
      const [px, py] = vp.toPx(p[0], p[1]);
      ctx.save(); ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(px, py, r, 0, Math.PI * 2); ctx.fill();
      if (label) {
        /* 顶点字母用 Times 斜体，随后的坐标数字用正体（如 A(2.78)） */
        const m = String(label).match(/^([A-Za-z]+)(.*)$/);
        const runs = m
          ? [[m[1], { px: F(17), italic: true }], [m[2], { px: F(17) }]]
          : [[String(label), { px: F(17), italic: true }]];
        ctx.textBaseline = 'middle';
        drawRuns(runs, px + dx, py + dy, 'center', 4.2 * kk);
      }
      ctx.restore();
    }

    function drawPoly(vp, pts, stroke = '#0f172a', width = 2.5, fill = null, dash = []) {
      ctx.save(); ctx.beginPath();
      pts.forEach((p, i) => {
        const [px, py] = vp.toPx(p[0], p[1]);
        if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      });
      ctx.closePath();
      if (fill) { ctx.fillStyle = fill; ctx.fill(); }
      if (stroke) { ctx.setLineDash(dash); ctx.strokeStyle = stroke; ctx.lineWidth = width; ctx.stroke(); }
      ctx.restore();
    }

    function drawSeg(vp, p1, p2, color = '#0f172a', width = 2.4, dash = []) {
      const [x1, y1] = vp.toPx(p1[0], p1[1]), [x2, y2] = vp.toPx(p2[0], p2[1]);
      ctx.save(); ctx.setLineDash(dash); ctx.strokeStyle = color; ctx.lineWidth = width;
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); ctx.restore();
    }

    function renderQ7() {
      const isZoom = viewMode === 'zoom';
      const xMin = isZoom ? 2.52 : -0.25, xMax = isZoom ? 3.58 : 4.05;
      const yMin = isZoom ? 2.50 : -0.10, yMax = isZoom ? 3.46 : 3.74;
      const vp = makeVP(xMin, xMax, yMin, yMax, 44);

      ctx.save();
      ctx.strokeStyle = '#f1f5f9'; ctx.fillStyle = '#94a3b8'; ctx.font = fontOf(F(13), false, 'normal');
      const step = isZoom ? 0.1 : 0.5;
      for (let x = Math.ceil(xMin / step) * step; x <= xMax + 1e-6; x += step) {
        const [px, py0] = vp.toPx(x, yMin), [, py1] = vp.toPx(x, yMax);
        ctx.beginPath(); ctx.moveTo(px, py0); ctx.lineTo(px, py1); ctx.stroke();
        ctx.textAlign = 'center'; ctx.fillText(x.toFixed(1), px, py0 + 16);
      }
      for (let y = Math.ceil(yMin / step) * step; y <= yMax + 1e-6; y += step) {
        const [px0, py] = vp.toPx(xMin, y), [px1] = vp.toPx(xMax, y);
        ctx.beginPath(); ctx.moveTo(px0, py); ctx.lineTo(px1, py); ctx.stroke();
        ctx.textAlign = 'right'; ctx.fillText(y.toFixed(1), px0 - 6, py + 4);
      }
      ctx.restore();

      const R = 0.12, HIT_X = 3.1;
      const f2 = x => -0.4 * Math.pow(x - 2 - sVal, 2) + 3.3;
      const f1 = x => -0.4 * Math.pow(4.2 - x - sVal, 2) + 3.3;

      drawSeg(vp, [3.22, isZoom ? 2.62 : 2.7], [3.22, isZoom ? 3.42 : 3.65], '#0f172a', isZoom ? 6 : 4.5);
      const [bx, byTop] = vp.toPx(3.22, isZoom ? 3.42 : 3.65);
      ctx.save(); ctx.fillStyle = '#0f172a'; ctx.textBaseline = 'alphabetic';
      drawRuns([['篮板', { px: F(14) }], ['BC', { px: F(14), italic: true }], ['(3.22)', { px: F(14) }]],
        bx + 10, byTop + 14, 'left');
      ctx.restore();

      drawSeg(vp, [2.78, 2.9], [3.22, 2.9], '#dc2626', isZoom ? 5 : 3.5);
      drawPt(vp, [2.78, 2.9], 'A(2.78)', -38, 4, '#dc2626', 4.5);
      drawPt(vp, [3.22, 2.9], 'B(3.22)', 38, 4, '#dc2626', 4.5);

      if (currentStep >= 2) {
        drawSeg(vp, [HIT_X, yMin], [HIT_X, yMax - 0.08], '#7c3aed', 2, [6, 4]);
        const [hx, hy] = vp.toPx(HIT_X, yMax - 0.1);
        ctx.save(); ctx.fillStyle = '#7c3aed'; ctx.textBaseline = 'alphabetic';
        drawRuns([['对称轴', { px: F(14) }], ['x', { px: F(14), italic: true }], ['=3.1', { px: F(14) }]],
          hx - 8, hy + 10, 'right');
        ctx.restore();
      }

      if (isZoom && currentStep >= 2) {
        const hitY = f2(HIT_X);
        const [hx, hy] = vp.toPx(HIT_X, hitY), rp = R * vp.scale;
        ctx.save();
        ctx.fillStyle = 'rgba(124,58,237,0.14)'; ctx.strokeStyle = '#7c3aed'; ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.arc(hx, hy, rp, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(hx, hy); ctx.lineTo(hx + rp, hy); ctx.stroke();
        ctx.restore();
      }

      if (currentStep >= 1) {
        ctx.save(); ctx.strokeStyle = '#2563eb'; ctx.lineWidth = 3; ctx.beginPath();
        const x0 = isZoom ? 2.52 : sVal;
        for (let x = x0; x <= HIT_X; x += 0.02) {
          const [px, py] = vp.toPx(x, f2(x));
          if (x === x0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke(); ctx.restore();
      }

      if (currentStep >= 3) {
        ctx.save(); ctx.setLineDash([5, 4]); ctx.strokeStyle = '#93c5fd'; ctx.lineWidth = 2.2; ctx.beginPath();
        for (let x = HIT_X; x <= 3.55; x += 0.02) {
          const [px, py] = vp.toPx(x, f2(x));
          if (x === HIT_X) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke(); ctx.setLineDash([]);
        if (!isZoom) {
          /* 幽灵轨迹必须标注图例，避免学生误读成“球穿过篮板” */
          const [sx, sy] = vp.toPx(-0.18, 3.60);
          const [ex] = vp.toPx(0.40, 3.60);
          ctx.save();
          ctx.setLineDash([5, 4]); ctx.strokeStyle = '#93c5fd'; ctx.lineWidth = 2.2;
          ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(ex, sy); ctx.stroke();
          ctx.setLineDash([]);
          ctx.fillStyle = '#3b82f6'; ctx.textBaseline = 'middle';
          drawRuns([['撞板前轨迹延长线（示意）', { px: F(13) }]], ex + 8, sy, 'left');
          ctx.restore();
        }
        ctx.strokeStyle = '#ea580c'; ctx.lineWidth = 3; ctx.beginPath();
        const xEnd = isZoom ? 2.52 : (4.2 - sVal - Math.sqrt(4.25));
        for (let x = HIT_X; x >= xEnd; x -= 0.02) {
          const [px, py] = vp.toPx(x, f1(x));
          if (x === HIT_X) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke(); ctx.restore();
      }

      if (currentStep >= 4) {
        drawSeg(vp, [2.9, 2.9], [3.1, 2.9], '#16a34a', 6.5);
        if (isZoom) {
          [2.9, 3.1].forEach((lx, idx) => {
            const kk = F(100) / 100;
            const [cx, cy] = vp.toPx(lx, 2.9), rp = R * vp.scale;
            ctx.save(); ctx.setLineDash([4, 3]); ctx.strokeStyle = '#16a34a'; ctx.fillStyle = 'rgba(22,163,74,0.1)';
            ctx.beginPath(); ctx.arc(cx, cy, rp, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
            ctx.setLineDash([]); ctx.fillStyle = '#16a34a'; ctx.font = fontOf(F(13)); ctx.textAlign = 'center';
            /* 两侧标签统一放在圆下方，避免与球心“r=0.12”标注相撞 */
            ctx.fillText(idx === 0 ? '左极限2.9' : '右极限3.1', cx + (idx === 0 ? -7 : 7) * kk, cy + rp + 18 * kk);
            ctx.restore();
          });
        }
      }

      if (!isZoom && currentStep >= 1) {
        const pts = [];
        for (let i = 0; i <= 100; i++) { const x = sVal + (HIT_X - sVal) * (i / 100); pts.push([x, f2(x)]); }
        if (currentStep >= 3) {
          const xEnd = 4.2 - sVal - Math.sqrt(4.25);
          for (let i = 1; i <= 100; i++) { const x = HIT_X + (xEnd - HIT_X) * (i / 100); pts.push([x, f1(x)]); }
        }
        const cur = pts[Math.min(pts.length - 1, Math.floor(animT * (pts.length - 1)))];
        const [cx, cy] = vp.toPx(cur[0], cur[1]), rp = R * vp.scale;
        ctx.save(); ctx.fillStyle = '#fb923c'; ctx.strokeStyle = '#9a3412'; ctx.lineWidth = 1.8;
        ctx.beginPath(); ctx.arc(cx, cy, rp, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#dc2626'; ctx.beginPath(); ctx.arc(cx, cy, 3, 0, Math.PI * 2); ctx.fill(); ctx.restore();
      }

      if (isZoom && currentStep >= 2) {
        /* 半径标注放到最后绘制并加白描边，避免被“撞板前轨迹延长线”虚线压住 */
        const hitY = f2(HIT_X);
        const [hx, hy] = vp.toPx(HIT_X, hitY), rp = R * vp.scale;
        const kk = F(100) / 100;
        ctx.save();
        const lx = hx + rp * 0.55, ly = hy - rp * 0.62;
        ctx.textBaseline = 'middle'; ctx.fillStyle = '#7c3aed';
        drawRuns([['r', { px: F(13), italic: true }], ['=0.12', { px: F(13) }]], lx, ly, 'center', 4.5 * kk);
        ctx.restore();
      }
    }

    function renderQ9_1() {
      const vp = makeVP(-1.4, 5.0, -2.8, 3.0, 32);
      const deg = d => d * Math.PI / 180;
      const AC = 4, AD = AC * Math.sin(deg(30)) / Math.sin(deg(105));
      const A = [0, 0], C = [AC, 0], D = [AD * Math.cos(deg(45)), AD * Math.sin(deg(45))];
      const AB = AC * Math.sin(deg(45)) / Math.sin(deg(75));
      const B = [AB * Math.cos(deg(-60)), AB * Math.sin(deg(-60))];
      const proj = (P, P1, P2) => {
        const vx = P2[0] - P1[0], vy = P2[1] - P1[1];
        const t = ((P[0] - P1[0]) * vx + (P[1] - P1[1]) * vy) / (vx * vx + vy * vy);
        return [P1[0] + t * vx, P1[1] + t * vy];
      };
      const M = proj(D, A, B), N = proj(D, B, C);

      if (currentStep >= 3) {
        drawPoly(vp, [A, D, M], null, 0, 'rgba(220,38,38,0.12)');
        drawPoly(vp, [C, D, N], null, 0, 'rgba(22,163,74,0.14)');
      }
      drawPoly(vp, [A, B, C, D], '#0f172a', 2.6, 'rgba(37,99,235,0.03)');
      drawSeg(vp, A, C, '#64748b', 1.6, [4, 3]);
      drawSeg(vp, B, D, '#0f172a', 2.4);

      if (currentStep >= 1) {
        drawSeg(vp, A, M, '#7c3aed', 2, [5, 4]);
        drawSeg(vp, C, N, '#7c3aed', 2, [5, 4]);
        drawSeg(vp, D, M, '#dc2626', 2.4, [5, 3]);
        drawSeg(vp, D, N, '#dc2626', 2.4, [5, 3]);
        drawPt(vp, M, 'M', -18, 4, '#dc2626', 4); drawPt(vp, N, 'N', 18, 4, '#dc2626', 4);
      }
      if (currentStep >= 2) {
        drawAngleArc(vp, A, M, D, '75°', '#dc2626', 24);
        drawAngleArc(vp, C, D, N, '75°', '#dc2626', 24);
      }

      drawPt(vp, A, 'A', -18, 0); drawPt(vp, B, 'B', 0, 18); drawPt(vp, C, 'C', 18, 0); drawPt(vp, D, 'D', 0, -16);
    }

    function renderQ9_2_1() {
      const vp = makeVP(-0.8, 5.8, -3.0, 3.1, 32);
      const A = [0, 0], C = [5, 0], D = [2.5, 2.5], B = [1.8, -2.4];
      const tO = (0 - B[1]) / (D[1] - B[1]);
      const O = [B[0] + tO * (D[0] - B[0]), 0];

      if (currentStep >= 2 && viewMode === 'g1') {
        drawPoly(vp, [A, O, B], null, 0, 'rgba(37,99,235,0.14)');
        drawPoly(vp, [D, C, O], null, 0, 'rgba(234,88,12,0.16)');
        drawPoly(vp, [D, C, B], '#7c3aed', 2.2, 'rgba(124,58,237,0.06)', [5, 3]);
      }
      if (currentStep >= 3 && viewMode === 'g2') {
        drawPoly(vp, [A, O, D], null, 0, 'rgba(22,163,74,0.16)');
        drawPoly(vp, [B, O, C], null, 0, 'rgba(2,132,199,0.16)');
        drawPoly(vp, [B, A, D], '#dc2626', 2.2, 'rgba(220,38,38,0.06)', [5, 3]);
      }

      drawPoly(vp, [A, B, C, D], '#0f172a', 2.6);
      drawSeg(vp, A, C, '#0f172a', 2.2); drawSeg(vp, B, D, '#0f172a', 2.2);

      if (currentStep >= 1) {
        drawAngleArc(vp, A, C, D, '45°', '#dc2626', 32);
        drawAngleArc(vp, C, D, A, '45°', '#dc2626', 32);
      }
      if (currentStep >= 1) {
        drawAngleArc(vp, B, D, A, '45°', '#dc2626', 28);
        drawAngleArc(vp, B, C, D, '45°', '#dc2626', 36);
      }
      if (currentStep >= 2 && viewMode === 'g1') {
        drawAngleArc(vp, A, B, C, '1', '#2563eb', 30);
        drawAngleArc(vp, D, B, C, '1', '#2563eb', 30);
        drawAngleArc(vp, O, A, B, '2', '#16a34a', 22);
        drawAngleArc(vp, O, D, C, '2', '#16a34a', 22);
      }
      if (currentStep >= 3 && viewMode === 'g2') {
        drawAngleArc(vp, D, A, B, '3', '#ea580c', 32);
        drawAngleArc(vp, C, B, A, '3', '#ea580c', 32);
        drawAngleArc(vp, O, D, A, '4', '#7c3aed', 22);
        drawAngleArc(vp, O, B, C, '4', '#7c3aed', 22);
      }

      drawPt(vp, A, 'A', -18, 0); drawPt(vp, B, 'B', 0, 18); drawPt(vp, C, 'C', 18, 0); drawPt(vp, D, 'D', 0, -16);
      drawPt(vp, O, 'O', -12, -16, '#dc2626', 4.5);
    }

    function renderQ9_2_2() {
      const vp = makeVP(-0.8, 5.8, -3.0, 3.1, 32);
      const A = [0, 0], C = [5, 0], D = [2.5, 2.5], B = [3.2, -2.4];
      const tO = (0 - B[1]) / (D[1] - B[1]);
      const O = [B[0] + tO * (D[0] - B[0]), 0];
      const F = [2.5, 0], E = [0.625, 0];

      if (currentStep >= 3) drawPoly(vp, [D, F, E], null, 0, 'rgba(37,99,235,0.12)');
      if (currentStep >= 4) {
        drawPoly(vp, [D, O, E], null, 0, 'rgba(234,88,12,0.16)');
        drawPoly(vp, [B, O, C], null, 0, 'rgba(22,163,74,0.14)');
      }

      drawPoly(vp, [A, B, C, D], '#0f172a', 2.6);
      drawSeg(vp, A, C, '#0f172a', 2.2); drawSeg(vp, B, D, '#0f172a', 2.2);

      if (currentStep >= 1) {
        drawSeg(vp, D, E, '#2563eb', 2.6, [5, 3]);
        drawSeg(vp, D, F, '#dc2626', 2.4, [5, 3]);
        drawPt(vp, E, 'E', -8, 18, '#2563eb'); drawPt(vp, F, 'F', 10, 18, '#dc2626');
      }
      if (currentStep >= 3) {
        drawAngleArc(vp, E, F, D, '1', '#2563eb', 26);
        drawAngleArc(vp, C, A, B, '1', '#2563eb', 30);
      }

      drawPt(vp, A, 'A', -18, 0); drawPt(vp, B, 'B', 0, 18); drawPt(vp, C, 'C', 18, 0); drawPt(vp, D, 'D', 0, -16);
      drawPt(vp, O, 'O', -10, -16);
    }

    function renderQ9_3_common(bp, showFG) {
      // 固定使用完整零裁切基准视口，细节查看由滚轮缩放与拖拽平移自由控制
      const vp = makeVP(-1.5, 16.5, -8.5, 8.8, 32);
      const A = [0, 0], C = [15, 0], D = [7.5, 7.5], B = [9.6, -7.2];
      const P = [9.6 + 0.6 * bp, -7.2 + 0.8 * bp];
      const vx = P[0] - A[0], vy = P[1] - A[1], len2 = vx * vx + vy * vy;
      const projT = ((B[0] - A[0]) * vx + (B[1] - A[1]) * vy) / len2;
      const H = [A[0] + projT * vx, A[1] + projT * vy];
      const E = [2 * H[0] - B[0], 2 * H[1] - B[1]];
      const dy = E[1] - P[1], tF = Math.abs(dy) < 1e-6 ? 1 : (-P[1] / dy);
      const F = [P[0] + tF * (E[0] - P[0]), 0];
      const tG = (F[0] - B[0]) * 0.6 + (F[1] - B[1]) * 0.8;
      const G = [B[0] + tG * 0.6, B[1] + tG * 0.8];

      const efLen = Math.hypot(F[0] - E[0], F[1] - E[1]);
      const isCase1 = bp < 3.99, isCrit = Math.abs(bp - 4.0) <= 0.05;
      const col = isCrit ? '#7c3aed' : (isCase1 ? '#2563eb' : '#16a34a');

      drawPoly(vp, [A, B, C, D], '#0f172a', 2.5);
      drawSeg(vp, A, C, '#0f172a', 2.2);
      drawPoly(vp, [A, E, P], col, 2.4, isCase1 ? 'rgba(37,99,235,0.11)' : 'rgba(22,163,74,0.13)');
      drawSeg(vp, P, F, '#ea580c', 2.6);
      if (!isCase1 && !isCrit) drawSeg(vp, F, E, '#ea580c', 2.6, [4, 3]);

      if (showFG) {
        drawSeg(vp, F, G, '#dc2626', 2.2, [4, 3]);
        drawPoly(vp, [P, F, G], '#ea580c', 2, 'rgba(234,88,12,0.14)');
        drawPt(vp, G, 'G', 16, 8, '#dc2626', 4.5);
      }

      drawPt(vp, A, 'A', -18, 0);
      drawPt(vp, D, 'D', 0, -16);
      drawPt(vp, B, 'B', -14, 14);
      drawPt(vp, C, 'C', 18, 0);
      drawPt(vp, P, 'P', 16, 12, col, 5);
      drawPt(vp, E, 'E', isCase1 ? -14 : 16, -14, col, 5);
      drawPt(vp, F, 'F', -14, -14, '#ea580c', 5);

      const tag = isCrit
        ? '临界：<var>E</var>在<var>AC</var>上(<var>EF</var>=0)'
        : (isCase1
          ? `情形1：<var>E</var>在<var>PF</var>上(<var>EF</var>=${efLen.toFixed(2)})`
          : `情形2：<var>E</var>在<var>PF</var>延长线上(<var>EF</var>=${efLen.toFixed(2)})`);
      setStatusBadge(tag, col);
    }

    function drawScene() {
      try {
        /* 每次重绘重置变换：backing store = CSS 尺寸 × DPR，逻辑坐标 = CSS 尺寸 ÷ SCENE.s */
        const k = SCENE.s * SCENE.dpr;
        ctx.setTransform(k, 0, 0, k, 0, 0);
        ctx.clearRect(0, 0, SCENE.w, SCENE.h);
        if (activeTab === 'q7') { setStatusBadge('', ''); renderQ7(); }
        else if (activeTab === 'q9_1') { setStatusBadge('', ''); renderQ9_1(); }
        else if (activeTab === 'q9_2_1') { setStatusBadge('', ''); renderQ9_2_1(); }
        else if (activeTab === 'q9_2_2') { setStatusBadge('', ''); renderQ9_2_2(); }
        else if (activeTab === 'q9_3_0') renderQ9_3_common(bpVal, false);
        else if (activeTab === 'q9_3_1') renderQ9_3_common(1.5, currentStep >= 3);
        else if (activeTab === 'q9_3_2') renderQ9_3_common(viewMode === 'c1' ? 1.5 : 48 / 7, currentStep >= 1);
      } catch (err) {
        console.error('drawScene error:', err);
      }
    }

    // ==================== 画布原生缩放与拖拽平移事件 ====================
    document.getElementById('zoomInBtn').addEventListener('click', () => applyZoom(1.25, SCENE.w / 2, SCENE.h / 2));
    document.getElementById('zoomOutBtn').addEventListener('click', () => applyZoom(0.8, SCENE.w / 2, SCENE.h / 2));
    document.getElementById('zoomResetBtn').addEventListener('click', () => { resetCamera(); drawScene(); });

    canvas.addEventListener('wheel', (e) => {
      e.preventDefault();
      const rect = canvas.getBoundingClientRect();
      const px = (e.clientX - rect.left) / SCENE.s;
      const py = (e.clientY - rect.top) / SCENE.s;
      const factor = e.deltaY < 0 ? 1.12 : (1 / 1.12);
      applyZoom(factor, px, py);
    }, { passive: false });

    canvas.addEventListener('pointerdown', (e) => {
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      if (typeof penOn !== 'undefined' && penOn && inkSettings.tool !== 'cursor') return;
      e.preventDefault();
      isDraggingCanvas = true;
      activePointerId = e.pointerId;
      dragLastX = e.clientX;
      dragLastY = e.clientY;
      canvas.classList.add('dragging');
      try { canvas.setPointerCapture(e.pointerId); } catch (_) {}
    });

    window.addEventListener('pointermove', (e) => {
      if (!isDraggingCanvas || e.pointerId !== activePointerId) return;
      e.preventDefault();
      camPanX += (e.clientX - dragLastX) / SCENE.s;
      camPanY += (e.clientY - dragLastY) / SCENE.s;
      dragLastX = e.clientX;
      dragLastY = e.clientY;
      drawScene();
    }, { passive: false });

    function endCanvasDrag(e) {
      if (!isDraggingCanvas || e.pointerId !== activePointerId) return;
      isDraggingCanvas = false;
      activePointerId = null;
      canvas.classList.remove('dragging');
      try {
        if (canvas.hasPointerCapture(e.pointerId)) canvas.releasePointerCapture(e.pointerId);
      } catch (_) {}
    }
    window.addEventListener('pointerup', endCanvasDrag);
    window.addEventListener('pointercancel', endCanvasDrag);

    // ==================== 网页全屏与“全屏画布看图”沉浸模式 ====================
    const fsBtn = document.getElementById('fsBtn');
    const visualCard = document.querySelector('.visual-card');
    const expandCanvasBtn = document.getElementById('expandCanvasBtn');
    let isCanvasExpanded = false;

    function syncFullscreenUI() {
      const isFs = Boolean(document.fullscreenElement || document.webkitFullscreenElement);
      fsBtn.classList.toggle('fs-active', isFs);
      fsBtn.innerHTML = isFs ? ICON.unfull + ' 退出全屏' : ICON.full + ' 全屏';
    }

    fsBtn.addEventListener('click', () => {
      const docEl = document.documentElement;
      const isFs = Boolean(document.fullscreenElement || document.webkitFullscreenElement);
      if (!isFs) {
        if (docEl.requestFullscreen) docEl.requestFullscreen().catch(() => {});
        else if (docEl.webkitRequestFullscreen) docEl.webkitRequestFullscreen();
      } else {
        if (document.exitFullscreen) document.exitFullscreen().catch(() => {});
        else if (document.webkitExitFullscreen) document.webkitExitFullscreen();
      }
    });
    document.addEventListener('fullscreenchange', () => { syncFullscreenUI(); syncCanvasResolution(); });
    document.addEventListener('webkitfullscreenchange', () => { syncFullscreenUI(); syncCanvasResolution(); });

    function syncCanvasResolution() {
      const rect = canvas.getBoundingClientRect();
      const cssW = Math.max(1, Math.round(rect.width || 880));
      const cssH = Math.max(1, Math.round(rect.height || 600));
      const dpr = Math.max(1, Math.min(window.devicePixelRatio || 1, 3));
      /* 逻辑宽度基准 880：主视图下 s = cssW/880，逻辑坐标系仍是 880×600；
         4K 大屏上 s 变大，图形与标注字号一并放大；小屏下限 0.85 防止过度放大。 */
      const s = Math.max(0.85, Math.min(cssW / 880, 2.6));
      SCENE = { w: cssW / s, h: cssH / s, s, dpr };
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
      resetCamera();
      drawScene();
    }

    /* 顶栏实测高度写入 --topbar-h：窄屏/中等宽度顶栏换行时，“全屏画布”不会压住顶栏 */
    function syncTopbarHeight() {
      const tb = document.querySelector('.topbar');
      if (tb) document.documentElement.style.setProperty('--topbar-h', tb.offsetHeight + 'px');
    }
    let resizeRaf = 0;

    function setCanvasExpanded(expanded) {
      isCanvasExpanded = expanded;
      visualCard.classList.toggle('canvas-expanded', isCanvasExpanded);
      expandCanvasBtn.classList.toggle('active', isCanvasExpanded);
      expandCanvasBtn.innerHTML = isCanvasExpanded ? ICON.collapse + ' 退出大图' : ICON.expand + ' 大图';
      requestAnimationFrame(() => syncCanvasResolution());
    }

    expandCanvasBtn.addEventListener('click', () => setCanvasExpanded(!isCanvasExpanded));
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && isCanvasExpanded) setCanvasExpanded(false);
    });

    // ==================== 全屏黑板批注控制器（必须在 loadTab 之前声明，杜绝 TDZ） ====================
    // ==================== 原版完整黑板批注引擎（1:1 移植自 shell_suffix.html） ====================
    const $q = sel => document.querySelector(sel);
    let penOn = false, drawing = false;
    const INK_STAGE_W = 1600, INK_STAGE_H = 900, INK_DPR = Math.min(window.devicePixelRatio || 1, 2);
    const penCanvas = document.getElementById('penLayer');
    const penCtx = penCanvas.getContext('2d', { desynchronized: true });
    const inkBase = document.createElement('canvas'), inkStroke = document.createElement('canvas');
    penCanvas.width = inkBase.width = inkStroke.width = INK_STAGE_W * INK_DPR;
    penCanvas.height = inkBase.height = inkStroke.height = INK_STAGE_H * INK_DPR;
    const baseCtx = inkBase.getContext('2d'), strokeCtx = inkStroke.getContext('2d');
    [penCtx, baseCtx, strokeCtx].forEach(c => {
      if (c) { c.imageSmoothingEnabled = true; c.imageSmoothingQuality = 'high'; }
    });
    const inkSettings = { color: '#d94040', size: 5.5, tool: 'pen', dashed: false, shapeType: 'axes' };
    const inkPages = new Map();
    let activeStroke = null, activePointer = null, inkFrame = 0;
    let selectedAxesIdx = -1, activeAxesDrag = null, hoveredAxesHandleId = null;

    function inkPage() {
      if (!inkPages.has(activeTab)) inkPages.set(activeTab, { strokes: [], undo: [], redo: [] });
      return inkPages.get(activeTab);
    }
    function cloneInkStrokes(arr) {
      return window.InkAnnotationLayer?.cloneStrokes ? window.InkAnnotationLayer.cloneStrokes(arr) : arr.slice();
    }
    function inkSnapshot() {
      const p = inkPage();
      p.undo.push(cloneInkStrokes(p.strokes));
      if (p.undo.length > 100) p.undo.shift();
      p.redo = [];
    }
    function inkPoint(e) {
      const r = penCanvas.getBoundingClientRect();
      const x = (e.clientX - r.left) * INK_STAGE_W / Math.max(1, r.width);
      const y = (e.clientY - r.top) * INK_STAGE_H / Math.max(1, r.height);
      const tool = activeStroke?.tool || inkSettings.tool;
      const size = activeStroke?.size || inkSettings.size;
      const width = tool === 'eraser' ? size * 5.2 : tool === 'highlight' ? size * 4.2 : size;
      return { x, y, w: width };
    }
    function paintInk(target, stroke, isPreview) {
      window.InkAnnotationLayer?.paintStrokeOnContext(target, stroke, inkStroke, strokeCtx, INK_DPR, isPreview);
    }
    function redrawInk() {
      penCtx.clearRect(0, 0, penCanvas.width, penCanvas.height);
      penCtx.drawImage(inkBase, 0, 0);
      if (activeStroke) { paintInk(penCtx, activeStroke, true); return; }
      const strokes = inkPage().strokes;
      if (penOn && inkSettings.tool !== 'cursor' && inkSettings.tool !== 'eraser' &&
          selectedAxesIdx >= 0 && selectedAxesIdx < strokes.length &&
          strokes[selectedAxesIdx]?.tool === 'shape' &&
          (strokes[selectedAxesIdx]?.shapeType || 'axes') === 'axes' &&
          window.InkAnnotationLayer?.drawAxesHandles) {
        window.InkAnnotationLayer.drawAxesHandles(
          penCtx, strokes[selectedAxesIdx], INK_DPR,
          activeAxesDrag ? activeAxesDrag.handleId : hoveredAxesHandleId
        );
      }
    }
    function rebuildInk() {
      baseCtx.clearRect(0, 0, penCanvas.width, penCanvas.height);
      inkPage().strokes.forEach(s => paintInk(baseCtx, s));
      redrawInk();
      updateInkTools();
    }
    function restoreInk() {
      if (activePointer !== null && penCanvas.hasPointerCapture?.(activePointer)) {
        try { penCanvas.releasePointerCapture(activePointer); } catch (_) {}
      }
      activeStroke = null; activeAxesDrag = null; selectedAxesIdx = -1; activePointer = null; drawing = false;
      rebuildInk();
    }
    function clearPen() {
      if (!inkPage().strokes.length) return;
      inkSnapshot(); inkPage().strokes = []; selectedAxesIdx = -1; rebuildInk();
    }
    function inkUndo() {
      const p = inkPage(); if (!p.undo.length) return;
      p.redo.push(cloneInkStrokes(p.strokes)); p.strokes = p.undo.pop();
      selectedAxesIdx = p.strokes.findLastIndex(s => s && s.tool === 'shape' && (s.shapeType || 'axes') === 'axes');
      rebuildInk();
    }
    function inkRedo() {
      const p = inkPage(); if (!p.redo.length) return;
      p.undo.push(cloneInkStrokes(p.strokes)); p.strokes = p.redo.pop();
      selectedAxesIdx = p.strokes.findLastIndex(s => s && s.tool === 'shape' && (s.shapeType || 'axes') === 'axes');
      rebuildInk();
    }
    function updateInkTools() {
      document.querySelectorAll('[data-ink-color]').forEach(b => {
        const active = b.dataset.inkColor === inkSettings.color;
        b.classList.toggle('selected', active);
        b.setAttribute('aria-pressed', String(active));
      });
      document.querySelectorAll('[data-ink-tool]').forEach(b => {
        const active = b.dataset.inkTool === inkSettings.tool;
        b.classList.toggle('selected', active);
        b.setAttribute('aria-pressed', String(active));
      });
      const sizeEl = $q('#inkSize'), sizeValEl = $q('#inkSizeValue'), customEl = $q('#inkCustomColor');
      if (sizeEl) sizeEl.value = inkSettings.size;
      if (sizeValEl) sizeValEl.textContent = inkSettings.size;
      if (customEl) customEl.value = inkSettings.color;
      const undoEl = $q('#inkUndo'), redoEl = $q('#inkRedo'), modeEl = $q('#inkMode');
      if (undoEl) undoEl.disabled = !inkPage().undo.length;
      if (redoEl) redoEl.disabled = !inkPage().redo.length;
      if (modeEl) modeEl.textContent = { pen: '钢笔 · 轻重变化', marker: '签字笔 · 均匀线条', highlight: '荧光笔 · 半透明', eraser: '橡皮擦 · 局部擦除' }[inkSettings.tool] || '';
      const cursorSize = inkSettings.tool === 'eraser' ? Math.round(inkSettings.size * 3.6) : inkSettings.tool === 'highlight' ? Math.round(inkSettings.size * 2.2) : Math.max(3, Math.round(inkSettings.size * 0.95));
      const cursor = `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"><circle cx="24" cy="24" r="${cursorSize}" fill="${inkSettings.tool === 'eraser' ? 'white' : inkSettings.color}" fill-opacity=".3" stroke="${inkSettings.tool === 'eraser' ? '#4d5870' : inkSettings.color}" stroke-width="1.5"/></svg>`;
      penCanvas.style.cursor = `url("data:image/svg+xml,${encodeURIComponent(cursor)}") 24 24, crosshair`;
    }
    function setPenMode(enabled) {
      penOn = enabled;
      penCanvas.classList.toggle('visible', penOn);
      penCanvas.classList.toggle('enabled', penOn && inkSettings.tool !== 'cursor');
      $q('#inkToolbar').hidden = !penOn;
      $q('#pen').classList.toggle('pen-active', penOn);
      $q('#pen').innerHTML = ICON.pen + (penOn ? ' 退出批注' : ' 批注');
      $q('#pen').setAttribute('aria-expanded', String(penOn));
      updateInkTools();
      redrawInk();
    }

    $q('#pen').onclick = () => setPenMode(!penOn);
    $q('#inkClose').onclick = () => setPenMode(false);
    $q('#inkUndo').onclick = inkUndo;
    $q('#inkRedo').onclick = inkRedo;
    $q('#inkClear').onclick = clearPen;
    $q('#inkSize').oninput = e => { inkSettings.size = +e.target.value; updateInkTools(); };
    $q('#inkCustomColor').oninput = e => { inkSettings.color = e.target.value; updateInkTools(); };
    $q('#inkToolbar').addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.inkColor) {
        inkSettings.color = b.dataset.inkColor;
        if (inkSettings.tool === 'eraser') inkSettings.tool = 'pen';
        updateInkTools();
      }
      if (b.dataset.inkTool) {
        inkSettings.tool = b.dataset.inkTool;
        if (inkSettings.tool === 'shape' && inkSettings.shapeType === 'axes' && selectedAxesIdx === -1) {
          selectedAxesIdx = inkPage().strokes.findLastIndex(s => s && s.tool === 'shape' && (s.shapeType || 'axes') === 'axes');
        }
        updateInkTools();
        redrawInk();
      }
      if (b.dataset.inkShape && b.dataset.inkShape === 'axes' && selectedAxesIdx === -1) {
        selectedAxesIdx = inkPage().strokes.findLastIndex(s => s && s.tool === 'shape' && (s.shapeType || 'axes') === 'axes');
        redrawInk();
      }
    });

    penCanvas.onpointerdown = e => {
      if (!penOn || drawing || e.button !== 0 || inkSettings.tool === 'cursor') return;
      e.preventDefault();
      const p0 = inkPoint(e);
      const strokes = inkPage().strokes;
      if (inkSettings.tool !== 'eraser' && window.InkAnnotationLayer?.hitTestAxesHandle) {
        const hit = window.InkAnnotationLayer.hitTestAxesHandle(strokes, p0, selectedAxesIdx, 18);
        if (hit && (hit.strokeIndex === selectedAxesIdx || (inkSettings.tool === 'shape' && inkSettings.shapeType === 'axes'))) {
          inkSnapshot();
          selectedAxesIdx = hit.strokeIndex;
          drawing = true; activePointer = e.pointerId;
          activeAxesDrag = {
            strokeIndex: hit.strokeIndex,
            handleId: hit.handle.id,
            startBounds: { ...window.InkAnnotationLayer.getAxesBounds(hit.stroke) },
            startPt: p0
          };
          try { penCanvas.setPointerCapture(e.pointerId); } catch (_) {}
          rebuildInk();
          return;
        }
        if (inkSettings.tool === 'shape' && inkSettings.shapeType === 'axes' && window.InkAnnotationLayer?.hitTestAxesStroke) {
          const hitAxisIdx = window.InkAnnotationLayer.hitTestAxesStroke(strokes, p0, 12);
          if (hitAxisIdx >= 0 && hitAxisIdx !== selectedAxesIdx) { selectedAxesIdx = hitAxisIdx; redrawInk(); return; }
        }
      }
      if (inkSettings.tool !== 'shape' || inkSettings.shapeType !== 'axes') selectedAxesIdx = -1;
      drawing = true; activePointer = e.pointerId;
      activeStroke = { ...inkSettings, points: [p0], drawnIdx: 0 };
      try { penCanvas.setPointerCapture(e.pointerId); } catch (_) {}
      if ((activeStroke.tool === 'pen' || activeStroke.tool === 'marker') && !activeStroke.dashed) {
        penCtx.save(); penCtx.setTransform(INK_DPR, 0, 0, INK_DPR, 0, 0);
        penCtx.globalAlpha = 1; penCtx.globalCompositeOperation = 'source-over';
        penCtx.fillStyle = activeStroke.color; penCtx.beginPath(); penCtx.arc(p0.x, p0.y, p0.w / 2, 0, Math.PI * 2); penCtx.fill(); penCtx.restore();
      } else {
        redrawInk();
      }
    };

    penCanvas.onpointermove = e => {
      if (!drawing || e.pointerId !== activePointer) {
        if (penOn && inkSettings.tool !== 'cursor' && inkSettings.tool !== 'eraser' && selectedAxesIdx >= 0 && window.InkAnnotationLayer?.hitTestAxesHandle) {
          const pHover = inkPoint(e);
          const hit = window.InkAnnotationLayer.hitTestAxesHandle(inkPage().strokes, pHover, selectedAxesIdx, 18);
          const nextHover = (hit && hit.strokeIndex === selectedAxesIdx) ? hit.handle.id : null;
          if (nextHover !== hoveredAxesHandleId) { hoveredAxesHandleId = nextHover; redrawInk(); }
        }
        return;
      }
      e.preventDefault();
      if (activeAxesDrag) {
        const p = inkPoint(e);
        const targetStroke = inkPage().strokes[activeAxesDrag.strokeIndex];
        if (targetStroke && window.InkAnnotationLayer?.applyAxesHandleDrag) {
          window.InkAnnotationLayer.applyAxesHandleDrag(targetStroke, activeAxesDrag.handleId, p, activeAxesDrag.startBounds, activeAxesDrag.startPt);
          if (!inkFrame) inkFrame = requestAnimationFrame(() => { inkFrame = 0; rebuildInk(); });
        }
        return;
      }
      const samples = e.getCoalescedEvents?.();
      let added = false;
      for (const sample of samples?.length ? samples : [e]) {
        const last = activeStroke.points.at(-1), p = inkPoint(sample, last);
        if (Math.hypot(p.x - last.x, p.y - last.y) > 0.12) { activeStroke.points.push(p); added = true; }
      }
      if (!added) return;
      if ((activeStroke.tool === 'pen' || activeStroke.tool === 'marker') && !activeStroke.dashed) {
        const pts = activeStroke.points, w = pts[0].w || activeStroke.size;
        penCtx.save(); penCtx.setTransform(INK_DPR, 0, 0, INK_DPR, 0, 0);
        penCtx.globalAlpha = 1; penCtx.globalCompositeOperation = 'source-over';
        penCtx.strokeStyle = activeStroke.color; penCtx.lineCap = 'round'; penCtx.lineJoin = 'round'; penCtx.lineWidth = w; penCtx.setLineDash([]);
        let idx = Math.max(1, activeStroke.drawnIdx || 1);
        while (idx < pts.length) {
          penCtx.beginPath();
          if (idx === 1) {
            const m0x = (pts[0].x + pts[1].x) / 2, m0y = (pts[0].y + pts[1].y) / 2;
            penCtx.moveTo(pts[0].x, pts[0].y); penCtx.lineTo(m0x, m0y);
          } else {
            const pPrev = pts[idx - 1], pCurr = pts[idx], pPrev2 = pts[idx - 2];
            const m1x = (pPrev2.x + pPrev.x) / 2, m1y = (pPrev2.y + pPrev.y) / 2;
            const m2x = (pPrev.x + pCurr.x) / 2, m2y = (pPrev.y + pCurr.y) / 2;
            penCtx.moveTo(m1x, m1y); penCtx.quadraticCurveTo(pPrev.x, pPrev.y, m2x, m2y);
          }
          penCtx.stroke();
          idx++;
        }
        activeStroke.drawnIdx = pts.length;
        penCtx.restore();
      } else {
        if (!inkFrame) inkFrame = requestAnimationFrame(() => { inkFrame = 0; redrawInk(); });
      }
    };

    function finishInk(e, cancelled = false) {
      if (!drawing || e.pointerId !== activePointer) return;
      if (activeAxesDrag) {
        activeAxesDrag = null; drawing = false; activePointer = null;
        try { if (penCanvas.hasPointerCapture(e.pointerId)) penCanvas.releasePointerCapture(e.pointerId); } catch (_) {}
        rebuildInk();
        return;
      }
      if (!cancelled) {
        activeStroke.points.push(inkPoint(e, activeStroke.points.at(-1)));
        if (activeStroke.tool === 'shape' && window.InkAnnotationLayer?.normalizeShapePoints) {
          activeStroke.points = window.InkAnnotationLayer.normalizeShapePoints(activeStroke);
        }
        inkSnapshot(); inkPage().strokes.push(activeStroke); paintInk(baseCtx, activeStroke, false);
        if (activeStroke.tool === 'shape' && (activeStroke.shapeType || 'axes') === 'axes') {
          selectedAxesIdx = inkPage().strokes.length - 1;
        }
      }
      activeStroke = null; drawing = false; activePointer = null;
      try { if (penCanvas.hasPointerCapture(e.pointerId)) penCanvas.releasePointerCapture(e.pointerId); } catch (_) {}
      redrawInk(); updateInkTools();
    }
    penCanvas.onpointerup = e => finishInk(e);
    penCanvas.onpointercancel = e => finishInk(e, true);
    penCanvas.onlostpointercapture = e => { if (drawing) finishInk(e, true); };

    // 原版 Goodnotes 浮动批注坞 + 折叠迷你悬浮球 + 二级子菜单
    function initFloatingInk() {
      const toolbar = $q('#inkToolbar');
      /* 演示用 injectStyles 已在构建时裁掉；工具条外观由本页 CSS + ink_floating.css 提供 */
      window.InkAnnotationLayer.upgradeToolbarDOM(toolbar);
      /* 本页统一使用“紧凑横排工具条 + 二级胶囊菜单”皮肤：
         去掉库内附带的 ink-simple 竖排小轨道类，避免两套皮肤互相抢宽度/高度。 */
      toolbar.classList.remove('ink-simple');
      const more = $q('#inkMore');
      const bubble = document.createElement('button');
      bubble.id = 'inkBubble'; bubble.type = 'button'; bubble.hidden = true;
      bubble.title = '展开批注窗；可拖动';
      bubble.setAttribute('aria-label', '展开批注工具');
      bubble.innerHTML = window.InkAnnotationLayer.ACTION_ICONS.bubble;
      document.body.append(bubble);

      /* 批注时整页被批注画布覆盖，翻页按钮若只留在页面里会被吞成笔迹；
         这里在批注坞内置“上一步/下一步”，触摸屏上一只手就能边写边翻页。 */
      const undoGroup = $q('#inkUndo')?.parentElement;
      if (undoGroup && !$q('#inkPrevStep')) {
        const makeStepBtn = (id, label, path) => {
          const b = document.createElement('button');
          b.type = 'button';
          b.id = id;
          b.title = label;
          b.setAttribute('aria-label', label);
          b.innerHTML = `<svg viewBox="0 0 24 24"><path d="${path}"/></svg>`;
          return b;
        };
        const stepPrev = makeStepBtn('inkPrevStep', '上一步（← 键）', 'M15 6l-6 6 6 6');
        const stepNext = makeStepBtn('inkNextStep', '下一步（→ 键）', 'M9 6l6 6-6 6');
        stepPrev.addEventListener('click', (e) => { e.stopPropagation(); advanceStep(-1); });
        stepNext.addEventListener('click', (e) => { e.stopPropagation(); advanceStep(1); });
        undoGroup.insertBefore(stepNext, undoGroup.firstChild);
        undoGroup.insertBefore(stepPrev, undoGroup.firstChild);
      }

      /* ===== “调节”胶囊：批注时不必退出批注，就能缩放图形、拖参数滑块、点临界预设 =====
         全部控件都在批注坞内部（层级 950），不依赖页面控件层叠。 */
      const quickBtn = document.createElement('button');
      quickBtn.type = 'button';
      quickBtn.id = 'inkQuickBtn';
      quickBtn.title = '缩放与参数调节';
      quickBtn.setAttribute('aria-label', '缩放与参数调节');
      quickBtn.setAttribute('aria-expanded', 'false');
      quickBtn.innerHTML = '<svg viewBox="0 0 24 24"><path d="M4 7h9M17 7h3M4 12h3M11 12h9M4 17h11M19 17h1"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="17" r="2"/></svg>';

      const quickPanel = document.createElement('div');
      quickPanel.id = 'inkQuickPanel';
      quickPanel.setAttribute('role', 'group');
      quickPanel.setAttribute('aria-label', '缩放与参数调节');
      quickPanel.innerHTML =
        '<div class="qk-row">' +
          '<span class="qk-label">缩放</span>' +
          '<button type="button" class="qk-btn" data-qk="out" title="缩小">－</button>' +
          '<span class="qk-zoom-val" data-qk="zv">100%</span>' +
          '<button type="button" class="qk-btn" data-qk="in" title="放大">＋</button>' +
          '<button type="button" class="qk-btn" data-qk="reset" title="复位视角">' + ICON.rotate + '</button>' +
        '</div>' +
        '<div class="qk-row" data-qk="paramrow">' +
          '<span class="qk-label" data-qk="plabel">参数</span>' +
          '<input type="range" data-qk="range" aria-label="参数滑块">' +
          '<span class="qk-val" data-qk="pval"></span>' +
        '</div>' +
        '<div class="qk-presets" data-qk="presets"></div>';
      const qkUndoGroup = $q('#inkUndo')?.parentElement || undoGroup;
      if (qkUndoGroup) qkUndoGroup.insertBefore(quickBtn, $q('#inkUndo') || null);
      toolbar.appendChild(quickPanel);

      const qkRange = quickPanel.querySelector('[data-qk="range"]');
      const qkVal = quickPanel.querySelector('[data-qk="pval"]');
      const qkLabel = quickPanel.querySelector('[data-qk="plabel"]');
      const qkZoomVal = quickPanel.querySelector('[data-qk="zv"]');
      const qkParamRow = quickPanel.querySelector('[data-qk="paramrow"]');
      const qkPresets = quickPanel.querySelector('[data-qk="presets"]');
      const mainRange = $q('#paramRange');
      const zoomText = () => $q('#zoomLabel').textContent;

      const syncQuick = () => {
        const d = DATA[activeTab];
        const hasSlider = Boolean(d && d.slider);
        qkParamRow.style.display = hasSlider ? 'flex' : 'none';
        qkLabel.textContent = activeTab === 'q7' ? '前移s' : '动点BP';
        if (hasSlider) {
          qkRange.min = mainRange.min;
          qkRange.max = mainRange.max;
          qkRange.step = mainRange.step;
          qkRange.value = mainRange.value;
          qkVal.textContent = (+mainRange.value).toFixed(2);
          qkPresets.innerHTML = '';
          document.querySelectorAll('#simPresets button[data-v]').forEach(src => {
            const chip = document.createElement('button');
            chip.type = 'button';
            chip.className = 'qk-chip' + (src.classList.contains('active-preset') ? ' active' : '');
            chip.innerHTML = src.innerHTML;      /* 保留 <var> 斜体与叠置分式 */
            chip.title = src.textContent;
            chip.addEventListener('click', () => {
              src.click();
              setTimeout(syncQuick, 0);
            });
            qkPresets.appendChild(chip);
          });
        }
        qkZoomVal.textContent = zoomText();
      };

      quickBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const open = quickPanel.classList.toggle('quick-open');
        quickBtn.classList.toggle('selected', open);
        quickBtn.setAttribute('aria-expanded', String(open));
        if (open) {
          $q('#inkSubMenu')?.classList.remove('palette-open');
          quickPanel.classList.toggle('flip-down', toolbar.getBoundingClientRect().top < 150);
          syncQuick();
        }
      });

      quickPanel.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-qk]');
        if (!btn) return;
        e.stopPropagation();
        const act = btn.dataset.qk;
        if (act === 'in') $q('#zoomInBtn').click();
        else if (act === 'out') $q('#zoomOutBtn').click();
        else if (act === 'reset') $q('#zoomResetBtn').click();
        qkZoomVal.textContent = zoomText();
      });

      qkRange.addEventListener('input', () => {
        if (!mainRange) return;
        mainRange.value = qkRange.value;
        mainRange.dispatchEvent(new Event('input', { bubbles: true }));
        qkVal.textContent = (+qkRange.value).toFixed(2);
        qkPresets.querySelectorAll('.qk-chip').forEach((chip, idx) => {
          const src = document.querySelectorAll('#simPresets button[data-v]')[idx];
          chip.classList.toggle('active', Boolean(src && src.classList.contains('active-preset')));
        });
      });

      /* 页面上的缩放/滑块被别的方式改动时，保持胶囊内显示同步 */
      mainRange?.addEventListener('input', () => {
        if (!quickPanel.classList.contains('quick-open') || !qkParamRow || qkParamRow.style.display === 'none') return;
        qkRange.value = mainRange.value;
        qkVal.textContent = (+mainRange.value).toFixed(2);
      });
      new MutationObserver(() => { qkZoomVal.textContent = zoomText(); })
        .observe($q('#zoomLabel'), { childList: true, characterData: true, subtree: true });
      document.querySelectorAll('.tab-btn').forEach(b => b.addEventListener('click', () => {
        if (quickPanel.classList.contains('quick-open')) setTimeout(syncQuick, 0);
      }));

      let folded = false, moved = false, drag = null;
      const bottomLimit = () => window.innerHeight - 16;
      const clamp = (v, min, max) => Math.max(min, Math.min(Math.max(min, max), v));
      const setPosition = (node, x, y) => {
        const r = node.getBoundingClientRect();
        const cx = clamp(x, 8, window.innerWidth - r.width - 8);
        const cy = clamp(y, 8, bottomLimit() - r.height - 8);
        node.style.left = cx + 'px'; node.style.top = cy + 'px';
        if (node === toolbar) document.getElementById('inkSubMenu')?.classList.toggle('flip-down', cy < 105);
      };
      const sync = () => {
        toolbar.hidden = !penOn || folded;
        bubble.hidden = !penOn || !folded;
        const node = folded ? bubble : toolbar;
        if (penOn) {
          const r = node.getBoundingClientRect();
          setPosition(node, parseFloat(node.style.left) || Math.round((window.innerWidth - r.width) / 2), parseFloat(node.style.top) || (bottomLimit() - r.height - 12));
        }
        bubble.style.setProperty('--active-ink', inkSettings.color);
        toolbar.style.setProperty('--active-ink', inkSettings.color);
      };
      const fold = () => {
        const r = toolbar.getBoundingClientRect();
        folded = true; bubble.style.left = (r.right - 52) + 'px'; bubble.style.top = r.top + 'px'; sync();
      };
      const unfold = () => {
        const r = bubble.getBoundingClientRect();
        folded = false;
        if (more) { more.textContent = '设置'; more.setAttribute('aria-expanded', 'false'); }
        toolbar.hidden = false;
        setPosition(toolbar, r.right - toolbar.getBoundingClientRect().width, r.top);
        sync();
      };
      $q('#inkFold').onclick = fold;
      $q('#inkExit').onclick = () => setPenMode(false);
      if (more) {
        /* 兼容旧入口：设置按钮改为开关“二级胶囊菜单”（形状/粗细/配色），不再切换皮肤 */
        more.onclick = () => {
          const sub = document.getElementById('inkSubMenu');
          if (!sub) return;
          const open = sub.classList.toggle('palette-open');
          more.setAttribute('aria-expanded', String(open));
          window.InkAnnotationLayer.syncSubMenuDock?.();
        };
      }
      const originalSetPenMode = setPenMode;
      setPenMode = enabled => {
        if (enabled && !penOn) {
          folded = false;
          if (inkSettings.tool === 'cursor') inkSettings.tool = 'pen';
        }
        originalSetPenMode(enabled);
        if (enabled && inkSettings.tool === 'cursor') penCanvas.classList.remove('enabled');
        sync();
      };
      $q('#inkClose').textContent = '完成批注';
      $q('#inkDrag').setAttribute('tabindex', '0');
      $q('#inkDrag').addEventListener('keydown', e => {
        const delta = { ArrowLeft: [-20, 0], ArrowRight: [20, 0], ArrowUp: [0, -20], ArrowDown: [0, 20] }[e.key];
        if (!delta) return;
        e.preventDefault(); e.stopPropagation();
        const r = toolbar.getBoundingClientRect();
        setPosition(toolbar, r.left + delta[0], r.top + delta[1]);
      });
      $q('#inkMode')?.setAttribute('role', 'status');

      function attachDrag(handle, node, isBubble = false) {
        handle.addEventListener('pointerdown', e => {
          if (e.button !== 0 || (!isBubble && e.target.closest('button,input,select,#inkSubMenu'))) return;
          const r = node.getBoundingClientRect();
          drag = { id: e.pointerId, x: e.clientX, y: e.clientY, left: r.left, top: r.top };
          moved = false;
          try { handle.setPointerCapture(e.pointerId); } catch (_) {}
          e.preventDefault();
        });
        handle.addEventListener('pointermove', e => {
          if (!drag || drag.id !== e.pointerId) return;
          const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
          if (Math.hypot(dx, dy) > 5) moved = true;
          if (moved) setPosition(node, drag.left + dx, drag.top + dy);
        });
        handle.addEventListener('pointerup', e => {
          if (!drag || drag.id !== e.pointerId) return;
          const clicked = !moved; drag = null;
          try { if (handle.hasPointerCapture(e.pointerId)) handle.releasePointerCapture(e.pointerId); } catch (_) {}
          if (isBubble && clicked) unfold();
        });
        handle.addEventListener('pointercancel', () => { drag = null; moved = true; });
      }
      attachDrag(toolbar, toolbar);
      attachDrag(bubble, bubble, true);
      bubble.addEventListener('click', e => { if (e.detail === 0) unfold(); });
      penCanvas.addEventListener('pointerdown', () => { document.getElementById('inkSubMenu')?.classList.remove('palette-open'); });
      toolbar.addEventListener('click', () => {
        bubble.style.setProperty('--active-ink', inkSettings.color);
        toolbar.style.setProperty('--active-ink', inkSettings.color);
      });
      window.addEventListener('resize', sync);
      document.addEventListener('fullscreenchange', () => requestAnimationFrame(sync));
      sync();
    }

    if (window.InkAnnotationLayer) {
      initFloatingInk();
      window.InkAnnotationLayer.setupCoursewareToolbar({
        getPenOn: () => penOn,
        inkSettings,
        updateInkTools: () => {
          penCanvas.classList.toggle('enabled', penOn && inkSettings.tool !== 'cursor');
          updateInkTools();
        }
      });
    }

    window.addEventListener('resize', () => {
      if (resizeRaf) return;
      resizeRaf = requestAnimationFrame(() => {
        resizeRaf = 0;
        syncTopbarHeight();
        syncCanvasResolution();
      });
    });
    syncTopbarHeight();
    syncCanvasResolution();
    loadTab('q7');
  </script>
</body>
</html>
"""

out_html = (
    HTML_TEMPLATE
    .replace("__EMBED_FONT_CSS__", embedded_font_css())
    .replace("__FONT_LICENSE__", font_license_comment())
    .replace("__ORIG_INK_CSS__", ORIG_INK_CSS)
    .replace("__ANNOTATION_COMPONENTS_JS__", ANN_JS)
)
out_path = pathlib.Path(__file__).resolve().parent / "第7题与第9题_试题精讲.html"
out_path.write_text(out_html, encoding="utf-8")
print("Wrote:", out_path, len(out_html), "bytes")
