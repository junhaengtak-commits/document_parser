'use client';

import { useState } from 'react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface EvaluationResultData {
  data?: {
    document_id: string;
  };
}

interface PerformanceResultData {
  results: {
    data?: {
      id: string;
    };
  }[];
}

export function useAutoEvaluation() {
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [score, setScore] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleEvaluate = async (evaluationResults: EvaluationResultData | null, performanceResults: PerformanceResultData | null) => {
    if (!evaluationResults || !performanceResults) return;

    setIsEvaluating(true);
    setError(null);
    setScore(null);

    try {
      const requestData = {
        evaluation_document_id: evaluationResults.data?.document_id,
        company_document_id: performanceResults.results[0]?.data?.id,
      };

      if (!requestData.evaluation_document_id) {
        throw new Error('평가기준 문서 ID가 없습니다.');
      }
      if (!requestData.company_document_id) {
        throw new Error('회사실적 문서 ID가 없습니다.');
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/evaluations/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestData),
      });

      const data = await response.json();

      if (response.ok && data.status === 'success') {
        setScore(data);
      } else {
        const errorMessage = data.detail || data.message || '자동 평가 중 오류가 발생했습니다.';
        setError(Array.isArray(errorMessage) ? errorMessage.map(e => e.msg).join(', ') : String(errorMessage));
      }
    } catch (err) {
      setError(`서버 통신 오류: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsEvaluating(false);
    }
  };

  return {
    isEvaluating,
    score,
    error,
    handleEvaluate,
  };
}