from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db import get_db
from app.services.rag import extract_from_pdf, ingest_knowledge
from app.models.knowledge import CompanyKnowledgeStructured, CompanyKnowledgeChunk

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])

@router.post("/upload")
async def upload_knowledge(
    file: UploadFile = File(None),
    text: str = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """Accepts either a PDF file or raw text to build the company knowledge base."""
    if not file and not text:
        raise HTTPException(status_code=400, detail="Must provide either a file or text.")

    if file:
        if file.content_type != "application/pdf":
            raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        content_bytes = await file.read()
        extracted_text = await extract_from_pdf(content_bytes)
        source_name = file.filename
    else:
        extracted_text = text
        source_name = "text_input"

    result = await ingest_knowledge(extracted_text, db, source_name=source_name)
    return {"status": "success", "data": result}


@router.get("/")
async def get_knowledge(db: AsyncSession = Depends(get_db)):
    """Returns the current structured RAG state and chunk count."""
    structured_result = await db.execute(select(CompanyKnowledgeStructured).order_by(CompanyKnowledgeStructured.created_at.desc()).limit(1))
    structured = structured_result.scalar_one_or_none()

    count_result = await db.execute(select(func.count(CompanyKnowledgeChunk.id)))
    chunk_count = count_result.scalar() or 0

    return {
        "structured": structured,
        "chunk_count": chunk_count
    }
