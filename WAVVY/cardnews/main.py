"""Notion 일자별 리포트 → SNS 카드뉴스 자동 생성 CLI.

사용 예
  # Notion에서 오늘(KST) 리포트를 가져와 생성
  NOTION_TOKEN=secret_xxx python -m cardnews.main

  # 특정 날짜
  python -m cardnews.main --date 2026-11-23

  # Notion 없이 로컬 JSON으로 생성(테스트용)
  python -m cardnews.main --input cardnews/samples/2026-11-23.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cardnews.notion_source import Report, fetch_report  # noqa: E402
from cardnews.parser import build_deck  # noqa: E402
from cardnews.render import render_html, render_png  # noqa: E402

KST = timezone(timedelta(hours=9))


def build_caption(deck, report: Report, handle: str) -> str:
    lines = [f"📌 F&B 데일리 브리핑 | {deck.date_label}({deck.weekday})", ""]
    for i, it in enumerate(deck.issues, 1):
        lines.append(f"{i}. {it.title}")
    if deck.insight:
        lines += ["", f"💡 {deck.insight[0]}"]
    lines += [
        "",
        f"매일 아침 외식업 트렌드를 정리합니다. {handle} 팔로우하고 저장해두세요.",
        "",
        "#외식업 #FnB #외식트렌드 #프랜차이즈 #식자재 #창업 #외식창업 #푸드트렌드 #카드뉴스",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Notion 리포트 → 카드뉴스 PNG")
    ap.add_argument("--date", help="YYYY-MM-DD (기본: 오늘, KST)")
    ap.add_argument("--latest", action="store_true", help="날짜 무관 가장 최근 리포트 사용")
    ap.add_argument("--input", help="Notion 대신 사용할 리포트 JSON 경로")
    ap.add_argument("--out", default="output", help="출력 루트 폴더 (기본: output)")
    ap.add_argument("--size", choices=["feed", "square"], default="feed")
    ap.add_argument("--scale", type=int, default=1, help="1=1080px, 2=2160px")
    ap.add_argument("--html-only", action="store_true", help="PNG 없이 HTML만 생성")
    args = ap.parse_args(argv)

    brand = os.environ.get("CARDNEWS_BRAND", "WAVVY")
    handle = os.environ.get("CARDNEWS_HANDLE", "@wavvy")

    if args.input:
        report = Report(**json.loads(Path(args.input).read_text(encoding="utf-8")))
    else:
        date = None if args.latest else (args.date or datetime.now(KST).strftime("%Y-%m-%d"))
        report = fetch_report(date)
        if report is None:
            print(f"[skip] {date} 리포트가 아직 Notion에 없습니다.")
            return 0

    deck = build_deck(report)
    out_dir = Path(args.out) / report.date
    html_path = render_html(deck, out_dir, brand=brand, handle=handle, size=args.size)
    (out_dir / "report.json").write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "caption.txt").write_text(build_caption(deck, report, handle), encoding="utf-8")

    if args.html_only:
        print(f"[ok] HTML: {html_path}")
        return 0
    files = render_png(html_path, out_dir, size=args.size, scale=args.scale)
    print(f"[ok] {report.date} 카드 {len(files)}장 → {out_dir}")
    for f in files:
        print("  -", f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
