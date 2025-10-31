"""
새로운 FastAPI 메인 애플리케이션
깔끔하게 정리된 구조
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config.settings import settings
from app.api.routes import questions, evaluations, reports, evaluation_documents, company_documents
from app.services.llm_service import llm_service

# 전역 리소스 관리
@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 생명주기 관리"""
    
    print("🚀 애플리케이션 시작 중...")
    
    # 시작 시 초기화
    print("📊 임베딩 모델 로딩 중...")
    # 임베딩 모델은 필요할 때 로드
    print("✅ 초기화 완료")
    
    yield  # 애플리케이션 실행
    
    # 종료 시 정리
    print("🔄 애플리케이션 종료 중...")
    print("✅ 정리 완료")

# FastAPI 앱 생성 (RESTful API 문서화)
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    ## 📄 Document Parse & Question Extraction RESTful API
    
    문서 파싱, 질문 추출, 자동 평가를 위한 완전한 RESTful API 서비스
    
    ### 🎯 주요 기능
    - **Documents**: 문서 업로드, 파싱, 관리
    - **Questions**: 질문 생성, 수정, 조회
    - **Evaluations**: 자동 평가, 점수 계산
    - **Reports**: 평가 보고서, 통계 분석
    
    ### 🔗 API 구조
    - `GET /api/v1/documents/` - 문서 목록
    - `POST /api/v1/documents/` - 문서 업로드
    - `GET /api/v1/questions/` - 질문 목록
    - `POST /api/v1/evaluations/` - 평가 실행
    - `GET /api/v1/reports/{document_id}` - 평가 보고서
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# RESTful API 라우터 등록 (분리된 구조)
app.include_router(evaluation_documents.router, prefix="/api/v1")  # 평가기준문서
app.include_router(company_documents.router, prefix="/api/v1")     # 회사문서
# app.include_router(documents.router, prefix="/api/v1")           # 삭제됨
app.include_router(questions.router, prefix="/api/v1")
app.include_router(evaluations.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")

@app.get("/")
async def root():
    """루트 엔드포인트"""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "status": "healthy"
    }

@app.get("/health")
async def health_check():
    """전체 시스템 상태 확인"""
    
    try:
        llm_status = await llm_service.health_check()
        
        return {
            "status": "healthy",
            "version": settings.APP_VERSION,
            "services": {
                "api": "healthy",
                "llm": "healthy" if llm_status else "unhealthy"
            },
            "config": {
                "llm_model": settings.OLLAMA_MODEL,
                "embedding_model": settings.EMBEDDING_MODEL_NAME,
                "debug": settings.DEBUG
          }
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
