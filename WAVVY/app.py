import os
import re
from collections import Counter
from datetime import datetime, timezone

import requests
from flask import Flask, render_template, request

try:
    import feedparser  # type: ignore
except Exception:  # pragma: no cover
    feedparser = None


app = Flask(__name__)

_CLAUDE_CACHE: dict[tuple[str, str], str] = {}


INVESTMENT_TERMS_KO = {
    # 거시/정책
    "금리",
    "기준금리",
    "인하",
    "인상",
    "동결",
    "물가",
    "인플레이션",
    "디플레이션",
    "경기",
    "침체",
    "성장률",
    "고용",
    "실업",
    "무역",
    "수출",
    "수입",
    "관세",
    "재정",
    # FX/원자재
    "환율",
    "달러",
    "엔화",
    "위안",
    "유로",
    "원화",
    "국채",
    "채권",
    "금",
    "은",
    "유가",
    "원유",
    "가스",
    # 섹터/테마
    "반도체",
    "AI",
    "인공지능",
    "전기차",
    "배터리",
    "2차전지",
    "바이오",
    "헬스케어",
    "방산",
    "조선",
    "건설",
    "부동산",
    "리츠",
    "공급망",
    "리쇼어링",
    # 기업/실적
    "실적",
    "매출",
    "영업이익",
    "순이익",
    "가이던스",
    "전망치",
    "주가",
    "밸류에이션",
    "PER",
    "PBR",
    # 시장 구조
    "ETF",
    "선물",
    "옵션",
    "변동성",
    "VIX",
    "유동성",
}


STOPWORDS_KO = {
    "경제",
    "증시",
    "주식",
    "시장",
    "투자",
    "전망",
    "관련",
    "오늘",
    "이번",
    "내년",
    "지난",
    "최근",
    "기자",
    "단독",
    "속보",
    "분석",
    "뉴스",
    "이슈",
    "정부",
    "한국",
    "미국",
    "중국",
    "일본",
    "유럽",
    "대통령",
    "위원회",
    "금융",
    "은행",
    "증권",
    "산업",
    "기업",
    "대표",
    "가능",
    "확인",
    "공개",
    "발표",
    "기준",
    "대비",
    "수준",
    "이상",
    "이하",
    "반면",
    "위해",
    "통해",
    "따라",
    "대한",
    "에서",
    "으로",
    "하고",
    "했다",
    "한다",
}

STOPWORDS_EN = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "this",
    "that",
    "into",
    "over",
    "will",
    "are",
    "was",
    "were",
    "has",
    "have",
    "had",
    "its",
    "their",
    "they",
    "you",
    "your",
    "more",
    "less",
    "than",
    "after",
    "before",
    "amid",
    "says",
    "said",
}


def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"&nbsp;|&quot;|&amp;|&lt;|&gt;|&#39;", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text: str) -> list[str]:
    """
    가벼운(의존성 없는) 토크나이저:
    - 한글 2글자 이상 단어
    - 영문 3글자 이상 단어
    """
    if not text:
        return []
    tokens = re.findall(r"[가-힣]{2,}|[A-Za-z]{3,}", text)
    out: list[str] = []
    for t in tokens:
        if re.fullmatch(r"[A-Za-z]{3,}", t):
            low = t.lower()
            if low in STOPWORDS_EN:
                continue
            out.append(low)
        else:
            if t in STOPWORDS_KO:
                continue
            out.append(t)
    return out


_KO_PARTICLE_SUFFIXES = (
    # 조사/어미(가볍게 제거)
    "은",
    "는",
    "이",
    "가",
    "을",
    "를",
    "에",
    "에서",
    "에게",
    "께",
    "으로",
    "로",
    "과",
    "와",
    "의",
    "도",
    "만",
    "까지",
    "부터",
    "처럼",
    "보다",
    "마다",
    "이나",
    "나",
    "라도",
    "라도",
    "조차",
    "마저",
    "이나마",
)


def normalize_ko_token(token: str) -> str:
    t = (token or "").strip()
    if not t:
        return ""
    # 너무 짧은 토큰은 제거(명사 위주)
    if len(t) < 2:
        return ""
    # 동사/형용사 원형으로 끝나는 경우(…하다/…되다 등) 제외
    if t.endswith("하다") or t.endswith("되다") or t.endswith("됐다") or t.endswith("된다"):
        return ""
    if t.endswith("했다") or t.endswith("한다") or t.endswith("한다면") or t.endswith("하며"):
        return ""

    # 조사 접미(간단 휴리스틱)
    for suf in sorted(_KO_PARTICLE_SUFFIXES, key=len, reverse=True):
        if t.endswith(suf) and len(t) - len(suf) >= 2:
            t = t[: -len(suf)]
            break
    return t


