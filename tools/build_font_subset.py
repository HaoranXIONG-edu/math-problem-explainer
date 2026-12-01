#!/usr/bin/env python3
"""生成跨平台一致的宋体子集字体（内嵌进单文件 HTML 用）。

为什么需要：
    Windows 上是 SimSun、macOS 上是 Songti SC，字形与字宽不同；把宋体子集
    （Noto Serif SC，SIL OFL 1.1 授权，可随页面分发）以 WOFF2 内嵌后，
    任何平台打开同一份 HTML 的汉字渲染完全一致。

字符集：
    = 页面里实际出现过的所有字符（含 ∠ △ ∽ ≌ ⊥ ∥ ⇒ ∵ ∴ √ ² 等符号）
    ∪ GB2312 一级常用汉字（3755 字，保证后续改题面/换题不用重新裁字）
    → 两个字重约 1.5MB，内嵌 base64 后 HTML 约 +2MB。

用法：
    # 首次：下载 Noto Serif SC 静态字重（约 24MB，缓存在 ~/.cache/mpe-fonts）
    python3 tools/build_font_subset.py --download

    # 已有源字体时（--source-dir 指向含 NotoSerifSC-Regular.otf / -Bold.otf 的目录）
    python3 tools/build_font_subset.py --source-dir /path/to/fonts

    # 改了 page 内容、想扩大字符集时重跑（--text 可追加额外字符，如新题面）
    python3 tools/build_font_subset.py --source-dir /path/to/fonts --extra-text 新题面文字

依赖：
    pip install fonttools brotli        （若系统 Python 受限：--target 到某目录后设 PYTHONPATH）
输出：
    layers/fonts/mpe-songti-regular.woff2
    layers/fonts/mpe-songti-bold.woff2
"""

from __future__ import annotations

import argparse
import base64
import pathlib
import shutil
import subprocess
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
FONTS_DIR = ROOT / "layers" / "fonts"
PAGE_DIR = ROOT / "examples" / "20261127_q7_q9"
PAGE_HTML = PAGE_DIR / "第7题与第9题_试题精讲.html"
BUILD_SCRIPT = PAGE_DIR / "build_explainer.py"

NOTO_BASE = "https://github.com/notofonts/noto-cjk/raw/main/Serif/SubsetOTF/SC"
WEIGHTS = ["Regular", "Bold"]


def gb2312_level1() -> set[str]:
    """GB2312 一级汉字（3755 个常用字）。"""
    chars: set[str] = set()
    for b1 in range(0xB0, 0xD8):
        for b2 in range(0xA1, 0xFF):
            try:
                chars.add(bytes([b1, b2]).decode("gb2312"))
            except UnicodeDecodeError:
                continue
    return chars


def collect_chars(extra: str = "") -> str:
    """页面里出现的全部字符 + GB2312 一级字 + 额外字符。"""
    text = ""
    if PAGE_HTML.exists():
        text += PAGE_HTML.read_text(encoding="utf-8")
    if BUILD_SCRIPT.exists():
        text += BUILD_SCRIPT.read_text(encoding="utf-8")
    pool = set(text) | gb2312_level1() | set(extra)
    # 去掉控制字符
    pool = {c for c in pool if c.isprintable() or c in "\n\t"}
    return "".join(sorted(pool))


def ensure_sources(source_dir: pathlib.Path, download: bool) -> pathlib.Path:
    source_dir.mkdir(parents=True, exist_ok=True)
    for weight in WEIGHTS:
        target = source_dir / f"NotoSerifSC-{weight}.otf"
        if target.exists() and target.stat().st_size > 1_000_000:
            continue
        if not download:
            sys.exit(
                f"缺少源字体 {target}\n"
                f"请加 --download 自动下载，或把 NotoSerifSC-Regular.otf / NotoSerifSC-Bold.otf 放到 {source_dir}"
            )
        url = f"{NOTO_BASE}/NotoSerifSC-{weight}.otf"
        print(f"下载 {url}")
        urllib.request.urlretrieve(url, target)
    return source_dir


