"""Notion '일자별 리포트' 데이터베이스에서 특정 날짜의 리포트를 가져온다.

필요 환경변수
- NOTION_TOKEN        : Notion 내부 통합(Integration) 시크릿. DB에 통합을 '연결'해야 조회됨
- NOTION_DATABASE_ID  : (선택) 기본값은 일자별 리포트 DB
"""
from __future__ import annotations

import os
from dataclasses import dataclass, asdict

import requests

DEFAULT_DATABASE_ID = "24461fd78a1c48d9b9349f614c761873"
NOTION_VERSION = "2022-06-28"
API = "https://api.notion.com/v1"


@dataclass
class Report:
    date: str            # YYYY-MM-DD
    title: str
    headline: str        # 헤드라인 요약 ("A / B / C")
    body1: str           # 헤드라인 기사 (HTML)
    body2: str           # 카테고리별 트렌드 + 시사점 (HTML)
    body3: str           # 참고 자료 (HTML)
    source: str          # 출처 (plain text)
    url: str = ""
    page_id: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _plain(prop: dict | None) -> str:
    if not prop:
        return ""
    kind = prop.get("type")
    if kind in ("rich_text", "title"):
        return "".join(t.get("plain_text", "") for t in prop.get(kind, []))
    if kind == "date":
        return (prop.get("date") or {}).get("start", "") or ""
    return ""


def _to_report(page: dict) -> Report:
    p = page.get("properties", {})
    return Report(
        date=_plain(p.get("날짜"))[:10],
        title=_plain(p.get("제목")),
        headline=_plain(p.get("헤드라인 요약")),
        body1=_plain(p.get("본문1")) or _plain(p.get("본문")),
        body2=_plain(p.get("본문2")),
        body3=_plain(p.get("본문3")),
        source=_plain(p.get("출처")),
        url=page.get("url", ""),
        page_id=page.get("id", ""),
    )


def fetch_report(date: str | None = None, token: str | None = None,
                 database_id: str | None = None) -> Report | None:
    """date(YYYY-MM-DD)의 리포트를 반환. date가 없으면 가장 최근 리포트."""
    token = token or os.environ.get("NOTION_TOKEN")
    if not token:
        raise RuntimeError("NOTION_TOKEN 환경변수가 필요합니다.")
    database_id = database_id or os.environ.get("NOTION_DATABASE_ID") or DEFAULT_DATABASE_ID

    body: dict = {"page_size": 1, "sorts": [{"property": "날짜", "direction": "descending"}]}
    if date:
        body["filter"] = {"property": "날짜", "date": {"equals": date}}

    resp = requests.post(
        f"{API}/databases/{database_id}/query",
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        },
        json=body,
        timeout=30,
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"Notion API 오류 {resp.status_code}: {resp.text[:300]}")
    results = resp.json().get("results", [])
    return _to_report(results[0]) if results else None
