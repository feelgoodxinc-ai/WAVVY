"""WAVVY Next — FastAPI 앱 팩토리."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import api, pages

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """앱 시작 시 DB 초기화, 종료 시 정리."""
    logger.info("WAVVY Next 시작 — DB 초기화 중...")
    init_db()
    logger.info("DB 초기화 완료.")
    yield
    logger.info("WAVVY Next 종료.")


app = FastAPI(
    title="WAVVY Next",
    description="일간 경제 뉴스 인텔리전스 대시보드",
    version="0.1.0",
    lifespan=lifespan,
)

# 라우터 등록
app.include_router(pages.router)
app.include_router(api.router)
