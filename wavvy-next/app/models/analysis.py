from __future__ import annotations

from pydantic import BaseModel


class SentimentDetail(BaseModel):
    overall: str  # positive | neutral | cautious | negative
    score: float  # -1.0 ~ 1.0
    rationale: str


class InvestmentIdea(BaseModel):
    sector: str
    idea: str
    confidence: str  # high | medium | low


class DailyReport(BaseModel):
    id: int | None = None
    report_date: str
    summary: str | None = None
    theme: str | None = None
    keywords: list[str] | None = None
    sentiment: SentimentDetail | None = None
    investment_ideas: list[InvestmentIdea] | None = None
    risks: list[str] | None = None
    model_used: str | None = None


class AnalyzeResponse(BaseModel):
    status: str
    date: str
    theme: str | None = None
    keywords: list[str] | None = None
