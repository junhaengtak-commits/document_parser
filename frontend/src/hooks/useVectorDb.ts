'use client';

import { useState } from 'react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export function useVectorDb() {
  const [status, setStatus] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(false);

  const checkStatus = async () => {
    setIsLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/vector-db/status`);
      const data = await response.json();
      setStatus(data);
    } catch (error) {
      console.error('벡터DB 상태 확인 실패:', error);
      setStatus({ success: false, message: '벡터DB 상태 확인에 실패했습니다.' });
    } finally {
      setIsLoading(false);
    }
  };

  const clearDb = async () => {
    if (confirm('벡터DB를 초기화하시겠습니까? 저장된 모든 문서가 삭제됩니다.')) {
      try {
        const response = await fetch(`${API_BASE_URL}/vector-db/clear`, { method: 'DELETE' });
        const data = await response.json();
        if (data.success) {
          setStatus(null);
          alert('벡터DB가 초기화되었습니다.');
          await checkStatus();
        } else {
          alert('벡터DB 초기화 실패: ' + data.message);
        }
      } catch (error) {
        console.error('벡터DB 초기화 실패:', error);
        alert('벡터DB 초기화에 실패했습니다.');
      }
    }
  };

  return { status, isLoading, checkStatus, clearDb };
}