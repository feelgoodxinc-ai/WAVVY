"""OpenAI를 사용한 일간 경제 뉴스 분석."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from openai import OpenAI

from app.config import settings
from app.database import get_db
from app.models.analysis import DailyReport

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
너는 한국 경제 뉴스를 분석하여 투자 인사이트를 제공하는 시니어 금융 애널리스트다.
오늘 수집된 경제 뉴스를 분석하여 아래 JSON 형식으로 응답하라.
수익 보장 표현은 절대 금지. 관찰 포인트, 리스크, 체크포인트 중심으로 작성하라.
모든 텍스트는 한국어로 작성한다.

JSON 출력 형식 (반드시 이 형식만 출력):
{
  "summary": "오늘의 경제 뉴스 종합 요약 (2~3문장)",
  "theme": "오늘의 경제 핵심 테마 (1문장, 30~60자)",
  "keywords": ["키워드1", "키워드2", ...],
  "sentiment": {
    "overall": "positive|neutral|cautious|negative",
    "score": 0.0,
    "rationale": "판단 근거 1문장"
  },
  "investment_ideas": [
    {"sector": "섹터명", "idea": "아이디어 설명", "confidence": "high|medium|low"}
  ],
  "risks": ["리스크1", "리스크2", ...]
}
"""


def _today() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")


def _build_user_prompt(date: str, articles: list[dict]) -> str:
    lines = [f"오늘 날짜: {date}", "수집된 뉴스:", ""]
    for a in articles:
        rank = a.get("rank", "?")
        title = a.get("title", "(제목 없음)")
        summary = a.get("summary", "")
        body_preview = (a.get("body") or "")[:300]
        content = body_preview if body_preview else summary
        lines.append(f"{rank}. {title}")
        if content:
            lines.append(f"   내용: {content}")
        lines.append("")
    lines.append("위 뉴스를 분석하여 지정된 JSON 형식으로 응답하라.")
    return "\n".join(lines)


def analyze_today(retries: int = 2) -> DailyReport | None:
    """오늘 수집된 기사를 OpenAI로 분석하여 DB에 저장."""
    today = _today()

    # 오늘 기사 조회
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM articles WHERE collected_date = ? ORDER BY rank",
            (today,),
        ).fetchall()

    articles = [dict(row) for row in rows]
    if not articles:
        logger.warning("분석할 기사가 없습니다: %s", today)
        return None

    api_key = settings.openai_api_key
    if not api_key:
        logger.error("OPENAI_API_KEY가 설정되지 않았습니다.")
        return None

    user_prompt = _build_user_prompt(today, articles)
    model = settings.openai_model

    # OpenAI API 호출 (재시도 포함)
    raw_response = ""
    last_error = None
    for attempt in range(retries + 1):
        try:
            client = OpenAI(api_key=api_key)
            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.4,
                max_tokens=1500,
            )
            raw_response = completion.choices[0].message.content or ""
            break
        except Exception as e:
            last_error = e
            logger.warning(
                "OpenAI 호출 실패 (attempt %d/%d): %s",
                attempt + 1,
                retries + 1,
                e,
            )
            if attempt < retries:
                import time
                time.sleep(2 ** attempt)
            continue

    if not raw_response:
        logger.error("OpenAI 응답을 받지 못했습니다: %s", last_error)
        return None

    # JSON 파싱
    try:
        parsed = json.loads(raw_response)
    except json.JSONDecodeError as e:
        logger.error("OpenAI 응답 JSON 파싱 실패: %s", e)
        # 파싱 실패 시에도 raw_response는 저장
        parsed = {}

    report = DailyReport(
        report_date=today,
        summary=parsed.get("summary"),
        theme=parsed.get("theme"),
        keywords=parsed.get("keywords"),
        sentiment=parsed.get("sentiment"),
        investment_ideas=parsed.get("investment_ideas"),
        risks=parsed.get("risks"),
        model_used=model,
    )

    # DB 저장
    with get_db() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO daily_reports
                (report_date, summary, theme, keywords, sentiment,
                 investment_ideas, risks, raw_response, model_used)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report.report_date,
                report.summary,
                report.theme,
                json.dumps(report.keywords, ensure_ascii=False) if report.keywords else None,
                json.dumps(report.sentiment.model_dump() if report.sentiment else None, ensure_ascii=False),
                json.dumps(
                    [idea.model_dump() for idea in report.investment_ideas]
                    if report.investment_ideas
                    else None,
                    ensure_ascii=False,
                ),
                json.dumps(report.risks, ensure_ascii=False) if report.risks else None,
                raw_response,
                report.model_used,
            ),
        )

    logger.info("분석 완료: %s, 테마=%s", today, report.theme)
    return report


def get_today_report() -> dict | None:
    """오늘 분석 리포트 조회."""
    today = _today()
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM daily_reports WHERE report_date = ?",
            (today,),
        ).fetchone()

    if not row:
        return None

    report = dict(row)
    # JSON 문자열 → Python 객체로 디시리얼라이즈
    for key in ("keywords", "sentiment", "investment_ideas", "risks"):
        val = report.get(key)
        if val and isinstance(val, str):
            try:
                report[key] = json.loads(val)
            except json.JSONDecodeError:
                pass
    return report
