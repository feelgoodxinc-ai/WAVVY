"""HTML 페이지 라우터."""

from __future__ import annotations

import json

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.services import analyzer, collector

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    """오늘 분석 결과를 HTML로 렌더링."""
    report = analyzer.get_today_report()
    articles = collector.get_today_articles()

    # 템플릿에 전달할 데이터 정리
    ctx = {
        "request": request,
        "has_data": bool(report or articles),
        "report": report,
        "articles": articles,
        "keywords": report.get("keywords") if report else [],
        "sentiment": report.get("sentiment") if report else None,
        "investment_ideas": report.get("investment_ideas") if report else [],
        "risks": report.get("risks") if report else [],
        "theme": report.get("theme") if report else None,
        "summary": report.get("summary") if report else None,
        "report_date": report.get("report_date") if report else None,
    }
    return templates.TemplateResponse("dashboard.html", ctx)