def keyword_score(token: str, count: int) -> float:
    """
    투자 관련 '명사' 위주로 가중치:
    - 사전에 지정한 투자 핵심 용어는 +가중치
    - 너무 일반적인 단어는 제외/감점(Stopwords)
    - 긴 단어는 약간 우대
    """
    if not token:
        return 0.0
    if token in STOPWORDS_KO or token.lower() in STOPWORDS_EN:
        return 0.0

    base = float(count)
    # 길이 보정(너무 길면 과대 방지)
    length_boost = 1.0 + min(0.25, max(0.0, (len(token) - 2) * 0.06))

    # 투자 용어 가중
    invest_boost = 1.0
    if token in INVESTMENT_TERMS_KO:
        invest_boost = 2.2
    # 특정 패턴(예: "금리인하", "반도체업황")도 어느 정도 우대
    if any(k in token for k in ("금리", "환율", "반도체", "공급망", "엔화", "달러", "국채", "유가")):
        invest_boost = max(invest_boost, 1.7)

    return base * length_boost * invest_boost


def extract_top_keywords(articles: list[dict], top_n: int = 5) -> list[dict]:
    text = " ".join(
        f"{a.get('title','')} {a.get('summary','')}"
        for a in articles
        if a.get("title") or a.get("summary")
    )
    tokens = tokenize(text)

    # 한국어 토큰은 조사/어미 제거 후 재집계
    normed: list[str] = []
    for t in tokens:
        if re.fullmatch(r"[가-힣]{2,}", t):
            nt = normalize_ko_token(t)
            if not nt:
                continue
            normed.append(nt)
        else:
            normed.append(t)

    counts = Counter(normed)
    scored = []
    for w, c in counts.items():
        s = keyword_score(w, c)
        if s <= 0:
            continue
        scored.append((w, c, s))

    scored.sort(key=lambda x: (x[2], x[1], len(x[0])), reverse=True)
    top = scored[:top_n]
    return [{"word": w, "count": c, "score": round(s, 2)} for w, c, s in top]


def _pick_evidence_snippets(keyword: str, articles: list[dict], max_items: int = 5) -> list[str]:
    k = (keyword or "").strip()
    if not k:
        return []
    out: list[str] = []
    for a in articles:
        title = (a.get("title") or "").strip()
        summary = (a.get("summary") or "").strip()
        joined = f"{title} {summary}".lower()
        if k.lower() in joined:
            out.append(f"- {title} :: {summary[:180]}")
        if len(out) >= max_items:
            break
    return out


def claude_investment_one_liner(keyword: str, articles: list[dict], query: str) -> str:
    """
    Claude(Anthropic)로 '투자 한 줄 평' 생성.
    - 키가 없으면 규칙 기반 한 줄 평(폴백)
    - 동일한 (오늘 날짜, 키워드, query) 조합은 메모리 캐시
    """
    k = (keyword or "").strip()
    if not k:
        return ""

    day = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")
    cache_key = (f"{day}:{query}", k)
    if cache_key in _CLAUDE_CACHE:
        return _CLAUDE_CACHE[cache_key]

    api_key = (os.getenv("ANTHROPIC_API_KEY") or "").strip()
    if not api_key:
        # 폴백: 과도한 단정 피하고 '체크포인트' 형태
        fallback = f"‘{k}’ 관련 뉴스가 많습니다 — 단기 변동성보다 핵심 지표/정책 발표 타이밍을 체크하세요."
        _CLAUDE_CACHE[cache_key] = fallback
        return fallback

    evidence = _pick_evidence_snippets(k, articles, max_items=5)
    evidence_text = "\n".join(evidence) if evidence else "- (해당 키워드가 포함된 기사 요약이 충분하지 않습니다)"

    model = (os.getenv("ANTHROPIC_MODEL") or "claude-3-5-sonnet-latest").strip()
    max_tokens = int(os.getenv("ANTHROPIC_MAX_TOKENS", "80"))

    system = (
        "너는 금융 뉴스 요약을 기반으로 투자 관점의 '한 줄 평'을 작성하는 분석가다. "
        "과도한 확신/수익 보장 표현은 금지하고, 관찰 포인트(지표/리스크/체크포인트)를 1문장으로 제시하라. "
        "한국어로 작성하고 40자~75자 사이로 유지하라."
    )
    user_msg = (
        f"오늘의 검색 주제: {query}\n"
        f"키워드: {k}\n"
        f"근거(제목/요약):\n{evidence_text}\n\n"
        "출력: 투자 한 줄 평 1문장만."
    )

    try:
        r = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": model,
                "max_tokens": max_tokens,
                "system": system,
                "messages": [{"role": "user", "content": user_msg}],
            },
            timeout=20,
        )
        r.raise_for_status()
        data = r.json()
        text_parts = data.get("content") or []
        # content: [{type:"text", text:"..."}]
        out = ""
        for p in text_parts:
            if isinstance(p, dict) and p.get("type") == "text":
                out += p.get("text", "")
        out = (out or "").strip().replace("\n", " ")
        if not out:
            raise RuntimeError("Empty Claude response")
        _CLAUDE_CACHE[cache_key] = out
        return out
    except Exception:
        fallback = f"‘{k}’ 이슈는 방향성보다 데이터 확인이 우선 — 지표/실적/정책을 함께 보세요."
        _CLAUDE_CACHE[cache_key] = fallback
        return fallback


