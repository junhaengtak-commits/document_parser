# Document Parse System

국정원 관리실태 평가지표 문서에서 질의내용과 배점을 자동으로 추출하는 시스템입니다.

## 🏗️ 프로젝트 구조

```
Document parse/
├── backend/                 # FastAPI 백엔드
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py         # FastAPI 애플리케이션
│   │   ├── models/         # 데이터 모델
│   │   ├── services/       # 비즈니스 로직
│   │   ├── api/            # API 엔드포인트
│   │   └── utils/          # 유틸리티 함수
│   ├── requirements.txt    # Python 의존성
│   └── pyproject.toml     # 프로젝트 설정
├── frontend/               # Next.js 프론트엔드
│   ├── app/               # Next.js 13+ App Router
│   ├── components/        # React 컴포넌트
│   ├── lib/              # 유틸리티 함수
│   ├── public/           # 정적 파일
│   ├── package.json      # Node.js 의존성
│   └── next.config.js    # Next.js 설정
├── docs/                 # 문서
├── scripts/              # 실행 스크립트
├── tests/               # 테스트 파일
└── README.md           # 프로젝트 설명
```

## 🚀 빠른 시작

### 1. 자동 실행 (권장)

```bash
# 초기 설정
./scripts/setup.sh

# 서비스 시작
./scripts/start.sh

# 서비스 중지
./scripts/stop.sh
```

### 2. 수동 실행

```bash
# 백엔드 실행 (터미널 1)
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# 프론트엔드 실행 (터미널 2)
cd frontend
npm install
npm run dev
```

## 📋 주요 기능

- **PDF 문서 파싱**: Upstage Document Parse API 활용
- **질의내용 추출**: 정규표현식 및 AI 기반 추출
- **배점 기준 추출**: 구조화된 배점 기준 자동 인식
- **웹 인터페이스**: 직관적인 파일 업로드 및 결과 확인
- **API 제공**: RESTful API로 다른 시스템과 연동 가능

## 🛠️ 기술 스택

### 백엔드

- **FastAPI**: 고성능 Python 웹 프레임워크
- **Pydantic**: 데이터 검증 및 직렬화
- **Upstage Document Parse**: 문서 파싱 API
- **Uvicorn**: ASGI 서버

### 프론트엔드

- **Next.js 13+**: React 기반 풀스택 프레임워크
- **TypeScript**: 타입 안전성
- **Tailwind CSS**: 유틸리티 우선 CSS 프레임워크
- **Shadcn/ui**: 컴포넌트 라이브러리

## 📝 API 문서

API 문서는 백엔드 서버 실행 후 `http://localhost:8000/docs`에서 확인할 수 있습니다.

## 🔧 환경 설정

1. **.env 파일 생성**

```bash
cp env.example .env
```

2. **API 키 설정**

```bash
# .env 파일에서 UPSTAGE_API_KEY 설정
UPSTAGE_API_KEY=your_upstage_api_key_here
```

## 🌐 서비스 URL

- **프론트엔드**: http://localhost:3000
- **백엔드 API**: http://localhost:8000
- **API 문서**: http://localhost:8000/docs

## 🤝 기여하기

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 라이선스

이 프로젝트는 MIT 라이선스 하에 배포됩니다. 자세한 내용은 `LICENSE` 파일을 참조하세요.

## 📞 문의

프로젝트에 대한 문의사항이 있으시면 이슈를 생성해 주세요.
