# WAVVY

경제 뉴스 분석 대시보드 (Economic News Analysis Dashboard).

## Project Overview

Python 웹 애플리케이션으로 한국 경제 뉴스를 수집하고 투자 관련 키워드를 추출하며,
AI를 활용해 투자 인사이트를 생성합니다.

- **Primary language**: Python 3.10+
- **Human language**: Korean (한국어) — 주석, 문자열, UI 모두 한국어
- **Two sub-projects**:
  - `WAVVY/` — Legacy Flask 3.x dashboard (원본)
  - `wavvy-next/` — Next-gen FastAPI MVP (일간 뉴스 수집 + OpenAI 분석)

## Repository Structure

```
/WAVVY (repo root)
├── CLAUDE.md                  # This file
├── WAVVY/                     # Legacy Flask app
│   ├── app.py                 # Flask 단일 파일 백엔드 (542줄)
│   │                            - GET / 단일 라우트
│   │                            - 네이버 뉴스 API + Google RSS 듀얼 소스
│   │                            - 한국어 토크나이저 + 투자 용어 가중 키워드 추출
│   │                            - Claude API 연동 (투자 한 줄 평)
│   ├── templates/index.html   # Jinja2 대시보드 (다크 테마, 인라인 CSS/JS)
│   ├── requirements.txt       # Flask, requests, feedparser, beautifulsoup4, gunicorn
│   ├── README.md              # 한국어 프로젝트 문서
│   ├── eco/eco.html           # 빈 플레이스홀더
│   ├── helloworld.py          # 테스트 스크립트 (관련 없음)
│   ├── practice.py            # 연습 스크립트 (관련 없음)
│   └── index.html             # 독립 HTML 파일 (관련 없음)
│
└── wavvy-next/                # Next-gen FastAPI MVP
    ├── app/
    │   ├── main.py            # FastAPI 앱 팩토리, lifespan
    │   ├── config.py          # pydantic-settings 환경 설정
    │   ├── database.py        # SQLite 연결, 테이블 생성
    │   ├── models/            # Pydantic 모델 (article.py, analysis.py)
    │   ├── services/          # 비즈니스 로직 (collector.py, analyzer.py)
    │   ├── routers/           # FastAPI 라우터 (pages.py, api.py)
    │   └── templates/         # Jinja2 + Tailwind CSS 템플릿
    ├── requirements.txt
    └── .env.example
```

## Legacy App (WAVVY/)

### Environment Variables

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `NAVER_CLIENT_ID` | Naver 소스 사용 시 | — | 네이버 Open API 클라이언트 ID |
| `NAVER_CLIENT_SECRET` | Naver 소스 사용 시 | — | 네이버 Open API 시크릿 |
| `ANTHROPIC_API_KEY` | No (폴백 존재) | — | Claude 한 줄 평용 API 키 |
| `ANTHROPIC_MODEL` | No | `claude-3-5-sonnet-latest` | Claude 모델 |
| `ANTHROPIC_MAX_TOKENS` | No | `80` | Claude 최대 토큰 |
| `NEWS_QUERY` | No | `경제` | 기본 검색 쿼리 |
| `NEWS_SOURCE` | No | auto | `naver` 또는 `google` 강제 |
| `NAVER_SORT` | No | `sim` | 네이버 정렬 (`sim`=정확도, `date`=최신) |

### Running Locally

```bash
cd WAVVY/
python3 -m pip install -r requirements.txt
python3 app.py
# http://127.0.0.1:5000/
```

### Production

```bash
gunicorn app:app
```

### Architecture

- **단일 파일 백엔드**: 모든 로직이 `app.py`에 존재 (블루프린트 없음, 모델 없음)
- **DB 없음**: 상태는 휘발성. Claude 응답만 모듈 레벨 딕셔너리 `_CLAUDE_CACHE`에 캐시 (프로세스 재시작 시 초기화)
- **듀얼 뉴스 소스**: 네이버 API 우선 → Google RSS 폴백. 하나 실패 시 다른 쪽 시도
- **한국어 NLP 파이프라인** (외부 NLP 라이브러리 없음): 정규식 토크나이저 → 불용어 필터 → 조사/어미 제거 → 빈도 카운팅 → 투자 용어 가중 스코어링
- **Claude API**: `requests`로 직접 HTTP POST (`https://api.anthropic.com/v1/messages`). SDK 미사용

### Key Conventions

- 주석과 문자열 리터럴은 한국어 중심
- Python 3.10+ 타입 힌트 사용 (`list[dict]`, `dict[tuple[str, str], str]`)
- 클래스 기반 뷰 없음 — 모두 함수
- HTML 템플릿은 인라인 `<style>`과 `<script>` (외부 CSS/JS 파일 없음)
- CSS 커스텀 프로퍼티(변수)로 테마 관리
- 키워드 클릭 필터는 순수 클라이언트 사이드 JavaScript