def fetch_google_rss(query: str, limit: int = 10) -> list[dict]:
    if feedparser is None:
        raise RuntimeError(
            "feedparser가 설치되어 있지 않습니다. requirements.txt의 feedparser를 설치하세요."
        )

    # Google News RSS: 'Top' 성격의 검색 결과(최근 1일)
    url = "https://news.google.com/rss/search"
    params = {
        "q": f"{query} when:1d",
        "hl": "ko",
        "gl": "KR",
        "ceid": "KR:ko",
    }
    r = requests.get(url, params=params, timeout=12)
    r.raise_for_status()

    feed = feedparser.parse(r.text)
    articles: list[dict] = []
    for e in feed.entries[:limit]:
        title = _strip_html(getattr(e, "title", "") or "")
        summary = _strip_html(getattr(e, "summary", "") or "")
        link = getattr(e, "link", "") or ""
        published = getattr(e, "published", "") or getattr(e, "updated", "") or ""

        # Google RSS 제목은 "제목 - 언론사" 형태가 흔함
        source = ""
        if " - " in title:
            maybe_title, maybe_source = title.rsplit(" - ", 1)
            if len(maybe_title) >= 4 and len(maybe_source) <= 30:
                title, source = maybe_title.strip(), maybe_source.strip()

        articles.append(
            {
                "title": title,
                "summary": summary,
                "url": link,
                "source": source,
                "published": published,
            }
        )
    return articles


def fetch_naver_news(query: str, limit: int = 10) -> list[dict]:
    client_id = os.getenv("NAVER_CLIENT_ID", "").strip()
    client_secret = os.getenv("NAVER_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise RuntimeError("NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 환경변수가 필요합니다.")

    url = "https://openapi.naver.com/v1/search/news.json"
    headers = {"X-Naver-Client-Id": client_id, "X-Naver-Client-Secret": client_secret}
    params = {
        "query": query,
        "display": str(limit),
        "start": "1",
        # sim: 정확도(관심도/관련성에 가깝게), date: 최신순
        "sort": os.getenv("NAVER_SORT", "sim"),
    }
    r = requests.get(url, headers=headers, params=params, timeout=12)
    r.raise_for_status()
    data = r.json()

    articles: list[dict] = []
    for it in (data.get("items") or [])[:limit]:
        title = _strip_html(it.get("title", "") or "")
        summary = _strip_html(it.get("description", "") or "")
        url = it.get("originallink") or it.get("link") or ""
        published = it.get("pubDate", "") or ""
        articles.append(
            {
                "title": title,
                "summary": summary,
                "url": url,
                "source": "Naver",
                "published": published,
            }
        )
    return articles


def fetch_articles(query: str, limit: int = 10) -> tuple[str, list[dict]]:
    """
    - NAVER 키가 있으면 Naver Search News API 우선
    - 없으면 Google News RSS로 폴백
    """
    try:
        if os.getenv("NEWS_SOURCE", "").strip().lower() == "naver":
            return "naver", fetch_naver_news(query, limit=limit)
        if os.getenv("NEWS_SOURCE", "").strip().lower() == "google":
            return "google", fetch_google_rss(query, limit=limit)

        client_id = os.getenv("NAVER_CLIENT_ID", "").strip()
        client_secret = os.getenv("NAVER_CLIENT_SECRET", "").strip()
        if client_id and client_secret:
            return "naver", fetch_naver_news(query, limit=limit)
        return "google", fetch_google_rss(query, limit=limit)
    except Exception:
        # 실패하면 반대 소스로 한 번 더 시도
        if os.getenv("NAVER_CLIENT_ID") and os.getenv("NAVER_CLIENT_SECRET"):
            try:
                return "naver", fetch_naver_news(query, limit=limit)
            except Exception:
                return "google", fetch_google_rss(query, limit=limit)
        return "google", fetch_google_rss(query, limit=limit)


@app.get("/")
def index():
    query = (request.args.get("q") or os.getenv("NEWS_QUERY") or "경제").strip()
    source, articles = fetch_articles(query=query, limit=10)
    keywords = extract_top_keywords(articles, top_n=5)
    for kw in keywords:
        kw["one_liner"] = claude_investment_one_liner(kw["word"], articles, query=query)
    now = datetime.now(timezone.utc).astimezone()

    return render_template(
        "index.html",
        query=query,
        source=source,
        keywords=keywords,
        articles=articles,
        generated_at=now.strftime("%Y-%m-%d %H:%M"),
    )


if __name__ == "__main__":
    # 기본: http://127.0.0.1:5000
    app.run(debug=True)
