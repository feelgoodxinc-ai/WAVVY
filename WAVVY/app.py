import json
import os
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests
from flask import Flask, abort, render_template, request

try:
    import feedparser  # type: ignore
except Exception:  # pragma: no cover
    feedparser = None


app = Flask(__name__)

_CLAUDE_CACHE: dict[tuple[str, str], str] = {}

DATA_DIR = Path(__file__).parent / "data"


FNB_TERMS_KO = {
    # 업태
    "외식업", "레스토랑", "카페", "베이커리", "바", "이자카야", "비스트로",
    "브런치", "오마카세", "다이닝", "파인다이닝", "캐주얼다이닝", "주점",
    # 트렌드
    "팝업", "팝업스토어", "푸드테크", "배달", "로컬", "비건", "채식",
    "유기농", "스페셜티", "로스터리", "내추럴와인", "소믈리에", "발효",
    # 운영
    "셰프", "창업", "폐업", "임대료", "프랜차이즈", "독립", "매장",
    # 음료
    "커피", "와인", "칵테일", "주류", "음료", "막걸리", "사케",
    # 행사/지표
    "미슐랭", "오픈", "신메뉴", "예약", "코스",
    # 플랫폼
    "배달의민족", "쿠팡이츠", "요기요",
}

STOPWORDS_KO = {
    "관련", "오늘", "이번", "내년", "지난", "최근", "기자", "단독", "속보",
    "분석", "뉴스", "이슈", "정부", "한국", "미국", "중국", "일본", "유럽",
    "대통령", "위원회", "기업", "대표", "가능", "확인", "공개", "발표",
    "기준", "대비", "수준", "이상", "이하", "반면", "위해", "통해", "따라",
    "대한", "에서", "으로", "하고", "했다", "한다", "음식", "식품",
}

STOPWORDS_EN = {
    "the", "and", "for", "with", "from", "this", "that", "into", "over",
    "will", "are", "was", "were", "has", "have", "had", "its", "their",
    "they", "you", "your", "more", "less", "than", "after", "before",
    "amid", "says", "said",
}


def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"&nbsp;|&quot;|&amp;|&lt;|&gt;|&#39;", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text: str) -> list[str]:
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
    "은", "는", "이", "가", "을", "를", "에", "에서", "에게", "께",
    "으로", "로", "과", "와", "의", "도", "만", "까지", "부터", "처럼",
    "보다", "마다", "이나", "나", "라도", "조차", "마저", "이나마",
)


def normalize_ko_token(token: str) -> str:
    t = (token or "").strip()
    if not t or len(t) < 2:
        return ""
    if t.endswith("하다") or t.endswith("되다") or t.endswith("됐다") or t.endswith("된다"):
        return ""
    if t.endswith("했다") or t.endswith("한다") or t.endswith("하며"):
        return ""
    for suf in sorted(_KO_PARTICLE_SUFFIXES, key=len, reverse=True):
        if t.endswith(suf) and len(t) - len(suf) >= 2:
            t = t[: -len(suf)]
            break
    return t


def keyword_score(token: str, count: int) -> float:
    if not token:
        return 0.0
    if token in STOPWORDS_KO or token.lower() in STOPWORDS_EN:
        return 0.0

    base = float(count)
    length_boost = 1.0 + min(0.25, max(0.0, (len(token) - 2) * 0.06))

    fnb_boost = 1.0
    if token in FNB_TERMS_KO:
        fnb_boost = 2.2
    if any(k in token for k in ("카페", "레스토랑", "배달", "외식", "커피", "와인", "셰프", "팝업", "오마카세", "베이커리")):
        fnb_boost = max(fnb_boost, 1.7)

    return base * length_boost * fnb_boost


def extract_top_keywords(articles: list[dict], top_n: int = 5) -> list[dict]:
    text = " ".join(
        f"{a.get('title', '')} {a.get('summary', '')}"
        for a in articles
        if a.get("title") or a.get("summary")
    )
    tokens = tokenize(text)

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
        if k.lower() in f"{title} {summary}".lower():
            out.append(f"- {title} :: {summary[:180]}")
        if len(out) >= max_items:
            break
    return out


