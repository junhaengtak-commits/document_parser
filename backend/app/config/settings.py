"""
통합 설정 파일
모든 환경 변수와 설정을 한 곳에서 관리
"""

import os
from dotenv import load_dotenv
from pathlib import Path

# .env 파일 로드 (프로젝트 루트에서)
env_path = Path(__file__).parent.parent.parent.parent / ".env"
load_dotenv(env_path)


class Settings:
    """애플리케이션 설정"""

    # === 기본 설정 ===
    APP_NAME: str = "Document Parse API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"

    # === Upstage API 설정 ===
    UPSTAGE_API_KEY: str = os.getenv("UPSTAGE_API_KEY", "your-api-key-here")
    UPSTAGE_BASE_URL: str = "https://api.upstage.ai/v1/document-ai/document-parse"
    USE_UPSTAGE_CACHE_ONLY: bool = (
        os.getenv("USE_UPSTAGE_CACHE_ONLY", "false").lower() == "true"
    )

    # === Ollama LLM 설정 ===
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("LLM_MODEL_NAME", "qwen:4b")
    OLLAMA_TIMEOUT: float = 5400.0

    # === 임베딩 모델 설정 ===
    EMBEDDING_MODEL_NAME: str = os.getenv(
        "EMBEDDING_MODEL_NAME", "intfloat/multilingual-e5-large"
    )

    # === ChromaDB 설정 ===
    CHROMA_DB_PATH: str = "./data/chroma_db"
    EVALUATION_COLLECTION_NAME: str = "evaluation_documents"
    COMPANY_COLLECTION_NAME: str = "company_documents"

    # === 파일 처리 설정 ===
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100MB
    ALLOWED_FILE_TYPES: list = [".pdf", ".docx", ".txt"]
    PDF_PAGE_LIMIT: int = 100

    # === 평가 설정 ===
    LLM_EVALUATION_ATTEMPTS: int = 15
    SIMILARITY_THRESHOLD: float = 0.3
    DEFAULT_SEARCH_RESULTS: int = 3

    # === CORS 설정 ===
    CORS_ORIGINS: list = [
        "http://localhost:3000",  # 개발환경 프론트엔드
        "http://localhost:3001",
        "http://developer.aicar-s.com:48004",  # 운영환경 프론트엔드 (외부 도메인)
        "http://192.168.0.95:48004",  # 운영환경 프론트엔드 (내부 IP)
        "*",  # 개발 편의성을 위해 유지
    ]

    @property
    def is_production(self) -> bool:
        """운영 환경 여부"""
        return not self.DEBUG


# 전역 설정 인스턴스
settings = Settings()
