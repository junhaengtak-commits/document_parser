'use client';

import { Upload, FileText, ArrowRight } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';

interface EmptyStateProps {
  onFileSelect: () => void;
}

export function EmptyState({ onFileSelect }: EmptyStateProps) {
  return (
    <div className="text-center py-12">
      <div className="mx-auto w-24 h-24 bg-gray-100 rounded-full flex items-center justify-center mb-6">
        <FileText className="h-12 w-12 text-gray-400" />
      </div>
      
      <h3 className="text-xl font-semibold text-gray-900 mb-2">
        PDF 문서를 업로드하세요
      </h3>
      <p className="text-gray-600 mb-6 max-w-md mx-auto">
        국정원 관리실태 평가지표 문서를 업로드하면 질의내용과 배점을 자동으로 추출합니다.
      </p>
      
      <div className="space-y-4">
        <Button onClick={onFileSelect} size="lg" className="px-8">
          <Upload className="h-5 w-5 mr-2" />
          파일 선택하기
        </Button>
        
        <div className="text-sm text-gray-500">
          또는 파일을 여기로 드래그하세요
        </div>
      </div>
      
      <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-4 max-w-2xl mx-auto">
        <Card className="p-4">
          <div className="text-center">
            <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-2">
              <span className="text-blue-600 font-bold">1</span>
            </div>
            <h4 className="font-medium text-gray-900 mb-1">파일 업로드</h4>
            <p className="text-sm text-gray-600">PDF 파일을 선택하거나 드래그하세요</p>
          </div>
        </Card>
        
        <Card className="p-4">
          <div className="text-center">
            <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-2">
              <span className="text-blue-600 font-bold">2</span>
            </div>
            <h4 className="font-medium text-gray-900 mb-1">자동 분석</h4>
            <p className="text-sm text-gray-600">AI가 질문과 배점을 추출합니다</p>
          </div>
        </Card>
        
        <Card className="p-4">
          <div className="text-center">
            <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-2">
              <span className="text-blue-600 font-bold">3</span>
            </div>
            <h4 className="font-medium text-gray-900 mb-1">결과 확인</h4>
            <p className="text-sm text-gray-600">웹에서 바로 결과를 확인하세요</p>
          </div>
        </Card>
      </div>
    </div>
  );
}
