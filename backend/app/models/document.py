"""Document parsing request and response models."""

from typing import List, Optional
from pydantic import BaseModel, Field

from .question import Question


class DocumentParseRequest(BaseModel):
    """Document parsing request model."""
    
    file_name: str = Field(..., description="Name of the uploaded file")
    file_content: bytes = Field(..., description="Binary content of the file")
    file_type: str = Field(..., description="MIME type of the file")


class DocumentParseResponse(BaseModel):
    """Document parsing response model."""
    
    success: bool = Field(..., description="Whether the parsing was successful")
    message: str = Field(..., description="Status message")
    total_questions: int = Field(0, ge=0, description="Total number of questions extracted")
    questions: List[Question] = Field(default_factory=list, description="List of extracted questions")
    extraction_method: str = Field(..., description="Method used for extraction")
    processing_time: Optional[float] = Field(None, description="Time taken for processing in seconds")
    file_name: Optional[str] = Field(None, description="Name of the processed file")
