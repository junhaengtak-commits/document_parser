# API 문서

## 개요

Document Parse API는 PDF 문서에서 질의내용과 배점을 자동으로 추출하는 RESTful API입니다.

## 기본 정보

- **Base URL**: `http://localhost:8000`
- **API 버전**: v1
- **인증**: API Key (Upstage Document Parse)

## 엔드포인트

### 1. 헬스 체크

#### GET /health/

서비스 상태를 확인합니다.

**응답:**

```json
{
  "status": "healthy",
  "message": "Document Parse API is running",
  "version": "1.0.0"
}
```

#### GET /health/ready

서비스 준비 상태를 확인합니다.

**응답:**

```json
{
  "status": "ready",
  "message": "Document Parse API is ready to accept requests"
}
```

### 2. 문서 파싱

#### POST /document-parse/

PDF 문서를 업로드하고 질의내용과 배점을 추출합니다.

**요청:**

- **Content-Type**: `multipart/form-data`
- **Body**:
  - `file` (required): PDF 파일

**응답:**

```json
{
  "success": true,
  "message": "3개의 질문을 성공적으로 추출했습니다.",
  "total_questions": 3,
  "questions": [
    {
      "question_id": "q_10101_1",
      "question_number": "10101",
      "question_text": "정보보안 전담조직이 있는가?",
      "question_type": "checklist",
      "scoring_criteria": [
        {
          "description": "정보화 담당조직과 별도로 중간관리자가 보직된 정보보안 전담조직이 존재한다.",
          "score": 2.0,
          "pattern_used": "korean_numbered"
        }
      ],
      "max_score": 2.0,
      "confidence": 0.95,
      "context": "질문 1",
      "raw_text": "정보보안 전담조직이 있는가?",
      "pattern_used": "document_parse_extraction"
    }
  ],
  "extraction_method": "upstage_document_parse",
  "processing_time": 2.34,
  "file_name": "document.pdf"
}
```

**에러 응답:**

```json
{
  "success": false,
  "message": "Only PDF files are supported",
  "detail": "Only PDF files are supported"
}
```

## 데이터 모델

### Question

| 필드             | 타입   | 설명                                          |
| ---------------- | ------ | --------------------------------------------- |
| question_id      | string | 질문 고유 식별자                              |
| question_number  | string | 문서 내 질문 번호                             |
| question_text    | string | 질문 내용                                     |
| question_type    | enum   | 질문 유형 (checklist, essay, multiple_choice) |
| scoring_criteria | array  | 배점 기준 목록                                |
| max_score        | number | 최고 점수                                     |
| confidence       | number | 추출 신뢰도 (0-1)                             |
| context          | string | 추가 컨텍스트                                 |
| raw_text         | string | 원본 텍스트                                   |
| pattern_used     | string | 사용된 추출 패턴                              |

### ScoringCriteria

| 필드         | 타입   | 설명           |
| ------------ | ------ | -------------- |
| description  | string | 배점 기준 설명 |
| score        | number | 점수           |
| pattern_used | string | 사용된 패턴    |

## 에러 코드

| 코드 | 설명                                              |
| ---- | ------------------------------------------------- |
| 400  | 잘못된 요청 (지원하지 않는 파일 형식, 빈 파일 등) |
| 500  | 서버 내부 오류                                    |

## 사용 예시

### cURL

```bash
curl -X POST "http://localhost:8000/document-parse/" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@document.pdf"
```

### JavaScript

```javascript
const formData = new FormData();
formData.append("file", file);

const response = await fetch("http://localhost:8000/document-parse/", {
  method: "POST",
  body: formData,
});

const result = await response.json();
```

### Python

```python
import requests

with open('document.pdf', 'rb') as f:
    files = {'file': f}
    response = requests.post('http://localhost:8000/document-parse/', files=files)
    result = response.json()
```
