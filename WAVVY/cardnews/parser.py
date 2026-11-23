"""리포트 HTML(본문1~3)을 카드뉴스 슬라이드 데이터로 변환한다.

카드 구성(기본)
  1. 표지        : 날짜 + 헤드라인 요약 3줄
  2~N. 이슈 카드 : 이슈별 제목 / 핵심 팩트 / 왜 중요한가 / 출처
  N+1. 원재료 시세 : 카테고리별 트렌드 (변동 있는 항목 우선)
  N+2. 시사점
  N+3. 마무리     : 참고 자료 + 저장/팔로우 CTA
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup, Tag

MAX_ISSUES = 5
FACT_MAX_CHARS = 210
WHY_MAX_CHARS = 120
NO_NEWS = ("신규 동향 없음",)


@dataclass
class Issue:
    title: str
    facts: list[str]
    why: str
    source: str


@dataclass
class Category:
    name: str
    text: str
    active: bool


@dataclass
class CardDeck:
    date: str
    date_label: str
    weekday: str
    headlines: list[str]
    issues: list[Issue] = field(default_factory=list)
    categories: list[Category] = field(default_factory=list)
    insight: list[str] = field(default_factory=list)
    references: list[str] = field(default_factory=list)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _clip(text: str, limit: int) -> str:
    text = _clean(text)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    # 문장/구 경계에서 자르기
    for sep in (". ", "다. ", ", ", " "):
        idx = cut.rfind(sep)
        if idx > limit * 0.6:
            return cut[: idx + 1].rstrip(" ,") + ("" if sep.startswith(".") or sep.startswith("다") else "…")
    return cut.rstrip() + "…"


def _split_source(text: str) -> tuple[str, str]:
    """'본문 ... — 매체, 2026.11.18' → (본문, '매체, 2026.11.18')"""
    m = re.search(r"\s[—–-]{1,2}\s*([^—–]+?,\s*\d{4}\.\d{1,2}\.\d{1,2}[^—–]*)$", text)
    if m:
        return text[: m.start()].strip(), m.group(1).strip()
    return text.strip(), ""


def _split_facts(text: str) -> list[str]:
    """긴 문단을 2~3개의 짧은 팩트 문장으로 나눈다."""
    text = _clip(text, FACT_MAX_CHARS)
    parts = re.split(r"(?<=[다음함됨]\.)\s+|;\s*|(?<=\)),\s(?=[가-힣A-Za-z]+\s?\d)", text)
    parts = [_clean(p).rstrip(".") for p in parts if _clean(p)]
    if len(parts) > 3:
        parts = parts[:2] + [" ".join(parts[2:])]
    return parts or [text]


def _parse_issues(html: str) -> list[Issue]:
    soup = BeautifulSoup(html or "", "html.parser")
    issues: list[Issue] = []
    for h3 in soup.find_all("h3"):
        title = re.sub(r"^\s*\d+[\.\)]\s*", "", _clean(h3.get_text()))
        body, why = [], ""
        for sib in h3.next_siblings:
            if not isinstance(sib, Tag):
                continue
            if sib.name in ("h2", "h3"):
                break
            if sib.name == "blockquote":
                why = _clean(sib.get_text())
            elif sib.name in ("p", "ul", "ol"):
                body.append(_clean(sib.get_text(" ")))
        text, source = _split_source(" ".join(body))
        why = re.sub(r"^왜 중요한가\s*[:：]\s*", "", why)
        issues.append(Issue(title=title, facts=_split_facts(text), why=_clip(why, WHY_MAX_CHARS), source=source))
        if len(issues) >= MAX_ISSUES:
            break
    return issues


def _section(soup: BeautifulSoup, keyword: str) -> list[Tag]:
    for h2 in soup.find_all("h2"):
        if keyword in h2.get_text():
            out = []
            for sib in h2.next_siblings:
                if isinstance(sib, Tag):
                    if sib.name == "h2":
                        break
                    out.append(sib)
            return out
    return []


def _parse_body2(html: str) -> tuple[list[Category], list[str]]:
    soup = BeautifulSoup(html or "", "html.parser")
    cats: list[Category] = []
    for node in _section(soup, "카테고리"):
        for li in node.find_all("li"):
            strong = li.find("strong")
            name = _clean(strong.get_text()) if strong else ""
            em = li.find("em")
            if em:
                em.decompose()
            full = _clean(li.get_text(" "))
            text = full[len(name):].lstrip(" :：") if name and full.startswith(name) else full
            text = re.sub(r"\s*[—–]\s*$", "", text)
            short_name = re.sub(r"\s*\(.*?\)", "", name)
            active = bool(text) and not any(k in text for k in NO_NEWS)
            cats.append(Category(name=short_name, text=_clip(text, 95) if active else "신규 동향 없음", active=active))
    cats.sort(key=lambda c: not c.active)

    insight: list[str] = []
    for node in _section(soup, "시사점"):
        insight.extend(_clean(s) for s in re.split(r"(?<=다\.)\s+|(?<=\.)\s+(?=[가-힣])", node.get_text(" ")) if _clean(s))
    return cats, insight[:4]


def _parse_refs(html: str) -> list[str]:
    soup = BeautifulSoup(html or "", "html.parser")
    refs = []
    for li in soup.find_all("li"):
        refs.append(_clip(li.get_text(" "), 120))
    return refs[:7]


WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]


def build_deck(report) -> CardDeck:
    from datetime import date as _date

    d = _date.fromisoformat(report.date)
    headlines = [_clean(h) for h in re.split(r"\s+/\s+", report.headline or "") if _clean(h)]
    issues = _parse_issues(report.body1)
    if not headlines:
        headlines = [i.title for i in issues[:3]]
    cats, insight = _parse_body2(report.body2)
    return CardDeck(
        date=report.date,
        date_label=d.strftime("%Y.%m.%d"),
        weekday=WEEKDAYS[d.weekday()],
        headlines=headlines[:3],
        issues=issues,
        categories=cats,
        insight=insight,
        references=_parse_refs(report.body3),
    )
