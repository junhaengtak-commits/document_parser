"""Question and scoring criteria models."""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class QuestionType(str, Enum):
    """Question type enumeration."""
    CHECKLIST = "checklist"
    ESSAY = "essay"
    MULTIPLE_CHOICE = "multiple_choice"


class ScoringCriteria(BaseModel):
    """Scoring criteria model."""
    
    description: str = Field(..., description="Description of the scoring criteria")
    score: float = Field(..., ge=0, description="Score value for this criteria")
    explanation: Optional[str] = Field(None, description="Detailed explanation for this scoring criteria")
    pattern_used: Optional[str] = Field(None, description="Pattern used for extraction")


class Question(BaseModel):
    """Question model."""
    
    question_id: str = Field(..., description="Unique identifier for the question")
    question_number: str = Field(..., description="Question number from the document")
    question_text: str = Field(..., description="The actual question text")
    question_type: QuestionType = Field(..., description="Type of the question")
    scoring_criteria: List[ScoringCriteria] = Field(default_factory=list, description="List of scoring criteria")
    max_score: float = Field(0.0, ge=0, description="Maximum possible score for this question")
    confidence: float = Field(0.0, ge=0, le=1, description="Confidence score for extraction accuracy")
    context: Optional[str] = Field(None, description="Additional context about the question")
    raw_text: Optional[str] = Field(None, description="Raw text from the document")
    pattern_used: Optional[str] = Field(None, description="Pattern used for extraction")
