"""JSON API 및 크롤/분석 트리거 엔드포인트."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.services import collector, analyzer

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/crawl")
def crawl_news():
    """네이버 경제 뉴스 상위 10개 수집 → DB 저장."""
    try:
        articles = collector.collect_today(query="경제", limit=10)
        return {
            "status": "success",
            "articles_count": len(articles),
            "date": articles[0].collected_date if articles else None,
            "articles": [
                {"rank": a.rank, "title": a.title, "url": a.url}
                for a in articles
            ],
        }
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("크롤링 실패")
        raise HTTPException(
            status_code=500,
            detail=f"크롤링 중 오류가 발생했습니다: {type(e).__name__}: {e}",
        )


@router.post("/analyze")
def analyze_news():
    """오늘 수집된 기사를 OpenAI로 분석 → DB 저장."""
    try:
        report = analyzer.analyze_today()
        if report is None:
            raise HTTPException(
                status_code=400,
                detail="분석할 기사가 없거나 OPENAI_API_KEY가 설정되지 않았습니다. 먼저 /crawl을 호출하세요.",
            )
        return {
            "status": "success",
            "date": report.report_date,
            "theme": report.theme,
            "keywords": report.keywords,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("분석 실패")
        raise HTTPException(
            status_code=500,
            detail=f"분석 중 오류가 발생했습니다: {type(e).__name__}: {e}",
        )


@router.get("/api/today")
def get_today():
    """오늘 분석 결과 + 기사 목록 JSON 반환."""
    report = analyzer.get_today_report()
    articles = collector.get_today_articles()

    if not report and not articles:
        return {
            "status": "no_data",
            "message": "오늘 데이터가 없습니다. /crawl → /analyze 순서로 호출하세요.",
        }

    # 기사 본문은 첫 200자만 포함
    articles_out = []
    for a in articles:
        articles_out.append(
            {
                "rank": a.get("rank"),
                "title": a.get("title"),
                "publisher": a.get("publisher"),
                "published_at": a.get("published_at"),
                "url": a.get("url"),
                "summary": a.get("summary"),
                "body_preview": (a.get("body") or "")[:200] or None,
            }
        )

    return {
        "status": "ok",
        "report": report,
        "articles": articles_out,
    }


@router.get("/health")
def health_check():
    return {"status": "ok"}
