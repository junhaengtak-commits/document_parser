export interface ScoringCriteria {
  description: string;
  score: number;
  pattern_used?: string;
}

export interface ReferenceInfo {
  text?: string;
  source?: string;
  chunk_index?: number;
  score_info?: string;
  criteria_info?: string;
  confidence_info?: string;
}

export interface Question {
  question_id: string;
  question_number: string;
  question_text: string;
  question_type: 'checklist' | 'essay' | 'multiple_choice';
  scoring_criteria: ScoringCriteria[];
  max_score: number;
  confidence: number;
  context?: string;
  raw_text?: string;
  pattern_used?: string;
  reference_info?: ReferenceInfo;
}

export interface DocumentParseResponse {
  success: boolean;
  message: string;
  total_questions: number;
  questions: Question[];
  extraction_method: string;
  processing_time?: number;
  file_name?: string;
}
