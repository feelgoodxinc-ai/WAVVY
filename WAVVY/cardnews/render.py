"""CardDeck → HTML → PNG(슬라이드별) 렌더링."""
from __future__ import annotations

import os
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

HERE = Path(__file__).resolve().parent

SIZES = {
    "feed": {"w": 1080, "h": 1350},    # 인스타그램 피드 4:5 (권장)
    "square": {"w": 1080, "h": 1080},  # 1:1
}

THEME = {
    "ink": "#141414",
    "paper": "#F6F2EA",
    "accent": "#E8552D",
    "muted": "#8A847A",
    "line": "#E2DBCE",
    "dark": "#17213A",
}


def _font_face() -> str:
    """cardnews/fonts/ 에 Pretendard 등 폰트 파일을 넣으면 자동 적용."""
    fonts = HERE / "fonts"
    css = []
    weights = {"Thin": 100, "Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600,
               "Bold": 700, "ExtraBold": 800, "Black": 900}
    for f in sorted(fonts.glob("Pretendard-*.*")) if fonts.exists() else []:
        w = weights.get(f.stem.split("-")[-1])
        if w:
            css.append(f'@font-face{{font-family:"Pretendard";font-weight:{w};src:url("{f.as_uri()}");}}')
    return "\n".join(css)


def render_html(deck, out_dir: Path, *, brand: str, handle: str, size: str = "feed") -> Path:
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html"]))
    html = env.get_template("deck.html").render(
        deck=deck,
        brand=brand,
        handle=handle,
        series="DAILY BRIEF",
        cover_title="F&amp;B<br>데일리 브리핑",
        cta_title="저장하고 매일 아침 받아보세요",
        cta_sub=f"{handle} 팔로우 · 매일 오전 업데이트",
        theme=THEME,
        size=SIZES[size],
        font_face=_font_face(),
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "deck.html"
    path.write_text(html, encoding="utf-8")
    return path


def render_png(html_path: Path, out_dir: Path, *, size: str = "feed", scale: int = 1) -> list[Path]:
    from playwright.sync_api import sync_playwright

    dims = SIZES[size]
    exe = os.environ.get("CHROMIUM_PATH") or None
    files: list[Path] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=exe)
        page = browser.new_page(viewport={"width": dims["w"], "height": dims["h"]}, device_scale_factor=scale)
        page.goto(html_path.as_uri())
        page.evaluate("document.fonts.ready")
        page.evaluate("window.fitAll()")
        for i, el in enumerate(page.query_selector_all("section.slide"), start=1):
            f = out_dir / f"card_{i:02d}.png"
            el.screenshot(path=str(f))
            files.append(f)
        browser.close()
    return files
