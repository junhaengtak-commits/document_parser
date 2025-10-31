# 📚 RESTful API 사용 가이드

완전한 RESTful 방식으로 재구성된 Document Parse API 가이드입니다.

## 🎯 **API 개요**

### 🔗 **기본 URL**

```
http://localhost:8000/api/v1/
```

### 📋 **리소스 구조**

```
/api/v1/
├── documents/          # 문서 관리
├── questions/          # 질문 관리
├── evaluations/        # 평가 관리
└── reports/           # 보고서 관리
```

---

## 📄 **1. Documents API**

### 📤 **문서 업로드**

```bash
POST /api/v1/documents/
curl -X POST "http://localhost:8000/api/v1/documents/" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@document.pdf"

# 응답 예시
{
  "status": "success",
  "message": "문서가 성공적으로 업로드되고 파싱되었습니다",
  "data": {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "filename": "document.pdf",
    "content_type": "application/pdf",
    "size": 156789,
    "parsed_text_length": 15678,
    "status": "parsed",
    "created_at": "2025-01-01T12:00:00"
  }
}
```

### 📋 **문서 목록 조회**

```bash
GET /api/v1/documents/
curl "http://localhost:8000/api/v1/documents/?limit=10&offset=0"

# 응답 예시
{
  "status": "success",
  "data": {
    "documents": [
      {
        "id": "123e4567-e89b-12d3-a456-426614174000",
        "filename": "document.pdf",
        "status": "parsed",
        "created_at": "2025-01-01T12:00:00"
      }
    ],
    "pagination": {
      "total": 1,
      "limit": 10,
      "offset": 0,
      "has_next": false
    }
  }
}
```

### 📄 **문서 상세 조회**

```bash
GET /api/v1/documents/{document_id}
curl "http://localhost:8000/api/v1/documents/123e4567-e89b-12d3-a456-426614174000"
```

### 📝 **문서 내용 조회**

```bash
GET /api/v1/documents/{document_id}/content
curl "http://localhost:8000/api/v1/documents/123e4567-e89b-12d3-a456-426614174000/content"
```

### 🔄 **문서에서 질문 추출**

```bash
POST /api/v1/documents/{document_id}/questions
curl -X POST "http://localhost:8000/api/v1/documents/123e4567-e89b-12d3-a456-426614174000/questions"
```

### 🗑️ **문서 삭제**

```bash
DELETE /api/v1/documents/{document_id}
curl -X DELETE "http://localhost:8000/api/v1/documents/123e4567-e89b-12d3-a456-426614174000"
```

---

## ❓ **2. Questions API**

### 📋 **질문 목록 조회**

```bash
GET /api/v1/questions/
curl "http://localhost:8000/api/v1/questions/?limit=10&offset=0"

# 필터링 예시
curl "http://localhost:8000/api/v1/questions/?document_id=123e4567&question_type=객관식"
```

### ➕ **질문 생성**

```bash
POST /api/v1/questions/
curl -X POST "http://localhost:8000/api/v1/questions/" \
     -H "Content-Type: application/json" \
     -d '{
       "text": "정보보안 전담조직이 있는가?",
       "question_type": "체크리스트",
       "max_score": 2.0,
       "scoring_criteria": ["0점: 없음", "1점: 부분적", "2점: 완전함"],
       "options": null
     }'
```

### 📄 **질문 상세 조회**

```bash
GET /api/v1/questions/{question_id}
curl "http://localhost:8000/api/v1/questions/456e7890-e89b-12d3-a456-426614174001"
```

### ✏️ **질문 수정**

```bash
PUT /api/v1/questions/{question_id}
curl -X PUT "http://localhost:8000/api/v1/questions/456e7890-e89b-12d3-a456-426614174001" \
     -H "Content-Type: application/json" \
     -d '{
       "text": "수정된 질문 내용",
       "question_type": "체크리스트",
       "max_score": 3.0,
       "scoring_criteria": ["0점: 없음", "1점: 부분적", "2점: 완전함", "3점: 우수함"]
     }'
```

### 🗑️ **질문 삭제**

```bash
DELETE /api/v1/questions/{question_id}
curl -X DELETE "http://localhost:8000/api/v1/questions/456e7890-e89b-12d3-a456-426614174001"
```

### 📊 **질문 유형 목록**

```bash
GET /api/v1/questions/types/
curl "http://localhost:8000/api/v1/questions/types/"
```

---

## ⭐ **3. Evaluations API**

### 🎯 **평가 실행**

```bash
POST /api/v1/evaluations/
curl -X POST "http://localhost:8000/api/v1/evaluations/" \
     -H "Content-Type: application/json" \
     -d '{
       "document_id": "123e4567-e89b-12d3-a456-426614174000",
       "question_id": "456e7890-e89b-12d3-a456-426614174001",
       "company_text": "우리 회사는 전담 정보보안팀이 있습니다.",
       "question_text": "정보보안 전담조직이 있는가?",
       "scoring_criteria": ["0점: 없음", "1점: 부분적", "2점: 완전함"]
     }'

# 응답 예시
{
  "status": "success",
  "message": "평가가 성공적으로 완료되었습니다",
  "data": {
    "id": "789e0123-e89b-12d3-a456-426614174002",
    "score": 2.0,
    "max_score": 2.0,
    "percentage": 100.0,
    "status": "completed"
  }
}
```

