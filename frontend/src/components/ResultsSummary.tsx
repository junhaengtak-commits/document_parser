'use client';

import { DocumentParseResponse } from '@/types/document';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Download, FileText, Clock, CheckCircle, AlertCircle } from 'lucide-react';

interface ResultsSummaryProps {
  results: DocumentParseResponse;
}

export function ResultsSummary({ results }: ResultsSummaryProps) {
  const downloadAllResults = () => {
    const data = {
      ...results,
      downloaded_at: new Date().toISOString(),
    };
    
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `document_parse_results_${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const downloadCSV = () => {
    const csvContent = [
      ['질문번호', '질문내용', '질문유형', '최고점수', '신뢰도', '배점기준수'],
      ...results.questions.map(q => [
        q.question_number,
        `"${q.question_text.replace(/"/g, '""')}"`,
        q.question_type,
        q.max_score,
        (q.confidence * 100).toFixed(1) + '%',
        q.scoring_criteria.length
      ])
    ].map(row => row.join(',')).join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `document_parse_results_${new Date().toISOString().split('T')[0]}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const totalMaxScore = results.questions.reduce((sum, q) => sum + q.max_score, 0);
  const averageConfidence = results.questions.reduce((sum, q) => sum + q.confidence, 0) / results.questions.length;

  return (
    <Card className="w-full mb-6">
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center space-x-2">
            <CheckCircle className="h-6 w-6 text-green-600" />
            <span>추출 결과 요약</span>
          </CardTitle>
          <div className="flex space-x-2">
            <Button
              variant="outline"
              size="sm"
              onClick={downloadAllResults}
              className="flex items-center space-x-1"
            >
              <Download className="h-4 w-4" />
              <span>JSON 다운로드</span>
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={downloadCSV}
              className="flex items-center space-x-1"
            >
              <FileText className="h-4 w-4" />
              <span>CSV 다운로드</span>
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* 총 질문 수 */}
          <div className="text-center p-4 bg-blue-50 rounded-lg">
            <div className="text-2xl font-bold text-blue-600">
              {results.total_questions}
            </div>
            <div className="text-sm text-blue-800">총 질문 수</div>
          </div>

          {/* 총 배점 */}
          <div className="text-center p-4 bg-green-50 rounded-lg">
            <div className="text-2xl font-bold text-green-600">
              {totalMaxScore}
            </div>
            <div className="text-sm text-green-800">총 배점</div>
          </div>

          {/* 평균 신뢰도 */}
          <div className="text-center p-4 bg-yellow-50 rounded-lg">
            <div className="text-2xl font-bold text-yellow-600">
              {(averageConfidence * 100).toFixed(1)}%
            </div>
            <div className="text-sm text-yellow-800">평균 신뢰도</div>
          </div>

          {/* 처리 시간 */}
          <div className="text-center p-4 bg-purple-50 rounded-lg">
            <div className="text-2xl font-bold text-purple-600">
              {results.processing_time?.toFixed(2)}초
            </div>
            <div className="text-sm text-purple-800">처리 시간</div>
          </div>
        </div>

        {/* 파일 정보 */}
        <div className="mt-4 p-3 bg-gray-50 rounded-lg">
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <FileText className="h-4 w-4" />
            <span>파일: {results.file_name}</span>
            <Badge variant="outline">{results.extraction_method}</Badge>
          </div>
        </div>

        {/* 메시지 */}
        <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-lg">
          <div className="flex items-center space-x-2 text-green-800">
            <CheckCircle className="h-4 w-4" />
            <span className="font-medium">{results.message}</span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
