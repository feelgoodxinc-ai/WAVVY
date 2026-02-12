from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """환경 변수 기반 애플리케이션 설정."""

    # 필수
    openai_api_key: str = ""
    naver_client_id: str = ""
    naver_client_secret: str = ""

    # 선택
    openai_model: str = "gpt-4o-mini"
    db_path: str = "wavvy.db"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
