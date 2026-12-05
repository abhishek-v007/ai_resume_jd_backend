import io
from pathlib import Path

import pdfplumber
from docx import Document
from fastapi import HTTPException


ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
    "application/octet-stream",
}


def validate_file(filename: str, content_type: str | None, size: int, max_size_mb: int) -> str:
    if not filename:
        raise HTTPException(status_code=400, detail="No file provided.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{ext}'. Only PDF and DOCX are supported.",
        )

    max_bytes = max_size_mb * 1024 * 1024
    if size > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {max_size_mb}MB.",
        )

    if content_type and content_type not in ALLOWED_CONTENT_TYPES:
        # Some browsers send odd MIME types; extension check above is primary.
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported content type: {content_type}",
            )

    return ext


def extract_text_from_pdf(data: bytes) -> str:
    parts: list[str] = []
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ""
                if text.strip():
                    parts.append(text)
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to parse PDF: {exc}",
        ) from exc

    return "\n\n".join(parts).strip()


def extract_text_from_docx(data: bytes) -> str:
    try:
        doc = Document(io.BytesIO(data))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        # Also pull table cells if present
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text.strip())
        return "\n".join(paragraphs).strip()
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to parse DOCX: {exc}",
        ) from exc


def extract_resume_text(filename: str, data: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        text = extract_text_from_pdf(data)
    elif ext == ".docx":
        text = extract_text_from_docx(data)
    else:
        raise HTTPException(status_code=400, detail="Unsupported file type.")

    if not text or len(text) < 20:
        raise HTTPException(
            status_code=400,
            detail="Could not extract enough text from the resume. Try a different file.",
        )
    return text