### 📋 **평가 목록 조회**

```bash
GET /api/v1/evaluations/
curl "http://localhost:8000/api/v1/evaluations/?limit=10&offset=0"

# 필터링 예시
curl "http://localhost:8000/api/v1/evaluations/?document_id=123e4567"
```

### 📄 **평가 상세 조회**

```bash
GET /api/v1/evaluations/{evaluation_id}
curl "http://localhost:8000/api/v1/evaluations/789e0123-e89b-12d3-a456-426614174002"
```

### 🚀 **배치 평가**

```bash
POST /api/v1/evaluations/batch
curl -X POST "http://localhost:8000/api/v1/evaluations/batch" \
     -H "Content-Type: application/json" \
     -d '[
       {
         "document_id": "123e4567",
         "question_id": "456e7890",
         "company_text": "회사 설명 1",
         "question_text": "질문 1",
         "scoring_criteria": ["0점", "1점", "2점"]
       },
       {
         "document_id": "123e4567",
         "question_id": "456e7891",
         "company_text": "회사 설명 2",
         "question_text": "질문 2",
         "scoring_criteria": ["0점", "1점", "2점"]
       }
     ]'
```

---

## 📊 **4. Reports API**

### 📋 **보고서 목록**

```bash
GET /api/v1/reports/
curl "http://localhost:8000/api/v1/reports/?limit=10&offset=0"
```

### 📄 **문서별 상세 보고서**

```bash
GET /api/v1/reports/{document_id}
curl "http://localhost:8000/api/v1/reports/123e4567-e89b-12d3-a456-426614174000"

# 응답 예시
{
  "status": "success",
  "data": {
    "document": {
      "id": "123e4567",
      "filename": "document.pdf"
    },
    "summary": {
      "total_questions": 10,
      "total_score": 85.0,
      "total_max_score": 100.0,
      "average_percentage": 85.0,
      "grade": "B"
    },
    "score_distribution": {
      "excellent": 3,
      "good": 5,
      "fair": 2,
      "poor": 0
    },
    "question_results": [...]
  }
}
```

### 📈 **전체 통계**

```bash
GET /api/v1/reports/stats/overview
curl "http://localhost:8000/api/v1/reports/stats/overview"
```

---

## 🔧 **5. 시스템 엔드포인트**

### 🏥 **헬스체크**

```bash
GET /health
curl "http://localhost:8000/health"
```

### 📚 **API 문서**

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 🎯 **6. 전체 워크플로우 예시**

```bash
# 1. 문서 업로드
DOCUMENT_ID=$(curl -X POST "http://localhost:8000/api/v1/documents/" \
  -F "file=@document.pdf" | jq -r '.data.id')

# 2. 질문 추출
curl -X POST "http://localhost:8000/api/v1/documents/$DOCUMENT_ID/questions"

# 3. 질문 목록 조회
QUESTION_ID=$(curl "http://localhost:8000/api/v1/questions/?document_id=$DOCUMENT_ID" \
  | jq -r '.data.questions[0].id')

# 4. 평가 실행
EVALUATION_ID=$(curl -X POST "http://localhost:8000/api/v1/evaluations/" \
  -H "Content-Type: application/json" \
  -d "{
    \"document_id\": \"$DOCUMENT_ID\",
    \"question_id\": \"$QUESTION_ID\",
    \"company_text\": \"우리 회사 설명...\",
    \"question_text\": \"질문 내용\",
    \"scoring_criteria\": [\"0점\", \"1점\", \"2점\"]
  }" | jq -r '.data.id')

# 5. 보고서 생성
curl "http://localhost:8000/api/v1/reports/$DOCUMENT_ID"
```

---

## ✨ **RESTful 설계 원칙**

### ✅ **준수된 원칙들**

- **리소스 중심**: 명사 기반 URL (`/documents`, `/questions`)
- **HTTP 메서드**: GET(조회), POST(생성), PUT(수정), DELETE(삭제)
- **상태 코드**: 200(성공), 201(생성), 204(삭제), 404(미발견), 500(오류)
- **페이지네이션**: `limit`, `offset` 지원
- **필터링**: 쿼리 파라미터로 필터링
- **일관된 응답**: 모든 API가 동일한 형태의 JSON 응답
- **하이퍼미디어**: 관련 리소스 간 연결 (예: 문서 → 질문)

### 🎯 **장점**

- **직관적**: URL만 봐도 기능을 알 수 있음
- **확장성**: 새로운 리소스 추가가 쉬움
- **표준화**: RESTful 표준을 따름
- **문서화**: 자동 Swagger 문서 생성
- **테스트**: 각 엔드포인트 독립적 테스트 가능
