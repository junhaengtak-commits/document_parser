'use client';

import { Card, CardContent } from '@/components/ui/card';
import { Loader2, FileText, CheckCircle } from 'lucide-react';

interface ProcessingStatusProps {
  isProcessing: boolean;
  fileName?: string;
}

export function ProcessingStatus({ isProcessing, fileName }: ProcessingStatusProps) {
  if (!isProcessing) return null;

  return (
    <Card className="w-full border-blue-200 bg-blue-50">
      <CardContent className="p-6">
        <div className="flex items-center space-x-4">
          <div className="flex-shrink-0">
            <Loader2 className="h-8 w-8 text-blue-600 animate-spin" />
          </div>
          <div className="flex-1">
            <div className="flex items-center space-x-2 text-blue-800">
              <FileText className="h-5 w-5" />
              <span className="font-medium">문서 처리 중...</span>
            </div>
            {fileName && (
              <p className="text-blue-600 text-sm mt-1">
                파일: {fileName}
              </p>
            )}
            <div className="mt-3">
              <div className="flex items-center space-x-2 text-sm text-blue-700">
                <div className="w-2 h-2 bg-blue-600 rounded-full animate-pulse"></div>
                <span>PDF 파싱 중...</span>
              </div>
              <div className="flex items-center space-x-2 text-sm text-blue-700 mt-1">
                <div className="w-2 h-2 bg-blue-600 rounded-full animate-pulse" style={{ animationDelay: '0.5s' }}></div>
                <span>질문 추출 중...</span>
              </div>
              <div className="flex items-center space-x-2 text-sm text-blue-700 mt-1">
                <div className="w-2 h-2 bg-blue-600 rounded-full animate-pulse" style={{ animationDelay: '1s' }}></div>
                <span>배점 기준 분석 중...</span>
              </div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
