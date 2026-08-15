"""RAG processing logic for Company Knowledge."""

import logging
import uuid
import tempfile
import os

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.config import settings
from app.models.knowledge import CompanyKnowledgeStructured, CompanyKnowledgeChunk

logger = logging.getLogger("salespilot.services.rag")

class StructuredExtractionSchema(BaseModel):
    services: list[str] = Field(description="List of services or capabilities the company offers")
    target_industries: list[str] = Field(description="Industries the company targets")
    case_studies: list[dict] = Field(description="Summary of case studies, e.g., {'client': '...', 'result': '...'}")
    pricing: list[dict] = Field(description="Pricing models or packages")
    tech_integrations: list[str] = Field(description="Technologies or integrations supported")
    exclusions: list[str] = Field(description="Explicit statements about what the company does NOT do")


async def extract_from_pdf(pdf_bytes: bytes) -> str:
    """Uses pymupdf4llm to extract Markdown from a PDF."""
    import pymupdf4llm
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name

    try:
        # Run synchronously as it's blocking
        md_text = pymupdf4llm.to_markdown(tmp_path)
        return md_text
    finally:
        os.remove(tmp_path)


async def ingest_knowledge(
    text_content: str, 
    session: AsyncSession, 
    source_name: str = "upload"
) -> dict:
    """
    Ingests text into the RAG store:
    1. Extracts structured fields using gpt-4o-mini
    2. Chunks and embeds using text-embedding-3-small
    """
    logger.info("Starting knowledge ingestion from %s", source_name)
    
    # 1. Structured Extraction
    if settings.is_demo_mode:
        structured_data = StructuredExtractionSchema(
            services=["Demo Service A", "Demo Service B"],
            target_industries=["Tech", "Retail"],
            case_studies=[{"client": "Acme", "result": "100% growth"}],
            pricing=[{"tier": "Basic", "price": "$100"}],
            tech_integrations=["Salesforce"],
            exclusions=["No B2C"]
        )
    else:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.openai_api_key)
        structured_llm = llm.with_structured_output(StructuredExtractionSchema)
        # We might need to truncate if the text is massive, but for a hackathon we'll pass it
        prompt = f"Extract the following company details from the text:\n\n{text_content[:30000]}"
        structured_data = await structured_llm.ainvoke(prompt)

    # 2. Chunking and Embedding
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.create_documents([text_content], metadatas=[{"source": source_name}])

    if settings.is_demo_mode:
        # Generate dummy embeddings if in demo mode
        embeddings = [[0.1] * 1536 for _ in chunks]
    else:
        embedder = OpenAIEmbeddings(model="text-embedding-3-small", api_key=settings.openai_api_key)
        embeddings = await embedder.aembed_documents([c.page_content for c in chunks])

    # 3. Database operations
    # For this hackathon, we replace existing knowledge upon new upload to keep it simple.
    await session.execute(delete(CompanyKnowledgeStructured))
    await session.execute(delete(CompanyKnowledgeChunk))

    # Insert structured
    structured_record = CompanyKnowledgeStructured(
        services=structured_data.services,
        target_industries=structured_data.target_industries,
        case_studies=structured_data.case_studies,
        pricing=structured_data.pricing,
        tech_integrations=structured_data.tech_integrations,
        exclusions=structured_data.exclusions
    )
    session.add(structured_record)

    # Insert chunks
    for chunk, emb in zip(chunks, embeddings):
        chunk_record = CompanyKnowledgeChunk(
            content=chunk.page_content,
            embedding=emb,
            metadata_=chunk.metadata
        )
        session.add(chunk_record)

    await session.commit()
    logger.info("Ingested structured data and %d chunks", len(chunks))

    return {
        "structured": structured_data.model_dump(),
        "chunks_count": len(chunks)
    }
