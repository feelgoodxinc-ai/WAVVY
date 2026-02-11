# 경제 뉴스 분석 대시보드 (Flask)

## 기능
- 오늘자 경제 뉴스 10개 수집 (네이버 뉴스 API 우선, 없으면 구글 뉴스 RSS 폴백)
- 제목/요약 기반 **투자 핵심 키워드 5개** 추출(조사 제거 + 투자 용어 가중치)
- 키워드 클릭 시 해당 키워드 포함 기사만 필터
- (선택) Claude(Anthropic)로 키워드별 **AI 투자 한 줄 평** 생성

## 로컬 실행

```bash
cd /Users/charmingsun/WAVVY
python3 -m pip install -r requirements.txt
python3 app.py
```

접속: `http://127.0.0.1:5000/`

### 네이버 뉴스 API 사용(선택)
```bash
export NAVER_CLIENT_ID="..."
export NAVER_CLIENT_SECRET="..."
python3 app.py
```

### Claude 한 줄 평 사용(선택)
```bash
export ANTHROPIC_API_KEY="..."
# 선택: export ANTHROPIC_MODEL="claude-3-5-sonnet-latest"
python3 app.py
```

## 배포(발행) 예시: Render
1) GitHub에 이 폴더를 업로드
2) Render에서 **New → Web Service** 생성 후 저장소 연결
3) 설정
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `gunicorn app:app`
- **Environment**: Python
4) Environment Variables(필요 시)
- `NAVER_CLIENT_ID`, `NAVER_CLIENT_SECRET`
- `ANTHROPIC_API_KEY`
5) Deploy 후 제공된 URL로 접속

