"""
평가기준문서 관리 RESTful API
평가 질문과 배점 기준이 포함된 문서들을 관리
"""

from fastapi import APIRouter, File, UploadFile, HTTPException, Path, Query
from typing import Dict, Any, List, Optional
from uuid import uuid4
from datetime import datetime
from app.services.document_parser import DocumentParserService
from app.services.question_extractor import question_extractor

router = APIRouter(prefix="/evaluation-documents", tags=["evaluation-documents"])

# 평가기준문서 전용 저장소
evaluation_documents_store = {}


@router.post("/", status_code=201)
async def create_evaluation_document(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    POST /api/v1/evaluation-documents/
    평가기준문서 업로드 및 파싱 (질의내용+배점 기준)
    """

    try:
        # 문서 ID 생성
        document_id = str(uuid4())

        # 문서 파싱
        parser = DocumentParserService()
        file_content = await file.read()
        parsed_text, success = await parser.parse_document(
            file_content, file.filename, doc_type="evaluation"
        )

        if not success or not parsed_text:
            raise HTTPException(
                status_code=400, detail="평가기준문서 파싱에 실패했습니다"
            )

        # 평가기준문서 정보 저장
        document_info = {
            "id": document_id,
            "filename": file.filename,
            "content_type": file.content_type,
            "size": len(file_content),
            "parsed_text": parsed_text,
            "document_type": "evaluation",  # 👈 명시적 타입
            "status": "parsed",
            "questions_extracted": False,  # 👈 질문 추출 여부
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }

        evaluation_documents_store[document_id] = document_info

        return {
            "status": "success",
            "message": "평가기준문서가 성공적으로 업로드되고 파싱되었습니다",
            "data": {
                "id": document_id,
                "filename": file.filename,
                "content_type": file.content_type,
                "size": len(file_content),
                "document_type": "evaluation",
                "parsed_text_length": len(parsed_text),
                "status": "parsed",
                "created_at": document_info["created_at"],
            },
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"평가기준문서 처리 중 오류 발생: {str(e)}"
        )


@router.get("/")
async def list_evaluation_documents(
    limit: int = Query(10, ge=1, le=100, description="페이지당 문서 수"),
    offset: int = Query(0, ge=0, description="건너뛸 문서 수"),
    status: Optional[str] = Query(None, description="문서 상태 필터"),
) -> Dict[str, Any]:
    """
    GET /api/v1/evaluation-documents/
    평가기준문서 목록 조회
    """

    try:
        # 필터링
        filtered_docs = list(evaluation_documents_store.values())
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
                "evaluation_documents": response_docs,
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
            status_code=500, detail=f"평가기준문서 목록 조회 중 오류 발생: {str(e)}"
        )


@router.get("/{document_id}")
async def get_evaluation_document(
    document_id: str = Path(..., description="평가기준문서 ID"),
) -> Dict[str, Any]:
    """
    GET /api/v1/evaluation-documents/{document_id}
    특정 평가기준문서 상세 조회
    """

    if document_id not in evaluation_documents_store:
        raise HTTPException(status_code=404, detail="평가기준문서를 찾을 수 없습니다")

    document = evaluation_documents_store[document_id]

    return {
        "status": "success",
        "data": {
            "id": document["id"],
            "filename": document["filename"],
            "content_type": document["content_type"],
            "size": document["size"],
            "document_type": document["document_type"],
            "status": document["status"],
            "questions_extracted": document["questions_extracted"],
            "parsed_text_length": len(document["parsed_text"]),
            "created_at": document["created_at"],
            "updated_at": document["updated_at"],
        },
    }


@router.post("/{document_id}/questions", status_code=201)
async def extract_questions_from_evaluation_document(
    document_id: str = Path(..., description="평가기준문서 ID"),
) -> Dict[str, Any]:
    """
    POST /api/v1/evaluation-documents/{document_id}/questions
    평가기준문서에서 질문과 배점 기준 추출
    """

    if document_id not in evaluation_documents_store:
        raise HTTPException(status_code=404, detail="평가기준문서를 찾을 수 없습니다")

    try:
        document = evaluation_documents_store[document_id]
        parsed_text = document["parsed_text"]

        # 질문 추출 (LLM + HTML 파싱 fallback)
        questions = await question_extractor.extract_questions(parsed_text)

        # 추출된 질문들을 문서에 저장
        document["extracted_questions"] = questions
        document["questions_extracted"] = True
        document["updated_at"] = datetime.now().isoformat()

        evaluation_documents_store[document_id] = document

        return {
            "status": "success",
            "message": f"평가기준 질문 추출 완료: {len(questions)}개 문항",
            "data": {
                "document_id": document_id,
                "document_type": "evaluation",
                "questions": questions,
                "total_questions": len(questions),
                "extracted_at": datetime.now().isoformat(),
            },
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"질문 추출 중 오류 발생: {str(e)}")


@router.get("/{document_id}/questions")
async def get_evaluation_questions(
    document_id: str = Path(..., description="평가기준문서 ID"),
) -> Dict[str, Any]:
    """
    GET /api/v1/evaluation-documents/{document_id}/questions
    평가기준문서의 추출된 질문들 조회
    """

    if document_id not in evaluation_documents_store:
        raise HTTPException(status_code=404, detail="평가기준문서를 찾을 수 없습니다")

    document = evaluation_documents_store[document_id]

    if not document["questions_extracted"]:
        raise HTTPException(
            status_code=400,
            detail="질문이 아직 추출되지 않았습니다. 먼저 질문 추출을 실행해주세요.",
        )

    return {
        "status": "success",
        "data": {
            "document_id": document_id,
            "document_type": "evaluation",
            "questions": document.get("extracted_questions", []),
            "total_questions": len(document.get("extracted_questions", [])),
            "extracted_at": document["updated_at"],
        },
    }


@router.delete("/{document_id}", status_code=204)
async def delete_evaluation_document(
    document_id: str = Path(..., description="평가기준문서 ID"),
):
    """
    DELETE /api/v1/evaluation-documents/{document_id}
    평가기준문서 삭제
    """

    if document_id not in evaluation_documents_store:
        raise HTTPException(status_code=404, detail="평가기준문서를 찾을 수 없습니다")

    del evaluation_documents_store[document_id]
    # 204 No Content 응답