def build(source_dir: pathlib.Path, chars: str, out_dir: pathlib.Path) -> None:
    try:
        import fontTools.subset  # noqa: F401
        import brotli  # noqa: F401
    except ImportError:
        sys.exit("缺少依赖：请先 pip install fonttools brotli（或用 PYTHONPATH 指向已安装目录）")

    out_dir.mkdir(parents=True, exist_ok=True)
    text_file = out_dir / ".charset.txt"
    text_file.write_text(chars, encoding="utf-8")
    try:
        for weight, name in (
            ("Regular", "mpe-songti-regular.woff2"),
            ("Bold", "mpe-songti-bold.woff2"),
        ):
            src = source_dir / f"NotoSerifSC-{weight}.otf"
            dst = out_dir / name
            cmd = [
                sys.executable, "-m", "fontTools.subset", str(src),
                f"--text-file={text_file}",
                "--flavor=woff2",
                f"--output-file={dst}",
                "--no-hinting",
                "--desubroutinize",
                "--layout-features=kern,vert,vrt2,ccmp,locl,mark,mkmk",
                "--name-IDs=*",
                "--drop-tables+=DSIG",
            ]
            subprocess.run(cmd, check=True)
            print(f"{dst.name}: {dst.stat().st_size / 1024:.0f} KB")
    finally:
        text_file.unlink(missing_ok=True)


def verify(chars: str) -> None:
    """确认字符集全部被覆盖（缺字会在浏览器里回退系统字体）。"""
    from fontTools.ttLib import TTFont

    missing_report = []
    for name in ("mpe-songti-regular.woff2", "mpe-songti-bold.woff2"):
        path = FONTS_DIR / name
        if not path.exists():
            missing_report.append(f"{name}: 文件不存在")
            continue
        font = TTFont(str(path))
        cmap = set()
        for table in font["cmap"].tables:
            cmap |= set(table.cmap.keys())
        missing = [c for c in chars if ord(c) > 0x7F and ord(c) not in cmap and not c.isspace()]
        if missing:
            missing_report.append(f"{name} 缺字 {len(missing)} 个：{''.join(missing[:20])}")
    if missing_report:
        print("字形覆盖检查：FAIL")
        for line in missing_report:
            print("  -", line)
        sys.exit(1)
    print("字形覆盖检查：PASS（字符集全部命中）")


def report_inline_size() -> None:
    total = 0
    for name in ("mpe-songti-regular.woff2", "mpe-songti-bold.woff2"):
        path = FONTS_DIR / name
        if path.exists():
            raw = path.stat().st_size
            total += raw
            print(f"  {name}: {raw / 1024:.0f} KB → base64 {len(base64.b64encode(path.read_bytes())) / 1024:.0f} KB")
    print(f"合计原始 {total / 1024 / 1024:.2f} MB，内嵌后约 +{total * 4 / 3 / 1024 / 1024:.2f} MB")


def main() -> None:
    parser = argparse.ArgumentParser(description="生成内嵌用宋体子集（Noto Serif SC，OFL）")
    parser.add_argument("--source-dir", default=str(pathlib.Path.home() / ".cache" / "mpe-fonts"),
                        help="NotoSerifSC-Regular.otf / -Bold.otf 所在目录（默认 ~/.cache/mpe-fonts）")
    parser.add_argument("--download", action="store_true", help="缺源字体时自动下载（约 24MB）")
    parser.add_argument("--extra-text", default="", help="额外纳入字符集的文字（如新题面）")
    parser.add_argument("--verify-only", action="store_true", help="只做字形覆盖检查")
    args = parser.parse_args()

    chars = collect_chars(args.extra_text)
    print(f"字符集：{len(chars)} 个字符（含 GB2312 一级汉字 3755）")

    if args.verify_only:
        verify(chars)
        report_inline_size()
        return

    source_dir = ensure_sources(pathlib.Path(args.source_dir).expanduser(), args.download)
    build(source_dir, chars, FONTS_DIR)
    verify(chars)
    report_inline_size()


if __name__ == "__main__":
    main()