def claude_fnb_one_liner(keyword: str, articles: list[dict], query: str) -> str:
    k = (keyword or "").strip()
    if not k:
        return ""

    day = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")
    cache_key = (f"{day}:{query}", k)
    if cache_key in _CLAUDE_CACHE:
        return _CLAUDE_CACHE[cache_key]

    api_key = (os.getenv("ANTHROPIC_API_KEY") or "").strip()
    if not api_key:
        fallback = f"'{k}' 관련 움직임이 포착됩니다 — 업계 맥락과 함께 읽어볼 만합니다."
        _CLAUDE_CACHE[cache_key] = fallback
        return fallback

    evidence = _pick_evidence_snippets(k, articles, max_items=5)
    evidence_text = "\n".join(evidence) if evidence else "- (해당 키워드 관련 기사 요약이 충분하지 않습니다)"

    model = (os.getenv("ANTHROPIC_MODEL") or "claude-3-5-sonnet-latest").strip()
    max_tokens = int(os.getenv("ANTHROPIC_MAX_TOKENS", "90"))

    system = (
        "너는 F&B(외식업) 전문 독립 미디어 에디터다. "
        "뉴스를 바탕으로 외식업 트렌드 관점의 '에디터 한 줄 평'을 작성한다. "
        "과도한 단정·홍보성 표현은 피하고, 업계 인사이트나 체크포인트를 1문장으로 제시하라. "
        "한국어로 작성하고 40자~80자 사이로 유지하라."
    )
    user_msg = (
        f"검색 주제: {query}\n"
        f"키워드: {k}\n"
        f"근거(제목/요약):\n{evidence_text}\n\n"
        "출력: 에디터 한 줄 평 1문장만."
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
        out = ""
        for p in (data.get("content") or []):
            if isinstance(p, dict) and p.get("type") == "text":
                out += p.get("text", "")
        out = (out or "").strip().replace("\n", " ")
        if not out:
            raise RuntimeError("empty response")
        _CLAUDE_CACHE[cache_key] = out
        return out
    except Exception:
        fallback = f"'{k}' 흐름은 단기 화제보다 구조적 변화 여부를 먼저 살펴볼 것."
        _CLAUDE_CACHE[cache_key] = fallback
        return fallback


def fetch_google_rss(query: str, limit: int = 10) -> list[dict]:
    if feedparser is None:
        raise RuntimeError("feedparser가 설치되어 있지 않습니다.")

    url = "https://news.google.com/rss/search"
    params = {"q": f"{query} when:3d", "hl": "ko", "gl": "KR", "ceid": "KR:ko"}
    r = requests.get(url, params=params, timeout=12)
    r.raise_for_status()

    feed = feedparser.parse(r.text)
    articles: list[dict] = []
    for e in feed.entries[:limit]:
        title = _strip_html(getattr(e, "title", "") or "")
        summary = _strip_html(getattr(e, "summary", "") or "")
        link = getattr(e, "link", "") or ""
        published = getattr(e, "published", "") or getattr(e, "updated", "") or ""

        source = ""
        if " - " in title:
            maybe_title, maybe_source = title.rsplit(" - ", 1)
            if len(maybe_title) >= 4 and len(maybe_source) <= 30:
                title, source = maybe_title.strip(), maybe_source.strip()

        articles.append({
            "title": title, "summary": summary, "url": link,
            "source": source, "published": published,
        })
    return articles


def fetch_naver_news(query: str, limit: int = 10) -> list[dict]:
    client_id = os.getenv("NAVER_CLIENT_ID", "").strip()
    client_secret = os.getenv("NAVER_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise RuntimeError("NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 환경변수가 필요합니다.")

    url = "https://openapi.naver.com/v1/search/news.json"
    headers = {"X-Naver-Client-Id": client_id, "X-Naver-Client-Secret": client_secret}
    params = {"query": query, "display": str(limit), "start": "1", "sort": os.getenv("NAVER_SORT", "sim")}
    r = requests.get(url, headers=headers, params=params, timeout=12)
    r.raise_for_status()
    data = r.json()

    articles: list[dict] = []
    for it in (data.get("items") or [])[:limit]:
        title = _strip_html(it.get("title", "") or "")
        summary = _strip_html(it.get("description", "") or "")
        pub_url = it.get("originallink") or it.get("link") or ""
        published = it.get("pubDate", "") or ""
        articles.append({
            "title": title, "summary": summary, "url": pub_url,
            "source": "Naver", "published": published,
        })
    return articles


def fetch_articles(query: str, limit: int = 10) -> tuple[str, list[dict]]:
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
        if os.getenv("NAVER_CLIENT_ID") and os.getenv("NAVER_CLIENT_SECRET"):
            try:
                return "naver", fetch_naver_news(query, limit=limit)
            except Exception:
                return "google", fetch_google_rss(query, limit=limit)
        return "google", fetch_google_rss(query, limit=limit)


def load_stores() -> list[dict]:
    path = DATA_DIR / "stores.json"
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []


@app.get("/")
def index():
    query = (request.args.get("q") or os.getenv("NEWS_QUERY") or "외식업 트렌드").strip()
    source, articles = fetch_articles(query=query, limit=10)
    keywords = extract_top_keywords(articles, top_n=5)
    for kw in keywords:
        kw["one_liner"] = claude_fnb_one_liner(kw["word"], articles, query=query)
    spotlight_stores = load_stores()[:3]
    now = datetime.now(timezone.utc).astimezone()

    return render_template(
        "index.html",
        query=query,
        source=source,
        keywords=keywords,
        articles=articles,
        spotlight_stores=spotlight_stores,
        generated_at=now.strftime("%Y-%m-%d %H:%M"),
    )


@app.get("/stores")
def stores_page():
    stores = load_stores()
    return render_template("stores.html", stores=stores)


@app.get("/stores/<slug>")
def store_detail(slug: str):
    stores = load_stores()
    store = next((s for s in stores if s.get("slug") == slug), None)
    if not store:
        abort(404)
    return render_template("store_detail.html", store=store)


if __name__ == "__main__":
    app.run(debug=True)
