"""Document parsing API endpoints."""

from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from ..models.document import DocumentParseResponse
from ..services.question_extractor import QuestionExtractorService

router = APIRouter(prefix="/document-parse", tags=["document"])


@router.post("/", response_model=DocumentParseResponse)
async def parse_document(file: UploadFile = File(...)):
    """
    Parse document and extract questions with scoring criteria.
    
    Args:
        file: Uploaded PDF file
        
    Returns:
        DocumentParseResponse with extracted questions
    """
    try:
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are supported"
            )
        
        # Read file content
        file_content = await file.read()
        
        if not file_content:
            raise HTTPException(
                status_code=400,
                detail="Empty file uploaded"
            )
        
        # Extract questions
        extractor = QuestionExtractorService()
        questions, success, message, processing_time = await extractor.extract_questions(
            file_content, file.filename
        )
        
        return DocumentParseResponse(
            success=success,
            message=message,
            total_questions=len(questions),
            questions=questions,
            extraction_method="upstage_document_parse",
            processing_time=processing_time,
            file_name=file.filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@router.get("/")
async def get_parse_info():
    """Get information about the document parsing service."""
    return {
        "service": "Document Parse API",
        "version": "1.0.0",
        "supported_formats": ["PDF"],
        "description": "Extract questions and scoring criteria from PDF documents"
    }
