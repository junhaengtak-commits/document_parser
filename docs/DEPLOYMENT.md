# 배포 가이드

## 개요

Document Parse System을 다양한 환경에 배포하는 방법을 설명합니다.

## 배포 옵션

### 1. 로컬 개발 환경

#### 요구사항

- Python 3.8+
- Node.js 18+
- npm 또는 yarn

#### 실행 방법

```bash
# 1. 저장소 클론
git clone <repository-url>
cd document-parse

# 2. 환경 설정
cp env.example .env
# .env 파일에서 UPSTAGE_API_KEY 설정

# 3. 백엔드 실행
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# 4. 프론트엔드 실행 (새 터미널)
cd frontend
npm install
npm run dev
```

#### 자동화 스크립트 사용

```bash
# 개발 환경 자동 시작
./scripts/dev.sh
```

### 2. Docker 환경

#### 요구사항

- Docker
- Docker Compose

#### 실행 방법

```bash
# 1. 환경 설정
cp env.example .env
# .env 파일에서 UPSTAGE_API_KEY 설정

# 2. Docker Compose로 실행
docker-compose up --build

# 3. 프로덕션 환경으로 실행
docker-compose -f docker-compose.prod.yml up --build
```

#### 자동화 스크립트 사용

```bash
# 자동 배포
./scripts/deploy.sh
```

### 3. 클라우드 배포

#### AWS ECS

1. **ECR에 이미지 푸시**

```bash
# 백엔드 이미지 빌드 및 푸시
docker build -t document-parse-backend ./backend
docker tag document-parse-backend:latest <account>.dkr.ecr.<region>.amazonaws.com/document-parse-backend:latest
docker push <account>.dkr.ecr.<region>.amazonaws.com/document-parse-backend:latest

# 프론트엔드 이미지 빌드 및 푸시
docker build -t document-parse-frontend ./frontend
docker tag document-parse-frontend:latest <account>.dkr.ecr.<region>.amazonaws.com/document-parse-frontend:latest
docker push <account>.dkr.ecr.<region>.amazonaws.com/document-parse-frontend:latest
```

2. **ECS 서비스 생성**
   - Task Definition 생성
   - Service 생성
   - Load Balancer 설정

#### Google Cloud Run

1. **이미지 빌드 및 푸시**

```bash
# 백엔드
gcloud builds submit --tag gcr.io/<project-id>/document-parse-backend ./backend

# 프론트엔드
gcloud builds submit --tag gcr.io/<project-id>/document-parse-frontend ./frontend
```

2. **서비스 배포**

```bash
# 백엔드
gcloud run deploy document-parse-backend \
  --image gcr.io/<project-id>/document-parse-backend \
  --platform managed \
  --region asia-northeast1 \
  --allow-unauthenticated

# 프론트엔드
gcloud run deploy document-parse-frontend \
  --image gcr.io/<project-id>/document-parse-frontend \
  --platform managed \
  --region asia-northeast1 \
  --allow-unauthenticated
```

#### Azure Container Instances

1. **이미지 빌드 및 푸시**

```bash
# Azure Container Registry에 로그인
az acr login --name <registry-name>

# 이미지 빌드 및 푸시
az acr build --registry <registry-name> --image document-parse-backend ./backend
az acr build --registry <registry-name> --image document-parse-frontend ./frontend
```

2. **컨테이너 인스턴스 생성**

```bash
# 백엔드
az container create \
  --resource-group <resource-group> \
  --name document-parse-backend \
  --image <registry-name>.azurecr.io/document-parse-backend:latest \
  --ports 8000 \
  --environment-variables UPSTAGE_API_KEY=<api-key>

# 프론트엔드
az container create \
  --resource-group <resource-group> \
  --name document-parse-frontend \
  --image <registry-name>.azurecr.io/document-parse-frontend:latest \
  --ports 3000 \
  --environment-variables NEXT_PUBLIC_API_URL=http://<backend-ip>:8000
```

## 환경 변수

### 필수 변수

| 변수            | 설명                          | 예시      |
| --------------- | ----------------------------- | --------- |
| UPSTAGE_API_KEY | Upstage Document Parse API 키 | sk-xxx... |

### 선택 변수

| 변수                | 설명                          | 기본값                 |
| ------------------- | ----------------------------- | ---------------------- |
| UPSTAGE_BASE_URL    | Upstage API 기본 URL          | https://api.upstage.ai |
| HOST                | 서버 호스트                   | 0.0.0.0                |
| PORT                | 서버 포트                     | 8000                   |
| DEBUG               | 디버그 모드                   | true                   |
| NEXT_PUBLIC_API_URL | 프론트엔드에서 사용할 API URL | http://localhost:8000  |

## 모니터링

### 헬스 체크

```bash
# 백엔드 헬스 체크
curl http://localhost:8000/health

# 프론트엔드 헬스 체크
curl http://localhost:3000
```

### 로그 확인

```bash
# Docker Compose 로그
docker-compose logs -f

# 특정 서비스 로그
docker-compose logs -f backend
docker-compose logs -f frontend
```

### 성능 모니터링

- **백엔드**: FastAPI의 내장 메트릭 사용
- **프론트엔드**: Next.js의 내장 메트릭 사용
- **외부**: Prometheus + Grafana 설정 권장

## 보안 고려사항

1. **API 키 보안**

   - 환경 변수로 관리
   - 프로덕션에서는 시크릿 관리 서비스 사용

2. **CORS 설정**

   - 프로덕션에서는 특정 도메인만 허용

3. **HTTPS 사용**

   - 프로덕션에서는 반드시 HTTPS 사용

4. **리소스 제한**
   - Docker 컨테이너 리소스 제한 설정
   - 파일 업로드 크기 제한

## 트러블슈팅

### 일반적인 문제

1. **API 키 오류**

   - .env 파일 확인
   - API 키 유효성 확인

2. **포트 충돌**

   - 사용 중인 포트 확인
   - 포트 변경

3. **메모리 부족**

   - Docker 리소스 제한 확인
   - 서버 스펙 업그레이드

4. **네트워크 연결 문제**
   - 방화벽 설정 확인
   - DNS 설정 확인

### 로그 분석

```bash
# 에러 로그 필터링
docker-compose logs | grep ERROR

# 특정 시간대 로그
docker-compose logs --since="2024-01-01T00:00:00"
```
