# 🚀 빠른 시작 가이드

## 1단계: 환경 설정

```bash
# 저장소 클론 (이미 있다면 생략)
git clone <repository-url>
cd document-parse

# 초기 설정 실행
./scripts/setup.sh
```

## 2단계: API 키 설정

```bash
# .env 파일 편집
nano .env

# 또는 vim 사용
vim .env
```

`.env` 파일에서 `UPSTAGE_API_KEY`를 설정하세요:

```
UPSTAGE_API_KEY=your_actual_api_key_here
```

## 3단계: 서비스 시작

```bash
# 자동 실행 (권장)
./scripts/start.sh
```

또는 수동으로:

```bash
# 터미널 1: 백엔드
cd backend
source venv/bin/activate
uvicorn app.main:app --reload

# 터미널 2: 프론트엔드
cd frontend
npm run dev
```

## 4단계: 사용하기

1. 브라우저에서 `http://localhost:3000` 접속
2. PDF 파일 업로드
3. 결과 확인

## 5단계: 서비스 중지

```bash
# 자동 중지
./scripts/stop.sh

# 또는 Ctrl+C
```

## 🔧 문제 해결

### 포트 충돌

```bash
# 포트 8000, 3000 사용 중인 프로세스 확인
lsof -i :8000
lsof -i :3000

# 프로세스 종료
kill -9 <PID>
```

### 의존성 문제

```bash
# 백엔드 재설치
cd backend
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 프론트엔드 재설치
cd frontend
rm -rf node_modules
npm install
```

### API 키 오류

- `.env` 파일에서 `UPSTAGE_API_KEY`가 올바르게 설정되었는지 확인
- API 키가 유효한지 확인
- 백엔드 서버를 재시작

## 📞 도움이 필요하신가요?

- API 문서: http://localhost:8000/docs
- 이슈 생성: GitHub Issues
- 개발 가이드: `docs/DEVELOPMENT.md`
