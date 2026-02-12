"""네이버 뉴스 검색 API로 경제 기사 수집 + 본문 fetch."""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.database import get_db
from app.models.article import Article

logger = logging.getLogger(__name__)

_STRIP_HTML_RE = re.compile(r"<[^>]+>")
_ENTITY_RE = re.compile(r"&nbsp;|&quot;|&amp;|&lt;|&gt;|&#39;")
_WHITESPACE_RE = re.compile(r"\s+")


def _strip_html(text: str) -> str:
    text = _STRIP_HTML_RE.sub(" ", text or "")
    text = _ENTITY_RE.sub(" ", text)
    return _WHITESPACE_RE.sub(" ", text).strip()


def _today() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")


def _fetch_naver_news(query: str = "경제", limit: int = 10) -> list[dict]:
    """네이버 뉴스 검색 API 호출."""
    client_id = settings.naver_client_id
    client_secret = settings.naver_client_secret
    if not client_id or not client_secret:
        raise RuntimeError(
            "NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 환경변수가 필요합니다."
        )

    url = "https://openapi.naver.com/v1/search/news.json"
    headers = {
        "X-Naver-Client-Id": client_id,
        "X-Naver-Client-Secret": client_secret,
    }
    params = {
        "query": query,
        "display": str(limit),
        "start": "1",
        "sort": "sim",  # 정확도/관련도 (인기도 프록시)
    }

    with httpx.Client(timeout=15) as client:
        resp = client.get(url, headers=headers, params=params)
        resp.raise_for_status()
        data = resp.json()

    articles: list[dict] = []
    for idx, item in enumerate((data.get("items") or [])[:limit], start=1):
        title = _strip_html(item.get("title", ""))
        summary = _strip_html(item.get("description", ""))
        link = item.get("originallink") or item.get("link") or ""
        published = item.get("pubDate", "")
        articles.append(
            {
                "rank": idx,
                "title": title,
                "summary": summary,
                "url": link,
                "publisher": "Naver",
                "published_at": published,
            }
        )
    return articles


def _fetch_article_body(url: str, retries: int = 2) -> str | None:
    """기사 URL에서 본문 텍스트 추출 시도. 실패 시 None 반환."""
    if not url:
        return None

    for attempt in range(retries + 1):
        try:
            with httpx.Client(
                timeout=10,
                follow_redirects=True,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (compatible; WavvyBot/1.0; "
                        "+https://github.com/wavvy)"
                    )
                },
            ) as client:
                resp = client.get(url)
                resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")

            # 네이버 뉴스 본문 영역 시도
            body_el = (
                soup.select_one("#dic_area")          # 네이버 뉴스
                or soup.select_one("#articleBodyContents")
                or soup.select_one("article")
                or soup.select_one(".article_body")
                or soup.select_one("[itemprop='articleBody']")
            )
            if body_el:
                # 스크립트/스타일 태그 제거
                for tag in body_el.find_all(["script", "style", "iframe"]):
                    tag.decompose()
                text = body_el.get_text(separator="\n", strip=True)
                if len(text) > 50:
                    return text[:5000]  # 최대 5000자

            # 폴백: <p> 태그 텍스트 모음
            paragraphs = soup.find_all("p")
            text = "\n".join(p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True))
            if len(text) > 50:
                return text[:5000]

            return None

        except Exception as e:
            logger.warning("본문 추출 실패 (attempt %d/%d): %s - %s", attempt + 1, retries + 1, url, e)
            if attempt < retries:
                time.sleep(1)
            continue

    return None


def collect_today(query: str = "경제", limit: int = 10) -> list[Article]:
    """오늘자 경제 뉴스 수집 → DB 저장. 수집된 Article 리스트 반환."""
    today = _today()
    raw_articles = _fetch_naver_news(query=query, limit=limit)

    articles: list[Article] = []
    for raw in raw_articles:
        # 본문 가져오기 시도 (실패 시 summary 사용)
        body = _fetch_article_body(raw["url"])

        article = Article(
            collected_date=today,
            rank=raw["rank"],
            title=raw["title"],
            publisher=raw.get("publisher"),
            published_at=raw.get("published_at"),
            url=raw["url"],
            summary=raw.get("summary"),
            body=body,
            source="naver_api",
        )
        articles.append(article)

    # DB 저장
    with get_db() as conn:
        for a in articles:
            conn.execute(
                """
                INSERT OR IGNORE INTO articles
                    (collected_date, rank, title, publisher, published_at,
                     url, summary, body, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    a.collected_date,
                    a.rank,
                    a.title,
                    a.publisher,
                    a.published_at,
                    a.url,
                    a.summary,
                    a.body,
                    a.source,
                ),
            )

    logger.info("수집 완료: %s, %d개 기사", today, len(articles))
    return articles


def get_today_articles() -> list[dict]:
    """오늘 수집된 기사 목록 조회."""
    today = _today()
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM articles WHERE collected_date = ? ORDER BY rank",
            (today,),
        ).fetchall()
    return [dict(row) for row in rows]
