"""
회사문서 관리 RESTful API
평가받을 회사들의 실적 문서들을 관리
"""

from fastapi import APIRouter, File, UploadFile, HTTPException, Path, Query
from typing import Dict, Any, List, Optional
from uuid import uuid4
from datetime import datetime
from app.services.document_parser import DocumentParserService

router = APIRouter(prefix="/company-documents", tags=["company-documents"])

# 회사문서 전용 저장소
company_documents_store = {}


@router.post("/", status_code=201)
async def create_company_document(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    POST /api/v1/company-documents/
    회사실적문서 업로드 및 파싱 (평가받을 회사의 실적 데이터)
    """

    try:
        print(f"📁 회사문서 업로드 시작: {file.filename}")

        # 문서 ID 생성
        document_id = str(uuid4())

        # 파일 정보 확인
        file_content = await file.read()
        print(f"📊 파일 정보: {len(file_content)}바이트, {file.content_type}")

        # 문서 파싱 (HTML 콘텐츠 추출)
        parser = DocumentParserService()
        parsed_text, success = await parser.parse_document(
            file_content, file.filename, extract_html=True, doc_type="company"
        )

        print(
            f"📄 파싱 결과: 성공={success}, 텍스트길이={len(parsed_text) if parsed_text else 0}"
        )

        if not success or not parsed_text:
            error_msg = f"회사문서 파싱에 실패했습니다: {file.filename}"
            print(f"❌ {error_msg}")
            raise HTTPException(status_code=400, detail=error_msg)

        # 회사문서 정보 저장
        document_info = {
            "id": document_id,
            "filename": file.filename,
            "content_type": file.content_type,
            "size": len(file_content),
            "parsed_text": parsed_text,
            "document_type": "company",  # 👈 명시적 타입
            "status": "parsed",
            "evaluations_count": 0,  # 👈 평가받은 횟수
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }

        company_documents_store[document_id] = document_info

        return {
            "status": "success",
            "message": "회사문서가 성공적으로 업로드되고 파싱되었습니다",
            "data": {
                "id": document_id,
                "filename": file.filename,
                "content_type": file.content_type,
                "size": len(file_content),
                "document_type": "company",
                "parsed_text_length": len(parsed_text),
                "status": "parsed",
                "created_at": document_info["created_at"],
            },
        }

    except HTTPException:
        raise  # HTTPException은 그대로 전달
    except Exception as e:
        error_msg = f"회사문서 처리 중 오류 발생: {str(e)}"
        print(f"❌ {error_msg}")
        print(f"❌ 오류 상세: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=error_msg)


@router.get("/")
async def list_company_documents(
    limit: int = Query(10, ge=1, le=100, description="페이지당 문서 수"),
    offset: int = Query(0, ge=0, description="건너뛸 문서 수"),
    status: Optional[str] = Query(None, description="문서 상태 필터"),
) -> Dict[str, Any]:
    """
    GET /api/v1/company-documents/
    회사문서 목록 조회
    """

    try:
        # 필터링
        filtered_docs = list(company_documents_store.values())

        if status:
            filtered_docs = [doc for doc in filtered_docs if doc["status"] == status]

        # 페이지네이션
        total = len(filtered_docs)
        docs = filtered_docs[offset : offset + limit]

        # 응답 데이터 정리 (parsed_text 제외)
        response_docs = []
        for doc in docs:
            response_doc = {k: v for k, v in doc.items() if k != "parsed_text"}
            response_docs.append(response_doc)

        return {
            "status": "success",
            "data": {
                "company_documents": response_docs,
                "pagination": {
                    "total": total,
                    "limit": limit,
                    "offset": offset,
                    "has_next": offset + limit < total,
                },
            },
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"회사문서 목록 조회 중 오류 발생: {str(e)}"
        )


@router.get("/{document_id}")
async def get_company_document(
    document_id: str = Path(..., description="회사문서 ID"),
) -> Dict[str, Any]:
    """
    GET /api/v1/company-documents/{document_id}
    특정 회사문서 상세 조회
    """

    if document_id not in company_documents_store:
        raise HTTPException(status_code=404, detail="회사문서를 찾을 수 없습니다")

    document = company_documents_store[document_id]

    return {
        "status": "success",
        "data": {
            "id": document["id"],
            "filename": document["filename"],
            "content_type": document["content_type"],
            "size": document["size"],
            "document_type": document["document_type"],
            "status": document["status"],
            "evaluations_count": document["evaluations_count"],
            "parsed_text_length": len(document["parsed_text"]),
            "created_at": document["created_at"],
            "updated_at": document["updated_at"],
        },
    }


@router.get("/{document_id}/content")
async def get_company_document_content(
    document_id: str = Path(..., description="회사문서 ID"),
) -> Dict[str, Any]:
    """
    GET /api/v1/company-documents/{document_id}/content
    회사문서의 파싱된 텍스트 내용 조회
    """

    if document_id not in company_documents_store:
        raise HTTPException(status_code=404, detail="회사문서를 찾을 수 없습니다")

    document = company_documents_store[document_id]

    return {
        "status": "success",
        "data": {
            "id": document["id"],
            "filename": document["filename"],
            "parsed_text": document["parsed_text"],
        },
    }


@router.delete("/{document_id}", status_code=204)
async def delete_company_document(
    document_id: str = Path(..., description="회사문서 ID"),
):
    """
    DELETE /api/v1/company-documents/{document_id}
    회사문서 삭제
    """

    if document_id not in company_documents_store:
        raise HTTPException(status_code=404, detail="회사문서를 찾을 수 없습니다")

    del company_documents_store[document_id]
    # 204 No Content 응답


# 회사명 관련 기능 제거됨 (개인정보 보호)
