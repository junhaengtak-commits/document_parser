# 개발 가이드

## 개발 환경 설정

### 1. 저장소 클론 및 초기 설정

```bash
# 저장소 클론
git clone <repository-url>
cd document-parse

# 초기 설정 실행
./scripts/setup.sh
```

### 2. 개발 환경 실행

```bash
# 자동화 스크립트 사용
./scripts/dev.sh

# 또는 수동 실행
# 백엔드 (터미널 1)
cd backend
source venv/bin/activate
uvicorn app.main:app --reload

# 프론트엔드 (터미널 2)
cd frontend
npm run dev
```

## 프로젝트 구조

```
Document parse/
├── backend/                 # FastAPI 백엔드
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py         # FastAPI 애플리케이션
│   │   ├── models/         # 데이터 모델
│   │   │   ├── __init__.py
│   │   │   ├── document.py
│   │   │   └── question.py
│   │   ├── services/       # 비즈니스 로직
│   │   │   ├── __init__.py
│   │   │   ├── document_parser.py
│   │   │   └── question_extractor.py
│   │   ├── api/            # API 엔드포인트
│   │   │   ├── __init__.py
│   │   │   ├── document.py
│   │   │   └── health.py
│   │   └── utils/          # 유틸리티 함수
│   ├── tests/              # 테스트 파일
│   ├── requirements.txt    # Python 의존성
│   ├── pyproject.toml     # 프로젝트 설정
│   ├── Dockerfile         # Docker 설정
│   └── env.example        # 환경 변수 예시
├── frontend/               # Next.js 프론트엔드
│   ├── src/
│   │   ├── app/           # Next.js 13+ App Router
│   │   │   ├── page.tsx
│   │   │   └── layout.tsx
│   │   ├── components/    # React 컴포넌트
│   │   │   ├── ui/        # UI 컴포넌트
│   │   │   ├── FileUpload.tsx
│   │   │   └── QuestionResults.tsx
│   │   ├── lib/           # 유틸리티 함수
│   │   │   ├── utils.ts
│   │   │   └── api.ts
│   │   └── types/         # TypeScript 타입
│   │       └── document.ts
│   ├── package.json       # Node.js 의존성
│   ├── next.config.js     # Next.js 설정
│   └── Dockerfile         # Docker 설정
├── docs/                  # 문서
│   ├── API.md
│   ├── DEPLOYMENT.md
│   └── DEVELOPMENT.md
├── scripts/               # 배포/개발 스크립트
│   ├── setup.sh
│   ├── dev.sh
│   └── deploy.sh
├── tests/                 # 통합 테스트
├── docker-compose.yml     # Docker Compose 설정
├── docker-compose.prod.yml # 프로덕션 Docker Compose
├── .gitignore
├── env.example
└── README.md
```

## 개발 워크플로우

### 1. 브랜치 전략

```bash
# 메인 브랜치
main          # 프로덕션 브랜치
develop       # 개발 브랜치

# 기능 브랜치
feature/xxx   # 새로운 기능
bugfix/xxx    # 버그 수정
hotfix/xxx    # 긴급 수정
```

### 2. 커밋 컨벤션

```
<type>(<scope>): <subject>

<body>

<footer>
```

**타입:**

- `feat`: 새로운 기능
- `fix`: 버그 수정
- `docs`: 문서 수정
- `style`: 코드 스타일 변경
- `refactor`: 코드 리팩토링
- `test`: 테스트 추가/수정
- `chore`: 빌드 과정 또는 보조 도구 변경

**예시:**

```
feat(api): add document parsing endpoint

- Add POST /document-parse/ endpoint
- Support PDF file upload
- Return structured question data

Closes #123
```

### 3. Pull Request 프로세스

1. **브랜치 생성**

```bash
git checkout -b feature/new-feature
```

2. **개발 및 커밋**

```bash
git add .
git commit -m "feat: add new feature"
```

3. **푸시 및 PR 생성**

```bash
git push origin feature/new-feature
# GitHub에서 Pull Request 생성
```

4. **코드 리뷰 및 머지**
   - 코드 리뷰 요청
   - 피드백 반영
   - 승인 후 머지

