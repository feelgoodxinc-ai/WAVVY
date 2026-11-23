# 카드뉴스 자동 생성 (Notion → SNS 카드뉴스)

Notion `F&B 데일리 아카이브 > 일자별 리포트` DB에 매일 올라오는 리포트를
인스타그램용 카드뉴스(1080×1350, 4:5) PNG 세트 + 캡션으로 자동 변환합니다.

## 흐름
```
Notion DB (매일 ~08:15 KST 등록)
  → GitHub Actions (매일 08:47 KST)
  → notion_source.py : 오늘 날짜 리포트 조회 (본문1~3 HTML, 헤드라인 요약)
  → parser.py        : 슬라이드 구조로 변환 (요약·문장 분할·길이 제한)
  → templates/deck.html + render.py : HTML 렌더 → Playwright로 슬라이드별 PNG
  → Actions Artifact 로 업로드 (card_01~NN.png, caption.txt, deck.html)
```

## 카드 구성 (기본 7~9장)
| # | 카드 | 소스 |
|---|------|------|
| 1 | 표지 (날짜 + 헤드라인 3개) | 헤드라인 요약 |
| 2~6 | 이슈 카드 (최대 5개: 제목 / 핵심 팩트 / WHY IT MATTERS / 출처) | 본문1 `h3`·`p`·`blockquote` |
| 다음 | 카테고리별 원재료 트렌드 (변동 항목 우선, 무변동은 흐리게) | 본문2 `카테고리별 트렌드 캐치` |
| 다음 | 오늘의 시사점 | 본문2 `시사점` |
| 마지막 | 참고 자료 + 저장/팔로우 CTA | 본문3 |

텍스트가 넘치면 슬라이드별로 글자 크기를 자동 축소(최대 40%)합니다.

## 1회 설정
1. **Notion 통합 생성**: https://www.notion.so/my-integrations → 새 내부 통합 → 시크릿 복사
2. **DB에 통합 연결**: `일자별 리포트` DB 페이지 우측 상단 `⋯ → 연결(Connections)` → 방금 만든 통합 추가
3. **GitHub 저장소 설정** (Settings → Secrets and variables → Actions)
   - Secret `NOTION_TOKEN` : 1번 시크릿
   - Variables(선택) `CARDNEWS_BRAND`(기본 `WAVVY`), `CARDNEWS_HANDLE`(기본 `@wavvy`), `NOTION_DATABASE_ID`
4. 워크플로(`.github/workflows/cardnews.yml`)는 **기본 브랜치(main)에 있어야** 스케줄이 동작합니다.

## 실행
- 자동: 매일 23:47 UTC(08:47 KST). Actions 실행 결과의 Artifacts에서 다운로드
- 수동: Actions → *Daily Card News* → Run workflow (날짜 지정 가능)
- 로컬:
```bash
pip install -r cardnews/requirements.txt && python -m playwright install chromium
NOTION_TOKEN=secret_xxx python -m cardnews.main                 # 오늘
python -m cardnews.main --date 2026-11-23                        # 특정 날짜
python -m cardnews.main --input cardnews/samples/2026-11-23.json # Notion 없이 테스트
```
옵션: `--size square`(1080×1080), `--scale 2`(고해상도), `--html-only`, `--latest`

## 커스터마이징
- 색상/사이즈: `render.py`의 `THEME`, `SIZES`
- 레이아웃/카피(CTA, 표지 문구): `templates/deck.html`, `render.py`의 `render_html`
- 폰트: `cardnews/fonts/Pretendard-Bold.otf` 등을 넣으면 자동 적용(없으면 Noto Sans CJK KR)
- 해시태그/캡션: `main.py`의 `build_caption`
