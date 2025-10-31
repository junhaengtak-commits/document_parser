"""
질문 관리 RESTful API
"""

from fastapi import APIRouter, HTTPException, Path, Query
from typing import Dict, Any, List, Optional
from uuid import uuid4
from datetime import datetime
from pydantic import BaseModel

router = APIRouter(prefix="/questions", tags=["questions"])

# 메모리 내 질문 저장소
questions_store = {}

class Question(BaseModel):
    """질문 모델"""
    text: str
    question_type: str
    max_score: float
    scoring_criteria: List[str]
    options: Optional[List[str]] = None

@router.get("/")
async def list_questions(
    document_id: str = Query(None, description="문서 ID로 필터링"),
    question_type: str = Query(None, description="질문 유형으로 필터링"),
    limit: int = Query(10, ge=1, le=100, description="페이지당 질문 수"),
    offset: int = Query(0, ge=0, description="건너뛸 질문 수")
) -> Dict[str, Any]:
    """
    GET /api/v1/questions/
    질문 목록 조회 (필터링 및 페이지네이션 지원)
    """
    
    try:
        # 필터링
        filtered_questions = list(questions_store.values())
        
        if document_id:
            filtered_questions = [q for q in filtered_questions if q.get("document_id") == document_id]
        
        if question_type:
            filtered_questions = [q for q in filtered_questions if q.get("question_type") == question_type]
        
        # 페이지네이션
        total = len(filtered_questions)
        questions = filtered_questions[offset:offset + limit]
        
        return {
            "status": "success",
            "data": {
                "questions": questions,
                "pagination": {
                    "total": total,
                    "limit": limit,
                    "offset": offset,
                    "has_next": offset + limit < total
                }
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"질문 목록 조회 중 오류 발생: {str(e)}")

@router.get("/{question_id}")
async def get_question(question_id: str = Path(..., description="질문 ID")) -> Dict[str, Any]:
    """
    GET /api/v1/questions/{question_id}
    특정 질문 상세 조회
    """
    
    if question_id not in questions_store:
        raise HTTPException(status_code=404, detail="질문을 찾을 수 없습니다")
    
    question = questions_store[question_id]
    
    return {
        "status": "success",
        "data": question
    }

@router.post("/", status_code=201)
async def create_question(question: Question) -> Dict[str, Any]:
    """
    POST /api/v1/questions/
    새 질문 생성
    """
    
    try:
        question_id = str(uuid4())
        
        question_data = {
            "id": question_id,
            "text": question.text,
            "question_type": question.question_type,
            "max_score": question.max_score,
            "scoring_criteria": question.scoring_criteria,
            "options": question.options,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        questions_store[question_id] = question_data
        
        return {
            "status": "success",
            "message": "질문이 성공적으로 생성되었습니다",
            "data": question_data
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"질문 생성 중 오류 발생: {str(e)}")

@router.put("/{question_id}")
async def update_question(
    question_id: str = Path(..., description="질문 ID"),
    question: Question = None
) -> Dict[str, Any]:
    """
    PUT /api/v1/questions/{question_id}
    질문 수정
    """
    
    if question_id not in questions_store:
        raise HTTPException(status_code=404, detail="질문을 찾을 수 없습니다")
    
    try:
        existing_question = questions_store[question_id]
        
        # 업데이트
        updated_question = {
            **existing_question,
            "text": question.text,
            "question_type": question.question_type,
            "max_score": question.max_score,
            "scoring_criteria": question.scoring_criteria,
            "options": question.options,
            "updated_at": datetime.now().isoformat()
        }
        
        questions_store[question_id] = updated_question
        
        return {
            "status": "success",
            "message": "질문이 성공적으로 수정되었습니다",
            "data": updated_question
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"질문 수정 중 오류 발생: {str(e)}")

@router.delete("/{question_id}", status_code=204)
async def delete_question(question_id: str = Path(..., description="질문 ID")):
    """
    DELETE /api/v1/questions/{question_id}
    질문 삭제
    """
    
    if question_id not in questions_store:
        raise HTTPException(status_code=404, detail="질문을 찾을 수 없습니다")
    
    del questions_store[question_id]
    # 204 No Content 응답

@router.get("/types/")
async def get_question_types() -> Dict[str, Any]:
    """
    GET /api/v1/questions/types/
    사용 가능한 질문 유형 목록 조회
    """
    
    try:
        # 저장된 질문들에서 유형 추출
        types = set()
        for question in questions_store.values():
            if question.get("question_type"):
                types.add(question["question_type"])
        
        return {
            "status": "success",
            "data": {
                "question_types": list(types),
                "total_types": len(types)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"질문 유형 조회 중 오류 발생: {str(e)}")

@router.get("/{question_id}/evaluations")
async def get_question_evaluations(
    question_id: str = Path(..., description="질문 ID"),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0)
) -> Dict[str, Any]:
    """
    GET /api/v1/questions/{question_id}/evaluations
    특정 질문의 평가 결과 조회
    """
    
    if question_id not in questions_store:
        raise HTTPException(status_code=404, detail="질문을 찾을 수 없습니다")
    
    try:
        # 실제로는 evaluations_store에서 조회
        # 여기서는 예시 데이터 반환
        return {
            "status": "success",
            "data": {
                "question_id": question_id,
                "evaluations": [],
                "pagination": {
                    "total": 0,
                    "limit": limit,
                    "offset": offset,
                    "has_next": False
                }
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"질문 평가 조회 중 오류 발생: {str(e)}")
