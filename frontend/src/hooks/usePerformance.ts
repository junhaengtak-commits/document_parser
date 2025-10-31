'use client';

import { useState } from 'react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export function usePerformance() {
  const [files, setFiles] = useState<File[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [results, setResults] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileSelect = (selectedFiles: FileList | null) => {
    if (selectedFiles) {
      const fileArray = Array.from(selectedFiles);
      setFiles(prevFiles => {
        const existingNames = new Set(prevFiles.map(f => f.name));
        const newFiles = fileArray.filter(file => !existingNames.has(file.name));
        return [...prevFiles, ...newFiles];
      });
      setResults(null);
      setError(null);
    }
  };

  const removeFile = (index: number) => {
    setFiles(prevFiles => prevFiles.filter((_, i) => i !== index));
  };

  const clearAllFiles = () => {
    setFiles([]);
    setResults(null);
    setError(null);
  };

  const handleParse = async () => {
    if (files.length === 0) return;

    setIsProcessing(true);
    setError(null);

    try {
      const uploadPromises = files.map(file => {
        const formData = new FormData();
        formData.append('file', file);
        return fetch(`${API_BASE_URL}/api/v1/company-documents/`, {
          method: 'POST',
          body: formData,
        }).then(res => res.json());
      });

      const uploadResults = await Promise.all(uploadPromises);

      const successfulUploads = uploadResults.filter(res => res.status === 'success');
      const failedUploads = uploadResults.filter(res => res.status !== 'success');

      if (successfulUploads.length > 0) {
        setResults({ success: true, results: successfulUploads });
      }

      if (failedUploads.length > 0) {
        const errorMessage = failedUploads.map(res => `${res.filename}: ${res.message || '업로드 실패'}`).join('\n');
        setError(`다음 파일 업로드 실패:\n${errorMessage}`);
      }
    } catch (err) {
      setError(`실적 문서 업로드 중 오류: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsProcessing(false);
    }
  };

  return {
    files, isProcessing, results, error,
    handleFileSelect, removeFile, clearAllFiles, handleParse
  };
}