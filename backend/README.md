# Document Parse Backend

깔끔하게 정리된 문서 파싱 및 질문 추출 백엔드 서비스

## 📁 폴더 구조

```
backend/
├── app/                           # 메인 애플리케이션
│   ├── config/
│   │   └── settings.py           # 통합 설정 관리
│   ├── services/
│   │   ├── llm_service.py        # LLM 서비스 (Ollama)
│   │   ├── question_extractor.py # 질문 추출 서비스
│   │   └── document_parser.py    # 문서 파싱 서비스
│   ├── api/routes/
│   │   └── questions.py          # 질문 추출 API
│   ├── models/                   # 데이터 모델
│   └── main.py                   # FastAPI 앱
├── data/                         # 데이터베이스 및 파일
│   └── chroma_db/               # ChromaDB 벡터 데이터베이스
├── tests/                       # 테스트 파일들
├── archive/                     # 기존 파일들 보관
├── run.py                       # 서버 실행 스크립트
└── requirements.txt             # 패키지 의존성
```

## 🚀 사용법

### 1. 서버 실행

```bash
# 가상환경 활성화
source venv/bin/activate

# 서버 실행
python run.py

# 또는 직접 실행
uvicorn app.main:app --reload
```

### 2. API 엔드포인트

- `GET /` - 루트 엔드포인트
- `GET /health` - 시스템 상태 확인
- `POST /api/v1/questions/extract` - 문서에서 질문 추출
- `GET /api/v1/questions/health` - 질문 추출 서비스 상태

### 3. 질문 추출 API 사용 예제

```bash
# 문서 업로드해서 질문 추출
curl -X POST "http://localhost:8000/api/v1/questions/extract" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@document.pdf"
```

## 🔧 주요 기능

1. **LLM 기반 질문 추출**: Ollama LLM을 사용한 지능형 질문 추출
2. **HTML 파싱 Fallback**: LLM 실패 시 정규식 기반 HTML 파싱
3. **동적 배점 시스템**: 문서에서 배점 기준을 자동 추출
4. **모듈화된 구조**: 각 기능이 독립적인 서비스로 분리
5. **통합 설정 관리**: 모든 환경변수를 한 곳에서 관리

## ⚙️ 설정

`.env` 파일에서 설정 관리:

```env
# Upstage API
UPSTAGE_API_KEY=your-upstage-api-key

# Ollama LLM
OLLAMA_BASE_URL=http://your-gpu-server:11434
LLM_MODEL_NAME=llama3.3:latest

# 기타
DEBUG=False
```

## 🧪 테스트

```bash
# 구조 테스트
python test_new_structure.py

# LLM 점수 매기기 테스트
python tests/test_llm_scoring.py
```

## 📋 주요 개선사항

- ✅ 메인 파일 중복 제거
- ✅ 모듈화된 서비스 구조
- ✅ 통합 설정 관리
- ✅ 불필요한 파일 정리
- ✅ 테스트 파일 정리
- ✅ API 라우터 분리
