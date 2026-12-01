#!/usr/bin/env python3
"""试题精讲单文件 HTML 交付自检脚本。

用法：
    python3 tools/check.py                 # 全量校验（含无头浏览器冒烟测试）
    python3 tools/check.py --no-browser    # 跳过无头浏览器冒烟测试
    python3 tools/check.py --build         # 校验前先执行示例构建脚本

校验项：
  1. 产物与构建脚本同步（重跑 build_explainer.py 后 git 无差异）
  2. 单文件自包含：无 <script src> / <link rel=stylesheet> / 外链 http(s) 资源
  3. 模板占位符已全部替换（__ANNOTATION_COMPONENTS_JS__ / __ORIG_INK_CSS__）
  4. 内联 JavaScript 通过 node --check 语法检查
  5. 关键能力抽查（画布、批注层、缩放平移、空格切步、DPR 适配）
  6. 无头浏览器冒烟测试：打开页面、点“全部展开”、无 console error、板书行数正确

退出码 0 表示全部 PASS。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_DIR = ROOT / "examples" / "20261127_q7_q9"
BUILD_SCRIPT = EXAMPLE_DIR / "build_explainer.py"
HTML_PATH = EXAMPLE_DIR / "第7题与第9题_试题精讲.html"

RESULTS: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))
    mark = "PASS" if ok else "FAIL"
    print(f"[{mark}] {name}" + (f" — {detail}" if detail else ""))


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd or ROOT), capture_output=True, text=True)


# --------------------------------------------------------------------------- #
# 1. 构建可复现
# --------------------------------------------------------------------------- #
def check_reproducible(do_build: bool) -> None:
    if not BUILD_SCRIPT.exists():
        record("构建脚本存在", False, str(BUILD_SCRIPT))
        return
    if do_build:
        proc = run([sys.executable, str(BUILD_SCRIPT)])
        if proc.returncode != 0:
            record("构建脚本执行", False, proc.stderr.strip()[:300])
            return

    # 在临时副本里重跑，避免污染工作区
    tmp = Path(tempfile.mkdtemp(prefix="mpe-check-"))
    try:
        for name in ("build_explainer.py", HTML_PATH.name):
            src = EXAMPLE_DIR / name
            dst = tmp / "examples" / "20261127_q7_q9" / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        shutil.copytree(ROOT / "layers", tmp / "layers", dirs_exist_ok=True)

        proc = run([sys.executable, str(tmp / "examples" / "20261127_q7_q9" / "build_explainer.py")])
        if proc.returncode != 0:
            record("构建可复现", False, proc.stderr.strip()[:300])
            return
        rebuilt = (tmp / "examples" / "20261127_q7_q9" / HTML_PATH.name).read_text(encoding="utf-8")
        committed = HTML_PATH.read_text(encoding="utf-8")
        record(
            "构建可复现（产物与脚本一致）",
            rebuilt == committed,
            "" if rebuilt == committed else f"重跑产物 {len(rebuilt)} 字符 ≠ 提交产物 {len(committed)} 字符",
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- #
# 2/3. 单文件与占位符
# --------------------------------------------------------------------------- #
def check_single_file(html: str) -> None:
    bad_tags = re.findall(r"<script[^>]*\bsrc\s*=", html, re.I) + re.findall(
        r"<link[^>]*\brel\s*=\s*[\"']?stylesheet", html, re.I
    )
    record("单文件：无外部 script/link", not bad_tags, f"发现 {len(bad_tags)} 处" if bad_tags else "")

    # 只看“会加载的资源”：注释里的许可链接、SVG 命名空间不算外链
    without_comments = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    urls = [u for u in re.findall(r"https?://[^\s\"'<>]+", without_comments) if "w3.org" not in u]
    record("单文件：无外链 http(s) 资源", not urls, ", ".join(urls[:3]) if urls else "")

    placeholders = [p for p in ("__ANNOTATION_COMPONENTS_JS__", "__ORIG_INK_CSS__") if p in html]
    record("模板占位符已替换", not placeholders, ", ".join(placeholders))

    record("批注层已内联", "InkAnnotationLayer" in html and 'id="penLayer"' in html)

    # 构建时按 @demo-only 标记裁掉独立预览演示组件（STANDALONE_INK_CSS + createInteractiveDemo）
    size_kb = len(html.encode("utf-8")) / 1024
    record(
        "单文件体积（内嵌字体后 <3.6MB，演示组件已裁）",
        size_kb < 3600 and "STANDALONE_INK_CSS" not in html and "function createInteractiveDemo" not in html,
        f"{size_kb:.0f}KB",
    )
    record(
        "字体：宋体子集已内嵌（2 个字重）",
        html.count("@font-face") == 2
        and "data:font/woff2;base64," in html
        and 'font-family: "MPE Songti"' in html,
        f"{html.count('@font-face')} 个 @font-face",
    )
    external_font = re.findall(r"url\((?!data:)[^)]*\.(?:woff2?|ttf|otf)\)", html, re.I)
    record("字体：无外部字体文件", not external_font, str(external_font[:2]))
    record(
        "字体：OFL 许可全文已随单文件内嵌",
        "SIL OPEN FONT LICENSE" in html.upper() and "Copyright 2012 Google" in html,
    )


# --------------------------------------------------------------------------- #
# 4. JS 语法
# --------------------------------------------------------------------------- #
def check_js_syntax(html: str) -> None:
    node = shutil.which("node")
    if not node:
        record("node --check 语法检查", True, "未安装 node，跳过")
        return
    blocks = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S)
    if not blocks:
        record("内联脚本存在", False)
        return
    with tempfile.TemporaryDirectory() as td:
        for idx, block in enumerate(blocks):
            path = Path(td) / f"block{idx}.js"
            path.write_text(block, encoding="utf-8")
            proc = run([node, "--check", str(path)])
            if proc.returncode != 0:
                record(f"JS 语法（第{idx + 1}块）", False, proc.stderr.strip()[:250])
                return
    record(f"JS 语法（node --check，{len(blocks)} 块）", True)


# --------------------------------------------------------------------------- #
# 5. 字体与数学排版规范（对齐全局 AGENTS.md）
# --------------------------------------------------------------------------- #
SERIF_STACK_HINTS = ('"Times New Roman"', "MPE Songti")


def check_typography(html: str) -> None:
    body_rule = re.search(r"html,\s*body\s*\{(.*?)\}", html, re.S)
    css = body_rule.group(1) if body_rule else ""
    record(
        "字体：正文 Times + 内嵌宋体（无黑体）",
        all(h in css for h in SERIF_STACK_HINTS) and "PingFang" not in css and "YaHei" not in css,
        "body 字体栈缺失或仍含黑体",
    )
    record(
        "字体：表单控件继承正文",
        "button, input, select, textarea, output { font-family: inherit; }" in html,
    )

    src = (ROOT / "examples" / "20261127_q7_q9" / "build_explainer.py").read_text(encoding="utf-8")
    data = src[src.index("const DATA = {"):src.index("function stopQ7Anim")]

    # 去掉已规范的叠置分式后再看是否还有裸写 a/b
    stripped = data
    for _ in range(200):
        nxt = re.sub(r'<span class="fraction">.*?</span></span>', "", stripped, count=1, flags=re.S)
        if nxt == stripped:
            break
        stripped = nxt
    record("排版：无裸写斜杠分式", not re.findall(r"\d+/\d+", stripped), "发现 " + str(re.findall(r"\d+/\d+", stripped)[:3]))

    plain = re.sub(r"<[^>]+>", "", data).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    spaced = re.findall(r"[\u4e00-\u9fa5]\s+[A-Za-z0-9]|[A-Za-z0-9]\s+[\u4e00-\u9fa5]", plain)
    record("排版：中西文零空格", not spaced, "发现 " + str(spaced[:5]))

    var_digits = re.findall(r"<var>[^<]*\d[^<]*</var>", data)
    record("排版：<var> 只包变量（数字用正体）", not var_digits, "发现 " + str(var_digits[:5]))

    unicode_sub = [ch for ch in "₁₂₃₄" if ch in plain]
    record("排版：下标用 <sub> 而非 Unicode 下标", not unicode_sub, "发现 " + "".join(unicode_sub))

    ok_slang = all(w not in plain for w in ("秒杀", "秒得", "秒解", "大招"))
    record("用语：无口语化禁词", ok_slang)


def check_step_count() -> None:
    """答题规范：单问板书 3~5 步（合并同链变形，避免碎步与跳步）。"""
    src = (ROOT / "examples" / "20261127_q7_q9" / "build_explainer.py").read_text(encoding="utf-8")
    data = src[src.index("const DATA = {"):src.index("function stopQ7Anim")]
    tabs = ("q7", "q9_1", "q9_2_1", "q9_2_2", "q9_3_0", "q9_3_1", "q9_3_2")
    problems, total = [], 0
    for tab in tabs:
        i = data.index(f"      {tab}: {{")
        j = data.index("steps: [", i)
        k = data.index("\n        ]", j)
        n = len(re.findall(r"`[^`]*`", data[j:k]))
        total += n
        if not 3 <= n <= 5:
            problems.append(f"{tab}={n}")
    record("板书：每问 3~5 步（答题规范）", not problems, f"合计 {total} 步" + ("，" + ",".join(problems) if problems else ""))


def check_font_coverage(html: str) -> None:
    """可选：装了 fontTools 时，验证内嵌子集覆盖页面全部非 ASCII 字符。"""
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        record("字体：子集覆盖页面用字", True, "未安装 fontTools，跳过（可选检查）")
        return
    visible = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.S | re.I)
    visible = re.sub(r"<style[^>]*>.*?</style>", "", visible, flags=re.S | re.I)
    visible = re.sub(r"<!--.*?-->", "", visible, flags=re.S)
    text = re.sub(r"<[^>]+>", "", visible)
    chars = {c for c in text if ord(c) > 0x7F and not c.isspace()}
    problems = []
    for name in ("mpe-songti-regular.woff2", "mpe-songti-bold.woff2"):
        path = ROOT / "layers" / "fonts" / name
        if not path.exists():
            problems.append(f"缺少 {name}")
            continue
        font = TTFont(str(path))
        cmap = set()
        for table in font["cmap"].tables:
            cmap |= set(table.cmap.keys())
        missing = sorted(c for c in chars if ord(c) not in cmap)
        if missing:
            problems.append(f"{name} 缺 {len(missing)} 字：{''.join(missing[:10])}")
    record("字体：子集覆盖页面用字", not problems, "; ".join(problems)[:220])


# --------------------------------------------------------------------------- #
# 6. 关键能力抽查
# --------------------------------------------------------------------------- #
FEATURES = {
    "画布高清（DPR 适配）": ["devicePixelRatio", "SCENE"],
    "滚轮缩放": ["applyZoom", "'wheel'"],
    "拖拽平移（window 级监听）": ["window.addEventListener('pointermove'", "activePointerId"],
    "大图沉浸模式": ["setCanvasExpanded", "canvas-expanded"],
    "全屏画布顶栏避让": ["--topbar-h"],
    "键盘切步（空格/方向键）": ["e.code === 'Space'", "ArrowRight"],
    "垂直撑满视口": ["100vh"],
    "板书字号大屏上界": ["clamp(19px, 1.36vw"],
}


def check_features(html: str) -> None:
    for name, needles in FEATURES.items():
        missing = [n for n in needles if n not in html]
        record(f"能力：{name}", not missing, f"缺少 {missing}" if missing else "")


# --------------------------------------------------------------------------- #
# 6. 无头浏览器冒烟测试
# --------------------------------------------------------------------------- #
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome",
    "chromium",
    "chromium-browser",
]


def find_chrome() -> str | None:
    for cand in CHROME_CANDIDATES:
        if Path(cand).exists():
            return cand
        found = shutil.which(cand)
        if found:
            return found
    return None


def check_browser(html: str) -> None:
    chrome = find_chrome()
    if not chrome:
        record("无头浏览器冒烟测试", True, "未找到 Chrome/Chromium，跳过")
        return

    probe = """
