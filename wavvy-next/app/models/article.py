from __future__ import annotations

from pydantic import BaseModel


class Article(BaseModel):
    id: int | None = None
    collected_date: str
    rank: int | None = None
    title: str
    publisher: str | None = None
    published_at: str | None = None
    url: str
    summary: str | None = None
    body: str | None = None
    view_count: int | None = None
    source: str = "naver_api"


class ArticleResponse(BaseModel):
    id: int
    rank: int | None
    title: str
    publisher: str | None
    published_at: str | None
    url: str
    summary: str | None
    body_preview: str | None  # 본문 첫 200자
