'use client';

import { useState } from 'react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export function useEvaluation() {
  const [evaluationFile, setEvaluationFile] = useState<File | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [results, setResults] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileSelect = (file: File) => {
    setEvaluationFile(file);
    setResults(null);
    setError(null);
  };

  const handleParse = async () => {
    if (!evaluationFile) return;

    setIsProcessing(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('file', evaluationFile);

      const response = await fetch(`${API_BASE_URL}/api/v1/evaluation-documents/`, {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();

      if (data.status === 'success') {
        const documentId = data.data.id;
        const extractResponse = await fetch(`${API_BASE_URL}/api/v1/evaluation-documents/${documentId}/questions`, {
          method: 'POST',
        });
        const extractData = await extractResponse.json();
        setResults(extractData.status === 'success' ? extractData : null);
        setError(extractData.status !== 'success' ? extractData.message || '질문 추출 중 오류가 발생했습니다.' : null);
      } else {
        setError(data.message || '평가기준문서 파싱 중 오류가 발생했습니다.');
      }
    } catch (err) {
      setError(`평가기준 추출 중 오류: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsProcessing(false);
    }
  };

  return {
    evaluationFile,
    isProcessing,
    results,
    error,
    handleFileSelect,
    handleParse,
  };
}

