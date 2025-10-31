'use client';

import { Question } from '@/types/document';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { ChevronDown, ChevronUp, Copy, Download } from 'lucide-react';
import { useState } from 'react';

interface QuestionCardProps {
  question: Question;
  index: number;
}

export function QuestionCard({ question, index }: QuestionCardProps) {
  const [isExpanded, setIsExpanded] = useState(true);
  const [copied, setCopied] = useState(false);

  const copyToClipboard = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy text: ', err);
    }
  };

  const downloadQuestion = () => {
    const data = {
      question: question,
      extracted_at: new Date().toISOString(),
    };
    
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `question_${question.question_number}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <Card className="w-full">
      <CardHeader 
        className="cursor-pointer hover:bg-gray-50 transition-colors"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg flex items-center space-x-2">
            <span>질문 {index + 1}</span>
            <Badge variant="outline">문항 {question.question_number}</Badge>
            <Badge variant="secondary">{question.question_type}</Badge>
          </CardTitle>
          <div className="flex items-center space-x-2">
            <Badge variant="outline" className="bg-blue-50 text-blue-700">
              최고점: {question.max_score}점
            </Badge>
            <Badge variant="outline" className="bg-green-50 text-green-700">
              신뢰도: {(question.confidence * 100).toFixed(1)}%
            </Badge>
            {isExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </div>
        </div>
      </CardHeader>
      
      {isExpanded && (
        <CardContent className="space-y-4">
          {/* 질문 내용 */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h4 className="font-medium text-gray-900">질문 내용:</h4>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => copyToClipboard(question.question_text)}
                className="text-xs"
              >
                <Copy className="h-3 w-3 mr-1" />
                {copied ? '복사됨!' : '복사'}
              </Button>
            </div>
            <div className="bg-gray-50 p-4 rounded-lg border">
              <p className="text-black leading-relaxed">{question.question_text}</p>
            </div>
          </div>

          {/* 배점 기준 */}
          {question.scoring_criteria.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <h4 className="font-medium text-gray-900">
                  배점 기준 ({question.scoring_criteria.length}개):
                </h4>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={downloadQuestion}
                  className="text-xs"
                >
                  <Download className="h-3 w-3 mr-1" />
                  JSON 다운로드
                </Button>
              </div>
              <div className="space-y-2">
                {question.scoring_criteria.map((criteria, criteriaIndex) => (
                  <div
                    key={criteriaIndex}
                    className="flex items-center justify-between p-3 bg-blue-50 rounded-lg border border-blue-200"
                  >
                    <span className="text-black flex-1 pr-2">
                      {typeof criteria.description === 'string' ? criteria.description : JSON.stringify(criteria.description)}
                    </span>
                    <Badge variant="default" className="ml-2 bg-blue-600">
                      {criteria.score}점
                    </Badge>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 참조 출처 및 배점 정보 */}
          {question.reference_info && (
            <div className="space-y-2">
              <h4 className="font-medium text-gray-900">참조 출처 및 배점 정보:</h4>
              <div className={`p-4 rounded-lg border ${
                question.reference_info.text === "관련 문서를 찾을 수 없음" 
                  ? "bg-red-50 border-red-200" 
                  : "bg-green-50 border-green-200"
              }`}>
                {/* 배점 정보 */}
                <div className="mb-3 space-y-2">
                  {question.reference_info.score_info && (
                    <div className={`text-sm font-medium p-2 rounded ${
                      question.reference_info.text === "관련 문서를 찾을 수 없음" 
                        ? "text-red-800 bg-red-100" 
                        : typeof question.reference_info.score_info === 'string' && question.reference_info.score_info.includes("만점 달성")
                        ? "text-green-800 bg-green-100"
                        : typeof question.reference_info.score_info === 'string' && question.reference_info.score_info.includes("양호")
                        ? "text-blue-800 bg-blue-100"
                        : typeof question.reference_info.score_info === 'string' && question.reference_info.score_info.includes("보통")
                        ? "text-yellow-800 bg-yellow-100"
                        : "text-red-800 bg-red-100"
                    }`}>
                      📊 {typeof question.reference_info.score_info === 'string' ? question.reference_info.score_info : JSON.stringify(question.reference_info.score_info)}
                    </div>
                  )}
                  {question.reference_info.criteria_info && (
                    <div className={`text-sm p-2 rounded ${
                      question.reference_info.text === "관련 문서를 찾을 수 없음" 
                        ? "text-red-700 bg-red-50" 
                        : "text-gray-700 bg-gray-50"
                    }`}>
                      🎯 {typeof question.reference_info.criteria_info === 'string' ? question.reference_info.criteria_info : JSON.stringify(question.reference_info.criteria_info)}
                    </div>
                  )}
                  {question.reference_info.confidence_info && (
                    <div className={`text-sm p-2 rounded ${
                      question.reference_info.text === "관련 문서를 찾을 수 없음" 
                        ? "text-red-600 bg-red-50" 
                        : typeof question.reference_info.confidence_info === 'string' && question.reference_info.confidence_info.includes("높음")
                        ? "text-green-600 bg-green-50"
                        : typeof question.reference_info.confidence_info === 'string' && question.reference_info.confidence_info.includes("보통")
                        ? "text-yellow-600 bg-yellow-50"
                        : "text-red-600 bg-red-50"
                    }`}>
                      🔍 {typeof question.reference_info.confidence_info === 'string' ? question.reference_info.confidence_info : JSON.stringify(question.reference_info.confidence_info)}
                    </div>
                  )}
                </div>
                
                {/* 참조 출처 */}
                {question.reference_info.source && (
                  <div className="text-sm text-black mb-2">
                    <strong>출처:</strong> {typeof question.reference_info.source === 'string' ? question.reference_info.source : JSON.stringify(question.reference_info.source)}
                  </div>
                )}
                
                {/* 참조 텍스트 */}
                {question.reference_info.text && (
                  <div className="text-sm text-black bg-white p-3 rounded border">
                    <strong>참조 텍스트:</strong>
                    <div className="mt-1 italic">
                      "{typeof question.reference_info.text === 'string' ? question.reference_info.text : JSON.stringify(question.reference_info.text)}"
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* 추가 정보 */}
          {(question.context || question.raw_text) && (
            <div className="space-y-2">
              <h4 className="font-medium text-gray-900">추가 정보:</h4>
              {question.context && (
                <div className="text-sm text-black bg-gray-50 p-2 rounded">
                  <strong>컨텍스트:</strong> {typeof question.context === 'string' ? question.context : JSON.stringify(question.context)}
                </div>
              )}
              {question.raw_text && (
                <div className="text-sm text-black bg-gray-50 p-2 rounded">
                  <strong>원본 텍스트:</strong> {typeof question.raw_text === 'string' ? question.raw_text : JSON.stringify(question.raw_text)}
                </div>
              )}
            </div>
          )}
        </CardContent>
      )}
    </Card>
  );
}
