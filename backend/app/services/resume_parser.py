import fitz
from fastapi import HTTPException, UploadFile
from app.core.config import settings

async def extract_pdf_text(file: UploadFile) -> tuple[str, str]:
    filename = file.filename or "resume.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=415, detail="Phase 1 supports PDF resumes only")
    data = await file.read()
    if len(data) > settings.max_resume_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Resume exceeds {settings.max_resume_mb} MB limit")
    try:
        doc = fitz.open(stream=data, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc).strip()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Could not read PDF resume") from exc
    if not text:
        raise HTTPException(status_code=422, detail="No selectable text found; scanned PDFs need OCR, planned for a later phase")
    return filename, text