### Common Tasks

- **투자 키워드 추가**: `app.py`의 `INVESTMENT_TERMS_KO` set에 추가 (line 20-88)
- **불용어 추가**: `STOPWORDS_KO` 또는 `STOPWORDS_EN` set에 추가
- **Claude 프롬프트 수정**: `claude_investment_one_liner()` 함수의 `system`/`user_msg` 문자열 편집
- **수집 기사 수 변경**: `index()` 내 `fetch_articles()` 호출의 `limit` 파라미터 수정
- **새 라우트 추가**: `app.py`에 `@app.get("/path")` 데코레이터 함수 추가

---

## Next-Gen App (wavvy-next/)

### Environment Variables

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `OPENAI_API_KEY` | Yes | — | OpenAI API 키 |
| `NAVER_CLIENT_ID` | Yes | — | 네이버 Open API 클라이언트 ID |
| `NAVER_CLIENT_SECRET` | Yes | — | 네이버 Open API 시크릿 |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | 분석에 사용할 OpenAI 모델 |
| `DB_PATH` | No | `wavvy.db` | SQLite DB 파일 경로 |

### Running Locally

```bash
cd wavvy-next/
python3 -m pip install -r requirements.txt
cp .env.example .env   # OPENAI_API_KEY 등 설정
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# http://localhost:8000/
```

### Key Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | 오늘 분석 결과 HTML 대시보드 |
| POST | `/crawl` | 네이버 경제 뉴스 상위 10개 수집 → DB 저장 |
| POST | `/analyze` | 오늘 기사 OpenAI 분석 → DB 저장 |
| GET | `/api/today` | 오늘 분석 JSON API |
| GET | `/health` | 헬스체크 |

### DB Schema

- `articles`: 수집된 기사 (collected_date, rank, title, publisher, published_at, url, summary, body, view_count)
- `daily_reports`: AI 분석 결과 (report_date UNIQUE, summary, theme, keywords JSON, sentiment JSON, investment_ideas JSON, risks JSON)

---

## Design Document: 일간 경제 뉴스 인텔리전스 시스템

### (1) 데이터 흐름도

```
[Phase 1: 수집 — /crawl 호출 시]

  +--------+     +-----------+     +-------------+     +----------+
  | Client | --> | FastAPI   | --> | Collector   | --> | SQLite   |
  | (POST  |     | /crawl    |     | Service     |     | articles |
  |  요청) |     |           |     | (Naver API) |     |  테이블  |
  +--------+     +-----------+     +------+------+     +----------+
                                          |
                                          v
                                   +-------------+
                                   | Naver News  |
                                   | Search API  |
                                   | (v1/search/ |
                                   |  news.json) |
                                   +-------------+

[Phase 2: 분석 — /analyze 호출 시]

  +--------+     +-----------+     +-------------+     +----------+
  | Client | --> | FastAPI   | --> | Analyzer    | --> | SQLite   |
  | (POST  |     | /analyze  |     | Service     |     | daily_   |
  |  요청) |     |           |     |             |     | reports  |
  +--------+     +-----------+     +------+------+     +----------+
                                          |
                                   +------v------+
                                   | OpenAI API  |
                                   | (GPT-4o-   |
                                   |  mini)      |
                                   +-------------+

[Phase 3: 표시 — / 접속 시]

  +---------+     +-----------+     +----------+
  | Browser | <-> | FastAPI   | <-> | SQLite   |
  |         |     | GET /     |     | (read)   |
  |         |     | Jinja2 +  |     |          |
  |         |     | Tailwind  |     |          |
  +---------+     +-----------+     +----------+
```

### (2) DB 스키마

```sql
-- 수집된 기사
CREATE TABLE IF NOT EXISTS articles (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    collected_date  TEXT    NOT NULL,         -- "2026-02-12"
    rank            INTEGER,                  -- 결과 내 순위 (1-10)
    title           TEXT    NOT NULL,
    publisher       TEXT,
    published_at    TEXT,                     -- 원본 게시 시각
    url             TEXT    NOT NULL,
    summary         TEXT,                     -- 기사 요약/설명
    body            TEXT,                     -- 본문 (가능한 경우)
    view_count      INTEGER,                 -- 조회수 (API에서 제공 시)
    source          TEXT    DEFAULT 'naver_api',
    created_at      TEXT    DEFAULT (datetime('now')),
    UNIQUE(collected_date, url)
);

-- AI 일간 분석 리포트
CREATE TABLE IF NOT EXISTS daily_reports (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    report_date     TEXT    NOT NULL UNIQUE,  -- "2026-02-12"
    summary         TEXT,                     -- 오늘의 종합 요약
    theme           TEXT,                     -- 오늘의 핵심 테마
    keywords        TEXT,                     -- JSON array: ["금리", "반도체", ...]
    sentiment       TEXT,                     -- JSON: {"overall":"cautious","score":-0.2,"rationale":"..."}
    investment_ideas TEXT,                    -- JSON array
    risks           TEXT,                     -- JSON array
    raw_response    TEXT,                     -- OpenAI 원본 응답 (디버깅용)
    model_used      TEXT,
    created_at      TEXT    DEFAULT (datetime('now'))
);
```

