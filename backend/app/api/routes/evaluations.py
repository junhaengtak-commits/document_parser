"""
평가 관리 RESTful API
"""

from fastapi import APIRouter, HTTPException, Path, Body
from typing import Dict, Any, List, Optional
from uuid import uuid4
from datetime import datetime
from pydantic import BaseModel
from app.services.llm_service import llm_service
from app.api.routes.evaluation_documents import evaluation_documents_store
from app.api.routes.company_documents import company_documents_store

router = APIRouter(prefix="/evaluations", tags=["evaluations"])

# 메모리 내 평가 저장소
evaluations_store = {}


class EvaluationRequest(BaseModel):
    """평가 요청 모델 - 분리된 구조"""

    evaluation_document_id: str  # 평가기준문서 ID
    company_document_id: str  # 회사문서 ID
    question_id: Optional[str] = None  # 특정 질문만 평가할 경우


class QuestionEvaluationRequest(BaseModel):
    """개별 질문 평가 요청 모델"""

    company_document_id: str
    question_text: str
    scoring_criteria: List[str]


class EvaluationResult(BaseModel):
    """평가 결과 모델"""

    score: float
    max_score: float
    reasoning: str
    confidence: float


@router.post("/", status_code=201)
async def create_evaluation(request: EvaluationRequest = Body(...)) -> Dict[str, Any]:
    """
    POST /api/v1/evaluations/
    분리된 구조를 사용한 새로운 평가 생성 및 실행
    """

    try:
        print(f"🔍 평가 요청 받음:")
        print(f"  - 평가기준문서 ID: {request.evaluation_document_id}")
        print(f"  - 회사문서 ID: {request.company_document_id}")

        # 1. 평가기준문서 확인
        if request.evaluation_document_id not in evaluation_documents_store:
            print(f"❌ 평가기준문서 없음: {request.evaluation_document_id}")
            raise HTTPException(
                status_code=404, detail="평가기준문서를 찾을 수 없습니다"
            )

        # 2. 회사문서 확인
        if request.company_document_id not in company_documents_store:
            print(f"❌ 회사문서 없음: {request.company_document_id}")
            raise HTTPException(status_code=404, detail="회사문서를 찾을 수 없습니다")

        evaluation_doc = evaluation_documents_store[request.evaluation_document_id]
        company_doc = company_documents_store[request.company_document_id]

        # 3. 평가기준문서에서 질문이 추출되었는지 확인
        questions_extracted = evaluation_doc.get("questions_extracted", False)
        print(f"📋 질문 추출 상태: {questions_extracted}")

        if not questions_extracted:
            print(f"❌ 질문이 추출되지 않음")
            raise HTTPException(
                status_code=400, detail="평가기준문서에서 질문을 먼저 추출해주세요"
            )

        extracted_questions = evaluation_doc.get("extracted_questions", [])
        print(f"📊 추출된 질문 수: {len(extracted_questions)}")

        if not extracted_questions:
            print(f"❌ 추출된 질문이 없음")
            raise HTTPException(status_code=400, detail="추출된 질문이 없습니다")

        # 4. 회사문서의 텍스트만 사용 (평가기준문서는 사용하지 않음!)
        company_text = company_doc["parsed_text"]

        evaluation_results = []

        # 5. 각 질문에 대해 병렬 평가 수행
        import asyncio

        async def evaluate_single_question(question, question_index):
            """단일 질문 평가"""
            try:
                evaluation_id = str(uuid4())

                # 🎯 임베딩 기반 유사도 검색 후 구조화된 평가!
                evaluation_result = (
                    await llm_service.evaluate_with_options_with_embedding(
                        text=company_text,  # 👈 회사문서에서 관련 부분만 검색
                        question=question.get("question_text", ""),
                        scoring_criteria=question.get("scoring_criteria", []),
                    )
                )

                score = evaluation_result.get("score", 0.0)
                max_score = question.get("max_score", 0.0)

                # 평가 결과 저장 (구조화된 정보 포함)
                evaluation_data = {
                    "id": evaluation_id,
                    "evaluation_document_id": request.evaluation_document_id,
                    "company_document_id": request.company_document_id,
                    "question_number": question.get("question_number", ""),
                    "question_text": question.get("question_text", ""),
                    "scoring_criteria": question.get("scoring_criteria", []),
                    "score": score,
                    "max_score": max_score,
                    "percentage": (score / max_score * 100) if max_score > 0 else 0,
                    # 🎯 새로운 구조화된 평가 결과
                    "selected_option": evaluation_result.get("selected_option", ""),
                    "option_description": evaluation_result.get(
                        "option_description", ""
                    ),
                    "reasoning": evaluation_result.get("reasoning", ""),
                    "found_evidence": evaluation_result.get("found_evidence", ""),
                    "status": "completed",
                    "created_at": datetime.now().isoformat(),
                    "updated_at": datetime.now().isoformat(),
                }

                evaluations_store[evaluation_id] = evaluation_data
                return evaluation_data

            except Exception as e:
                print(f"❌ 질문 {question_index + 1} 평가 실패: {e}")
                # 실패한 경우 기본값으로 평가 결과 생성
                evaluation_id = str(uuid4())
                evaluation_data = {
                    "id": evaluation_id,
                    "evaluation_document_id": request.evaluation_document_id,
                    "company_document_id": request.company_document_id,
                    "question_number": question.get("question_number", ""),
                    "question_text": question.get("question_text", ""),
                    "scoring_criteria": question.get("scoring_criteria", []),
                    "score": 0.0,
                    "max_score": question.get("max_score", 0.0),
                    "percentage": 0.0,
                    "selected_option": "오류",
                    "option_description": "평가 중 오류 발생",
                    "reasoning": f"오류: {str(e)}",
                    "found_evidence": "오류로 인해 분석 불가",
                    "status": "failed",
                    "created_at": datetime.now().isoformat(),
                    "updated_at": datetime.now().isoformat(),
                }
                evaluations_store[evaluation_id] = evaluation_data
                return evaluation_data

        # 병렬로 모든 질문 평가 (요청 간격 추가)
        print(f"🚀 {len(extracted_questions)}개 질문을 병렬로 평가 시작...")

        # 요청 간격을 두고 순차적으로 시작 (동시 요청 부하 방지)
        tasks = []
        for i, question in enumerate(extracted_questions):
            # 각 요청 사이에 0.5초 간격
            await asyncio.sleep(0.5)
            task = evaluate_single_question(question, i)
            tasks.append(task)

        evaluation_results = await asyncio.gather(*tasks, return_exceptions=True)

        # 예외 처리
        processed_results = []
        for i, result in enumerate(evaluation_results):
            if isinstance(result, Exception):
                print(f"❌ 질문 {i + 1} 처리 중 예외: {result}")
                # 예외 발생 시 기본값으로 처리
                evaluation_id = str(uuid4())
                question = extracted_questions[i]
                evaluation_data = {
                    "id": evaluation_id,
                    "evaluation_document_id": request.evaluation_document_id,
                    "company_document_id": request.company_document_id,
                    "question_number": question.get("question_number", ""),
                    "question_text": question.get("question_text", ""),
                    "scoring_criteria": question.get("scoring_criteria", []),
                    "score": 0.0,
                    "max_score": question.get("max_score", 0.0),
                    "percentage": 0.0,
                    "selected_option": "오류",
                    "option_description": "평가 중 예외 발생",
                    "reasoning": f"예외: {str(result)}",
                    "found_evidence": "예외로 인해 분석 불가",
                    "status": "failed",
                    "created_at": datetime.now().isoformat(),
                    "updated_at": datetime.now().isoformat(),
                }
                evaluations_store[evaluation_id] = evaluation_data
                processed_results.append(evaluation_data)
            else:
                processed_results.append(result)

        evaluation_results = processed_results

        # 6. 회사문서의 평가 횟수 업데이트
        company_doc["evaluations_count"] += 1
        company_doc["updated_at"] = datetime.now().isoformat()
        company_documents_store[request.company_document_id] = company_doc

        # 7. 전체 평가 결과 계산
        total_score = sum(result["score"] for result in evaluation_results)
        total_max_score = sum(result["max_score"] for result in evaluation_results)
        overall_percentage = (
            (total_score / total_max_score * 100) if total_max_score > 0 else 0
        )

        return {
            "status": "success",
            "message": "회사문서 평가가 성공적으로 완료되었습니다",
            "data": {
                "evaluation_document_id": request.evaluation_document_id,
                "company_document_id": request.company_document_id,
                "total_questions": len(evaluation_results),
                "total_score": total_score,
                "total_max_score": total_max_score,
                "overall_percentage": round(overall_percentage, 2),
                "question_results": [
                    {
                        "evaluation_id": result["id"],
                        "question_number": result["question_number"],
                        "question_text": result["question_text"],
                        "score": result["score"],
                        "max_score": result["max_score"],
                        "percentage": result["percentage"],
                        # 🎯 구조화된 평가 결과
                        "selected_option": result.get("selected_option", ""),
                        "option_description": result.get("option_description", ""),
                        "reasoning": result.get("reasoning", ""),
                        "found_evidence": result.get("found_evidence", ""),
                        # 📍 새로운 참조 출처 정보
                        "evidence_location": result.get("evidence_location", ""),
                        "evidence_quote": result.get("evidence_quote", ""),
                        "criteria_analysis": result.get("criteria_analysis", ""),
                        # 🔍 추가 검색 정보
                        "search_method": result.get("search_method", ""),
                        "relevant_chunks_count": result.get("relevant_chunks_count", 0),
                        "chunk_similarities": result.get("chunk_similarities", []),
                        # 📄 문서 참조 정보
                        "source_document": company_doc.get("filename", "회사문서"),
                    }
                    for result in evaluation_results
                ],
                "evaluated_at": datetime.now().isoformat(),
            },
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"평가 처리 중 오류 발생: {str(e)}")


