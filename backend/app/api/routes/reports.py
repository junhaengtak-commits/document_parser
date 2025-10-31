"""
보고서 관리 RESTful API
"""

from fastapi import APIRouter, HTTPException, Path, Query
from typing import Dict, Any, List
from datetime import datetime
from app.api.routes.evaluation_documents import evaluation_documents_store
from app.api.routes.company_documents import company_documents_store
from app.api.routes.questions import questions_store
from app.api.routes.evaluations import evaluations_store

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/")
async def list_reports(
    document_id: str = Query(None, description="문서 ID로 필터링"),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0)
) -> Dict[str, Any]:
    """
    GET /api/v1/reports/
    보고서 목록 조회 (문서별 평가 요약)
    """
    
    try:
        reports = []
        
        # 평가기준 문서와 회사 문서 통합
        all_documents = []
        all_documents.extend(list(evaluation_documents_store.values()))
        all_documents.extend(list(company_documents_store.values()))
        
        if document_id:
            all_documents = [doc for doc in all_documents if doc["id"] == document_id]
        
        for doc in all_documents[offset:offset + limit]:
            # 해당 문서의 평가 결과 집계
            doc_evaluations = [eval for eval in evaluations_store.values() if eval["document_id"] == doc["id"]]
            
            if doc_evaluations:
                total_score = sum(eval["score"] for eval in doc_evaluations)
                total_max_score = sum(eval["max_score"] for eval in doc_evaluations)
                average_percentage = (total_score / total_max_score * 100) if total_max_score > 0 else 0
            else:
                total_score = 0
                total_max_score = 0
                average_percentage = 0
            
            report = {
                "document_id": doc["id"],
                "document_name": doc["filename"],
                "total_questions": len(doc_evaluations),
                "total_score": total_score,
                "total_max_score": total_max_score,
                "average_percentage": round(average_percentage, 2),
                "status": "completed" if doc_evaluations else "pending",
                "last_evaluated": max([eval["created_at"] for eval in doc_evaluations]) if doc_evaluations else None
            }
            
            reports.append(report)
        
        return {
            "status": "success",
            "data": {
                "reports": reports,
                "pagination": {
                    "total": len(all_documents),
                    "limit": limit,
                    "offset": offset,
                    "has_next": offset + limit < len(all_documents)
                }
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"보고서 목록 조회 중 오류 발생: {str(e)}")

@router.get("/{document_id}")
async def get_document_report(document_id: str = Path(..., description="문서 ID")) -> Dict[str, Any]:
    """
    GET /api/v1/reports/{document_id}
    특정 문서의 상세 평가 보고서
    """
    
    # 평가기준 문서 또는 회사 문서에서 찾기
    document = None
    if document_id in evaluation_documents_store:
        document = evaluation_documents_store[document_id]
    elif document_id in company_documents_store:
        document = company_documents_store[document_id]
    
    if not document:
        raise HTTPException(status_code=404, detail="문서를 찾을 수 없습니다")
    
    try:
        
        # 해당 문서의 모든 평가 결과
        doc_evaluations = [eval for eval in evaluations_store.values() if eval["document_id"] == document_id]
        
        # 점수 통계
        if doc_evaluations:
            scores = [eval["score"] for eval in doc_evaluations]
            max_scores = [eval["max_score"] for eval in doc_evaluations]
            
            total_score = sum(scores)
            total_max_score = sum(max_scores)
            average_percentage = (total_score / total_max_score * 100) if total_max_score > 0 else 0
            
            # 질문별 결과
            question_results = []
            for eval in doc_evaluations:
                question_result = {
                    "evaluation_id": eval["id"],
                    "question_id": eval["question_id"],
                    "question_text": eval["question_text"],
                    "score": eval["score"],
                    "max_score": eval["max_score"],
                    "percentage": (eval["score"] / eval["max_score"] * 100) if eval["max_score"] > 0 else 0,
                    "evaluated_at": eval["created_at"]
                }
                question_results.append(question_result)
            
            # 점수 분포
            score_distribution = {
                "excellent": len([s for s in scores if s >= total_max_score * 0.9]),
                "good": len([s for s in scores if total_max_score * 0.7 <= s < total_max_score * 0.9]),
                "fair": len([s for s in scores if total_max_score * 0.5 <= s < total_max_score * 0.7]),
                "poor": len([s for s in scores if s < total_max_score * 0.5])
            }
        else:
            total_score = 0
            total_max_score = 0
            average_percentage = 0
            question_results = []
            score_distribution = {"excellent": 0, "good": 0, "fair": 0, "poor": 0}
        
        return {
            "status": "success",
            "data": {
                "document": {
                    "id": document["id"],
                    "filename": document["filename"],
                    "created_at": document["created_at"]
                },
                "summary": {
                    "total_questions": len(doc_evaluations),
                    "total_score": total_score,
                    "total_max_score": total_max_score,
                    "average_percentage": round(average_percentage, 2),
                    "grade": get_grade(average_percentage)
                },
                "score_distribution": score_distribution,
                "question_results": question_results,
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"보고서 생성 중 오류 발생: {str(e)}")

@router.get("/stats/overview")
async def get_overview_stats() -> Dict[str, Any]:
    """
    GET /api/v1/reports/stats/overview
    전체 시스템 통계 개요
    """
    
    try:
        total_documents = len(evaluation_documents_store) + len(company_documents_store)
        total_questions = len(questions_store)
        total_evaluations = len(evaluations_store)
        
        # 최근 활동
        recent_evaluations = sorted(evaluations_store.values(), key=lambda x: x["created_at"], reverse=True)[:5]
        
        # 평균 점수
        if evaluations_store:
            all_scores = [eval["score"] for eval in evaluations_store.values()]
            all_max_scores = [eval["max_score"] for eval in evaluations_store.values()]
            overall_average = (sum(all_scores) / sum(all_max_scores) * 100) if sum(all_max_scores) > 0 else 0
        else:
            overall_average = 0
        
        return {
            "status": "success",
            "data": {
                "overview": {
                    "total_documents": total_documents,
                    "total_questions": total_questions,
                    "total_evaluations": total_evaluations,
                    "overall_average_percentage": round(overall_average, 2)
                },
                "recent_activity": [{
                    "evaluation_id": eval["id"],
                    "document_id": eval["document_id"],
                    "score": eval["score"],
                    "max_score": eval["max_score"],
                    "created_at": eval["created_at"]
                } for eval in recent_evaluations],
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"통계 조회 중 오류 발생: {str(e)}")

def get_grade(percentage: float) -> str:
    """점수 백분율에 따른 등급 반환"""
    if percentage >= 90:
        return "A"
    elif percentage >= 80:
        return "B"
    elif percentage >= 70:
        return "C"
    elif percentage >= 60:
        return "D"
    else:
        return "F"