<style>*,*::before,*::after{animation:none!important;transition:none!important}</style>
<script>
window.__errors = [];
window.addEventListener('error', e => window.__errors.push(String(e.message)));
const _err = console.error; console.error = (...a) => { window.__errors.push(String(a.join(' '))); _err.apply(console, a); };
window.addEventListener('load', () => {
  setTimeout(() => {
    document.getElementById('allBtn').click();
    document.getElementById('pen').click();
    setTimeout(() => {
      document.querySelector('[data-ink-tool="pen"]').click();
      setTimeout(() => {
        const subEl = document.getElementById('inkSubMenu');
        const subRect0 = subEl.getBoundingClientRect();   // 先量二级菜单（后面打开“调节”胶囊会关掉它）
        const hitId = (sel) => {
          const el = document.querySelector(sel);
          if (!el) return 'missing';
          const r = el.getBoundingClientRect();
          const top = document.elementFromPoint(Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2));
          return top && (el === top || el.contains(top)) ? 'ok' : 'blocked';
        };
        const reach = {
          next: hitId('#nextBtn'),
          slider: hitId('#paramRange'),
          zoom: hitId('#zoomInBtn'),
          tab: hitId('.tab-btn[data-tab="q9_1"]'),
          dockNext: hitId('#inkNextStep')
        };
        const boardHtml = document.getElementById('boardLines').innerHTML;
        const hence = [(boardHtml.match(/∴/g) || []).length, (boardHtml.match(/<br>∴/g) || []).length];
        const before = document.getElementById('boardLines').children.length;
        document.getElementById('inkPrevStep').click();   // 批注坞翻页按钮：6 -> 5 行
        const after = document.getElementById('boardLines').children.length;
        // 批注坞“调节”胶囊：缩放 / 滑块 / 预设
        document.getElementById('inkQuickBtn').click();
        const quickPanel = document.getElementById('inkQuickPanel');
        const qRect = quickPanel.getBoundingClientRect();
        document.querySelector('[data-qk="in"]').click();
        const zoomViaDock = document.getElementById('zoomLabel').textContent;
        const qkRange = document.querySelector('[data-qk="range"]');
        qkRange.value = 0.3;
        qkRange.dispatchEvent(new Event('input'));
        const sliderViaDock = Math.round(+document.getElementById('paramRange').value * 100) / 100;
        document.querySelectorAll('.qk-chip')[0].click();
        const presetViaDock = Math.round(+document.getElementById('paramRange').value * 100) / 100;
        const quick = { open: quickPanel.classList.contains('quick-open'), size: [Math.round(qRect.width), Math.round(qRect.height)],
                        zoom: zoomViaDock, slider: sliderViaDock, preset: presetViaDock };
        const lines = document.getElementById('boardLines').children.length;
        const c = document.getElementById('canvas');
        const layer = document.getElementById('penLayer');
        const tb = document.getElementById('inkToolbar');
        const tr = tb.getBoundingClientRect();
        const toolBtn = tb.querySelector('[data-ink-tool="pen"]');
        const tbr = toolBtn.getBoundingClientRect();
        document.title = 'PROBE:' + JSON.stringify({
          reach, dockStep: [before, after], quick, hence,
          penOn: layer.classList.contains('visible'),
          penToolbar: !!document.getElementById('inkToolbar').offsetHeight,
          dock: [Math.round(tr.width), Math.round(tr.height)],
          dockToolInside: tbr.left >= tr.left - 1 && tbr.right <= tr.right + 1 && tbr.height > 20,
          submenu: [Math.round(subRect0.width), Math.round(subRect0.height)],
          lines,
          errors: window.__errors,
          canvas: [c.width, c.height],
          scene: typeof SCENE !== 'undefined' ? [SCENE.w, SCENE.h, SCENE.s, SCENE.dpr] : null,
          fonts: {
            loaded: document.fonts.check('16px "MPE Songti"'),
            faces: document.fonts.size,
            body: getComputedStyle(document.body).fontFamily,
            varItalic: document.querySelector('.board-line var, #boardLines var') ? getComputedStyle(document.querySelector('.board-line var, #boardLines var')).fontStyle : 'none'
          },
          docH: document.documentElement.scrollHeight,
          innerH: window.innerHeight,
          cardH: document.getElementById('boardCard').getBoundingClientRect().height
        });
      }, 200);
    }, 300);
  }, 100);
});
</script>
</body>"""
    with tempfile.TemporaryDirectory() as td:
        page = Path(td) / "smoke.html"
        page.write_text(html.replace("</body>", probe), encoding="utf-8")
        proc = run(
            [
                chrome,
                "--headless=new",
                f"--user-data-dir={td}/profile",
                "--no-sandbox",
                "--disable-crash-reporter",
                "--disable-breakpad",
                "--disable-gpu",
                "--window-size=1920,1080",
                "--virtual-time-budget=8000",
                "--dump-dom",
                f"file://{page}",
            ]
        )
    dom = proc.stdout
    m = re.search(r"<title>PROBE:(\{.*?\})</title>", dom, re.S)
    if not m:
        record("无头浏览器冒烟测试", False, "未拿到页面探针结果")
        return
    data = json.loads(m.group(1).replace("&quot;", '"').replace("&amp;", "&"))
    fill = data["docH"] / max(1, data["innerH"])
    ok = (
        not data["errors"]
        and data["lines"] >= 1
        and data["canvas"][0] > 0
        and data["canvas"][1] > 0
        and data["penOn"]
        and data["penToolbar"]
        and data["dock"][0] > 380 and 50 <= data["dock"][1] <= 90   # 单排横条，未被裁成空白条
        and data["dockToolInside"]
        and data["submenu"][1] > 20 and data["submenu"][0] > 200    # 二级调色菜单正常弹出
        and "MPE Songti" in data["fonts"]["body"] and "Times New Roman" in data["fonts"]["body"]
        and data["fonts"]["loaded"] and data["fonts"]["faces"] >= 2              # 内嵌宋体已加载
        and data["fonts"]["varItalic"] == "italic"                   # 变量必须斜体
        # 批注模式下页面控件仍可点（不被 #penLayer 吞掉）
        and all(v == "ok" for v in data["reach"].values())
        and data["dockStep"][1] == data["dockStep"][0] - 1            # 批注坞“上一步”生效
        and data["hence"][0] > 0 and data["hence"][1] == data["hence"][0]   # 每个 ∴ 都独立成行
        and data["quick"]["open"] and data["quick"]["size"][1] > 60   # 坞内“调节”胶囊可展开
        and data["quick"]["zoom"] != "100%"                          # 坞内缩放生效
        and abs(data["quick"]["slider"] - 0.3) < 1e-6                # 坞内滑块生效
        and abs(data["quick"]["preset"] - 0.05) < 1e-6               # 坞内预设生效
        and fill >= 0.98          # 页面纵向铺满视口，不留大片空白
        and data["cardH"] >= data["innerH"] * 0.6
    )
    detail = (
        f"板书 {data['lines']} 行，画布 {data['canvas'][0]}×{data['canvas'][1]}，"
        f"页面/视口高 {data['docH']}/{data['innerH']}（{fill:.0%}），"
        f"板书卡 {data['cardH']:.0f}px，批注坞 {data['dock'][0]}×{data['dock'][1]}，"
        f"调色菜单 {data['submenu'][0]}×{data['submenu'][1]}，"
        f"批注中控件可达 {sum(1 for v in data['reach'].values() if v == 'ok')}/{len(data['reach'])}，"
        f"坞内翻页 {data['dockStep'][0]}→{data['dockStep'][1]}，"
        f"∴ 独立成行 {data['hence'][1]}/{data['hence'][0]}，"
        f"坞内调节 缩放{data['quick']['zoom']}/滑块{data['quick']['slider']}/预设{data['quick']['preset']}，"
        f"内嵌字体 {'已加载' if data['fonts']['loaded'] else '未加载'}，"
        f"console error {len(data['errors'])} 条"
    )
    if data["errors"]:
        detail += "：" + " | ".join(data["errors"][:2])[:200]
    record("无头浏览器冒烟测试", ok, detail)


# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(description="试题精讲 HTML 交付自检")
    parser.add_argument("--no-browser", action="store_true", help="跳过无头浏览器冒烟测试")
    parser.add_argument("--build", action="store_true", help="校验前先执行构建脚本")
    args = parser.parse_args()

    print(f"检查产物：{HTML_PATH.relative_to(ROOT)}")
    check_reproducible(args.build)
    if not HTML_PATH.exists():
        print("\n产物不存在，终止。")
        return 1
    html = HTML_PATH.read_text(encoding="utf-8")
    print(f"产物大小：{len(html):,} 字符 / {HTML_PATH.stat().st_size:,} 字节")
    check_single_file(html)
    check_js_syntax(html)
    check_typography(html)
    check_step_count()
    check_font_coverage(html)
    check_features(html)
    if not args.no_browser:
        check_browser(html)

    failed = [r for r in RESULTS if not r[1]]
    print("\n" + "=" * 60)
    print(f"合计 {len(RESULTS)} 项，PASS {len(RESULTS) - len(failed)} 项，FAIL {len(failed)} 项")
    if failed:
        for name, _, detail in failed:
            print(f"  ✗ {name} {detail}")
        return 1
    print("全部 PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
