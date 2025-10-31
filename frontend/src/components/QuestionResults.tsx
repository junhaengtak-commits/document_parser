'use client';

import { Question } from '@/types/document';
import { QuestionCard } from './QuestionCard';

interface QuestionResultsProps {
  questions: Question[];
}

export function QuestionResults({ questions }: QuestionResultsProps) {
  if (questions.length === 0) {
    return (
      <div className="text-center py-12">
        <div className="text-gray-500 text-lg">추출된 질문이 없습니다.</div>
        <div className="text-gray-400 text-sm mt-2">
          PDF 파일을 다시 확인해주세요.
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold text-gray-900 mb-6">
        추출된 질문 ({questions.length}개)
      </h2>
      
      <div className="space-y-4">
        {questions.map((question, index) => (
          <QuestionCard
            key={question.question_id}
            question={question}
            index={index}
          />
        ))}
      </div>
    </div>
  );
}
