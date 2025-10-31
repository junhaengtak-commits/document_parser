# 📋 **문서 분리 완료 보고서**

## 🎯 **분리 작업 완료!**

### ✅ **생성된 새로운 API 구조**

```
/api/v1/
├── evaluation-documents/    # 📋 평가기준문서 (질의+배점)
├── company-documents/       # 🏢 회사실적문서들
├── evaluations/            # ⭐ 분리된 평가 로직
├── documents/              # 📄 기존 API (호환용)
├── questions/              # ❓ 질문 관리
└── reports/                # 📊 보고서
```

---

## 🔧 **주요 변경사항**

### 1️⃣ **평가기준문서 API** (`evaluation_documents.py`)

```python
# 새로운 전용 저장소
evaluation_documents_store = {}

# 주요 엔드포인트
POST /api/v1/evaluation-documents/              # 평가기준 업로드
GET /api/v1/evaluation-documents/               # 평가기준 목록
POST /api/v1/evaluation-documents/{id}/questions # 질문 추출
GET /api/v1/evaluation-documents/{id}/questions  # 추출된 질문 조회
```

### 2️⃣ **회사문서 API** (`company_documents.py`)

```python
# 새로운 전용 저장소
company_documents_store = {}

# 주요 엔드포인트
POST /api/v1/company-documents/?company_name=A회사  # 회사문서 업로드
GET /api/v1/company-documents/                     # 회사문서 목록
GET /api/v1/company-documents/companies/list       # 등록된 회사 목록
```

### 3️⃣ **분리된 평가 로직** (`evaluations.py`)

```python
class EvaluationRequest(BaseModel):
    evaluation_document_id: str  # 평가기준문서 ID
    company_document_id: str     # 회사문서 ID

# 새로운 평가 과정
1. 평가기준문서에서 질문 가져오기
2. 회사문서에서만 답 검색 (중요!)
3. LLM으로 정확한 평가 수행
```

---

## 🚨 **해결된 문제**

### ❌ **이전 문제점**

```python
# 잘못된 구조
documents_store = {
    "평가기준.pdf": "정보보안팀이 있는가? 2점",
    "A회사.pdf": "정보보안팀 있음"
}

# 문제: 평가기준문서에서 답을 찾아서 항상 만점!
```

### ✅ **해결된 구조**

```python
# 올바른 분리
evaluation_documents_store = {
    "평가기준.pdf": "정보보안팀이 있는가? 2점"  # 질문 추출용만
}

company_documents_store = {
    "A회사.pdf": "정보보안팀 있음"  # 답 검색용만
}

# 해결: 회사문서에서만 답을 찾아서 정확한 점수!
```

---

## 🎯 **새로운 사용 흐름**

### 📋 **1단계: 평가기준문서 업로드**

```bash
POST /api/v1/evaluation-documents/
→ 평가기준 PDF 업로드
→ document_type: "evaluation"
```

### 🔍 **2단계: 질문 추출**

```bash
POST /api/v1/evaluation-documents/{id}/questions
→ LLM으로 질문+배점 추출
→ questions_extracted: true
```

### 🏢 **3단계: 회사문서들 업로드**

```bash
POST /api/v1/company-documents/?company_name=A회사
POST /api/v1/company-documents/?company_name=B회사
→ 각 회사의 실적 문서 업로드
→ document_type: "company"
```

### ⭐ **4단계: 분리된 평가 실행**

```bash
POST /api/v1/evaluations/
{
    "evaluation_document_id": "평가기준ID",
    "company_document_id": "A회사ID"
}
→ 평가기준의 질문들로 A회사문서만 평가
→ 정확한 점수 산출!
```

### 📊 **5단계: 결과 확인**

```bash
GET /api/v1/reports/{company_document_id}
→ A회사의 정확한 평가 결과
```

---

## 💾 **데이터 구조 변화**

### 📋 **평가기준문서 구조**

```python
{
    "id": "eval-uuid-123",
    "filename": "평가기준.pdf",
    "document_type": "evaluation",      # 👈 새로 추가
    "questions_extracted": true,        # 👈 새로 추가
    "extracted_questions": [...],       # 👈 새로 추가
    "parsed_text": "HTML...",
    "created_at": "2025-01-01T12:00:00"
}
```

### 🏢 **회사문서 구조**

```python
{
    "id": "company-uuid-456",
    "filename": "A회사실적.pdf",
    "document_type": "company",         # 👈 새로 추가
    "company_name": "A회사",            # 👈 새로 추가
    "evaluations_count": 3,             # 👈 새로 추가
    "parsed_text": "실적 내용...",
    "created_at": "2025-01-01T12:00:00"
}
```

### ⭐ **평가 결과 구조**

```python
{
    "id": "eval-result-789",
    "evaluation_document_id": "eval-uuid-123",  # 👈 분리됨
    "company_document_id": "company-uuid-456",  # 👈 분리됨
    "company_name": "A회사",                    # 👈 새로 추가
    "question_number": "10101",
    "question_text": "정보보안팀이 있는가?",
    "score": 2.0,
    "max_score": 2.0,
    "percentage": 100.0
}
```

---

## 🎉 **분리 완료!**

### ✅ **달성된 목표**

1. **정확한 평가**: 회사문서에서만 답 검색
2. **명확한 분리**: 평가기준 vs 회사실적 구분
3. **확장성**: 새로운 평가기준이나 회사 추가 쉬움
4. **데이터 무결성**: 실수로 잘못된 평가 방지

### 🚀 **다음 단계**

- 프론트엔드에서 분리된 API 사용
- 기존 documents API는 호환성을 위해 유지
- 점진적으로 새 API로 마이그레이션

**이제 평가기준문서와 회사문서가 완전히 분리되어 정확한 평가가 가능합니다!** 🎯