**Postgres 확장 시**: TEXT→VARCHAR, datetime('now')→NOW(), JSON 컬럼→JSONB 타입 변경만 필요.

### (3) API 엔드포인트

| Method | Path | Request | Response | 설명 |
|--------|------|---------|----------|------|
| GET | `/` | — | HTML | 오늘 분석 결과 대시보드 |
| POST | `/crawl` | — | `{"status","articles_count","date"}` | 뉴스 수집 트리거 |
| POST | `/analyze` | — | `{"status","date","theme","keywords"}` | OpenAI 분석 트리거 |
| GET | `/api/today` | — | 전체 분석+기사 JSON | 오늘 데이터 API |
| GET | `/health` | — | `{"status":"ok"}` | 헬스체크 |

### (4) 폴더 구조

```
wavvy-next/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI 앱, 라우터 등록
│   ├── config.py               # Settings (pydantic-settings)
│   ├── database.py             # SQLite 연결, 테이블 생성
│   ├── models/
│   │   ├── __init__.py
│   │   ├── article.py          # Article Pydantic 모델
│   │   └── analysis.py         # DailyReport Pydantic 모델
│   ├── services/
│   │   ├── __init__.py
│   │   ├── collector.py        # 뉴스 수집 (Naver API + 본문 fetch)
│   │   └── analyzer.py         # OpenAI 분석
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── api.py              # /crawl, /analyze, /api/today, /health
│   │   └── pages.py            # GET / (HTML 렌더링)
│   └── templates/
│       └── dashboard.html      # Jinja2 + Tailwind CDN 대시보드
├── requirements.txt
├── .env.example
└── README.md
```

### (5) 작업 순서 (MVP 체크리스트)

**Week 1 — MVP**
- [ ] 폴더 구조 + `requirements.txt` 생성
- [ ] `config.py` — pydantic-settings 환경 설정
- [ ] `database.py` — SQLite 연결 + CREATE TABLE
- [ ] `models/article.py`, `models/analysis.py` — Pydantic 모델
- [ ] `services/collector.py` — 네이버 API 호출 + 본문 fetch + DB 저장
- [ ] `services/analyzer.py` — OpenAI 프롬프트 구성 + JSON 파싱 + DB 저장
- [ ] `routers/api.py` — /crawl, /analyze, /api/today, /health
- [ ] `routers/pages.py` — GET / HTML 대시보드
- [ ] `templates/dashboard.html` — Tailwind CDN 다크 테마 대시보드
- [ ] `main.py` — 앱 팩토리 + 라우터 등록
- [ ] `.env.example` + README
- [ ] 로컬 통합 테스트

**Week 2 — 고도화**
- [ ] APScheduler로 매일 07:00 KST 자동 수집
- [ ] `/api/history?days=7` 히스토리 엔드포인트
- [ ] 날짜 네비게이션 UI
- [ ] 네이버 DataLab Trend API 연동
- [ ] PostgreSQL 마이그레이션 (alembic)
- [ ] pytest 테스트 스위트
- [ ] 에러 핸들링 강화 (재시도 로직)
- [ ] 수집 로그 테이블 + 모니터링
- [ ] Render 배포
- [ ] 모바일 반응형 개선

### 크롤링 리스크 대응

| 접근법 | 리스크 | MVP 적용 |
|--------|--------|----------|
| **네이버 뉴스 검색 API** (sort=sim) | 없음 (공식 API) | **MVP 사용** |
| **직접 스크래핑** (조회수 포함) | robots.txt/ToS 위반 가능 | 미사용 |
| **네이버 DataLab Trend API** | 없음 | Week 2 |
| **RSS 피드** | 없음 | 폴백 옵션 |

MVP에서는 네이버 검색 API의 `sort=sim` (정확도/관련도순)을 인기도 프록시로 사용합니다.
본문 수집은 기사 URL에서 `requests` + `BeautifulSoup`로 시도하되, 실패 시 API의 description을 summary로 저장합니다.