@router.get("/")
async def list_evaluations(
    document_id: str = None, question_id: str = None, limit: int = 10, offset: int = 0
) -> Dict[str, Any]:
    """
    GET /api/v1/evaluations/
    평가 목록 조회 (필터링 및 페이지네이션 지원)
    """

    try:
        # 필터링
        filtered_evals = list(evaluations_store.values())

        if document_id:
            filtered_evals = [
                eval for eval in filtered_evals if eval["document_id"] == document_id
            ]

        if question_id:
            filtered_evals = [
                eval for eval in filtered_evals if eval["question_id"] == question_id
            ]

        # 페이지네이션
        total = len(filtered_evals)
        evals = filtered_evals[offset : offset + limit]

        # 응답 데이터 정리 (텍스트 내용 제외)
        response_evals = []
        for eval_data in evals:
            response_eval = {
                "id": eval_data["id"],
                "document_id": eval_data["document_id"],
                "question_id": eval_data["question_id"],
                "score": eval_data["score"],
                "max_score": eval_data["max_score"],
                "percentage": (eval_data["score"] / eval_data["max_score"] * 100)
                if eval_data["max_score"] > 0
                else 0,
                "status": eval_data["status"],
                "created_at": eval_data["created_at"],
            }
            response_evals.append(response_eval)

        return {
            "status": "success",
            "data": {
                "evaluations": response_evals,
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
            status_code=500, detail=f"평가 목록 조회 중 오류 발생: {str(e)}"
        )


@router.get("/{evaluation_id}")
async def get_evaluation(
    evaluation_id: str = Path(..., description="평가 ID"),
) -> Dict[str, Any]:
    """
    GET /api/v1/evaluations/{evaluation_id}
    특정 평가 상세 조회
    """

    if evaluation_id not in evaluations_store:
        raise HTTPException(status_code=404, detail="평가를 찾을 수 없습니다")

    evaluation = evaluations_store[evaluation_id]

    return {
        "status": "success",
        "data": {
            "id": evaluation["id"],
            "document_id": evaluation["document_id"],
            "question_id": evaluation["question_id"],
            "question_text": evaluation["question_text"],
            "company_text": evaluation["company_text"][:500] + "..."
            if len(evaluation["company_text"]) > 500
            else evaluation["company_text"],
            "scoring_criteria": evaluation["scoring_criteria"],
            "score": evaluation["score"],
            "max_score": evaluation["max_score"],
            "percentage": (evaluation["score"] / evaluation["max_score"] * 100)
            if evaluation["max_score"] > 0
            else 0,
            "status": evaluation["status"],
            "created_at": evaluation["created_at"],
            "updated_at": evaluation["updated_at"],
        },
    }


@router.delete("/{evaluation_id}", status_code=204)
async def delete_evaluation(evaluation_id: str = Path(..., description="평가 ID")):
    """
    DELETE /api/v1/evaluations/{evaluation_id}
    평가 삭제
    """

    if evaluation_id not in evaluations_store:
        raise HTTPException(status_code=404, detail="평가를 찾을 수 없습니다")

    del evaluations_store[evaluation_id]
    # 204 No Content 응답


@router.post("/batch", status_code=201)
async def create_batch_evaluation(
    requests: List[EvaluationRequest] = Body(...),
) -> Dict[str, Any]:
    """
    POST /api/v1/evaluations/batch
    여러 평가를 한 번에 실행 (배치 처리)
    """

    try:
        results = []

        for request in requests:
            evaluation_id = str(uuid4())

            # LLM 기반 평가 수행
            score = await llm_service.calculate_score(
                text=request.company_text,
                question=request.question_text,
                scoring_criteria=request.scoring_criteria,
            )

            # 평가 결과 저장
            max_score = (
                max(
                    float(criterion.split("점")[0])
                    for criterion in request.scoring_criteria
                    if "점" in criterion
                )
                if request.scoring_criteria
                else 0.0
            )

            evaluation_data = {
                "id": evaluation_id,
                "document_id": request.document_id,
                "question_id": request.question_id,
                "score": score,
                "max_score": max_score,
                "status": "completed",
                "created_at": datetime.now().isoformat(),
            }

            evaluations_store[evaluation_id] = evaluation_data
            results.append(evaluation_data)

        return {
            "status": "success",
            "message": f"{len(results)}개 평가가 성공적으로 완료되었습니다",
            "data": {
                "evaluations": [
                    {
                        "id": result["id"],
                        "score": result["score"],
                        "max_score": result["max_score"],
                        "percentage": (result["score"] / result["max_score"] * 100)
                        if result["max_score"] > 0
                        else 0,
                    }
                    for result in results
                ],
                "total_evaluations": len(results),
                "average_score": sum(result["score"] for result in results)
                / len(results)
                if results
                else 0,
            },
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"배치 평가 처리 중 오류 발생: {str(e)}"
        )
