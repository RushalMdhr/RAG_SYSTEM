"""Document-ingestion API route declarations."""
from typing import Literal

from fastapi import APIRouter, UploadFile, File, HTTPException, Form, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.ingestion_service import process_document


router = APIRouter(
    prefix="/documents",
    tags=["Document Ingestion"]
)


@router.post("/tester")
async def tester():
    return {
            "k xa sathi" : "thik xau??"
        }

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    strategy: Literal["fixed", "recursive"] = Form("recursive"),
    chunk_size: int = Form(1000),
    overlap: int = Form(200),
    db: AsyncSession = Depends(get_db),
):

    # 1. Validate file extension
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required"
        )

    allowed_extensions = [".pdf", ".txt"]

    extension = "." + file.filename.split(".")[-1].lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported"
        )

    # 2. Read uploaded file
    content = await file.read()

    # 3. Validate empty files
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise HTTPException(
            status_code=400,
            detail="Invalid chunk size or overlap",
        )
    try:
        result = await process_document(
            content=content,
            filename=file.filename,
            file_type=extension,
            strategy=strategy,
            chunk_size=chunk_size,
            overlap=overlap,
            db=db,
        )

        return {
            "message": "Document ingested successfully",
            **result,
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Document ingestion failed",
        ) from exc
    # 4. Return file information
    return {
        "message": "Document processed successfully",
        "filename": file.filename,
        "file_type": extension,
        "size_bytes": len(content),
        "extracted_characters": len(extracted_text),
        "text_preview": extracted_text[:500],
        "chunking_strategy": strategy,
        "total_chunks": len(chunks),
        "chunks_preview": chunks[:3],
    }