## 코드 스타일

### Python (백엔드)

#### 포맷팅

```bash
# Black 사용
black backend/

# isort 사용
isort backend/
```

#### 린팅

```bash
# flake8 사용
flake8 backend/

# mypy 사용
mypy backend/
```

#### 설정 파일

- `pyproject.toml`: Black, isort, mypy 설정
- `requirements.txt`: 의존성 관리

### TypeScript (프론트엔드)

#### 포맷팅

```bash
# Prettier 사용
npm run format

# ESLint 사용
npm run lint
```

#### 설정 파일

- `package.json`: 스크립트 및 의존성
- `next.config.js`: Next.js 설정
- `tailwind.config.js`: Tailwind CSS 설정

## 테스트

### 백엔드 테스트

```bash
cd backend
source venv/bin/activate

# 단위 테스트
pytest tests/

# 커버리지 포함 테스트
pytest --cov=app tests/

# 특정 테스트 실행
pytest tests/test_document_parser.py
```

### 프론트엔드 테스트

```bash
cd frontend

# 테스트 실행
npm test

# 커버리지 포함 테스트
npm run test:coverage

# E2E 테스트
npm run test:e2e
```

### 통합 테스트

```bash
# Docker Compose로 전체 시스템 테스트
docker-compose up --build
# 테스트 스크립트 실행
```

## 디버깅

### 백엔드 디버깅

1. **로깅 설정**

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

2. **디버거 사용**

```python
import pdb; pdb.set_trace()
```

3. **FastAPI 디버그 모드**

```bash
uvicorn app.main:app --reload --log-level debug
```

### 프론트엔드 디버깅

1. **React Developer Tools** 설치
2. **Next.js 디버그 모드**

```bash
DEBUG=* npm run dev
```

3. **브라우저 개발자 도구** 활용

## 성능 최적화

### 백엔드 최적화

1. **비동기 처리**

```python
async def parse_document(file_content: bytes):
    # 비동기 처리
    pass
```

2. **캐싱**

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def expensive_function():
    pass
```

3. **데이터베이스 최적화** (필요시)
   - 인덱스 설정
   - 쿼리 최적화

### 프론트엔드 최적화

1. **코드 분할**

```typescript
const LazyComponent = lazy(() => import("./LazyComponent"));
```

2. **이미지 최적화**

```typescript
import Image from "next/image";
```

3. **번들 분석**

```bash
npm run analyze
```

## 보안

### 백엔드 보안

1. **입력 검증**

```python
from pydantic import BaseModel, validator

class DocumentRequest(BaseModel):
    file: UploadFile

    @validator('file')
    def validate_file(cls, v):
        if not v.filename.endswith('.pdf'):
            raise ValueError('Only PDF files are allowed')
        return v
```

2. **API 키 보안**

```python
import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    upstage_api_key: str

    class Config:
        env_file = ".env"
```

### 프론트엔드 보안

1. **XSS 방지**

```typescript
// 사용자 입력 이스케이프
const sanitizedInput = DOMPurify.sanitize(userInput);
```

2. **CSRF 보호**

```typescript
// CSRF 토큰 사용
const csrfToken = document.querySelector('meta[name="csrf-token"]');
```

## 모니터링

### 로깅

1. **구조화된 로깅**

```python
import structlog

logger = structlog.get_logger()
logger.info("Document parsed", file_name=file_name, questions_count=len(questions))
```

2. **로그 레벨 설정**

```python
logging.basicConfig(level=logging.INFO)
```

### 메트릭

1. **성능 메트릭**

```python
import time

start_time = time.time()
# 처리 로직
processing_time = time.time() - start_time
```

2. **에러 추적**

```python
try:
    # 처리 로직
    pass
except Exception as e:
    logger.error("Processing failed", error=str(e), exc_info=True)
```

## 배포

### 개발 환경 배포

```bash
./scripts/dev.sh
```

### 프로덕션 배포

```bash
./scripts/deploy.sh
```

### Docker 배포

```bash
# 개발 환경
docker-compose up --build

# 프로덕션 환경
docker-compose -f docker-compose.prod.yml up --build
```
