import json
import os

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response, StreamingResponse

from models.schemas import (
    CoverLetterDownloadRequest,
    CoverLetterRequest,
    CoverLetterResponse,
    CustomizeResponse,
    DownloadRequest,
)
from services.llm import (
    customize_resume,
    generate_cover_letter,
    parse_customized_resume,
    stream_customize_resume,
)
from services.parser import extract_resume_text, validate_file
from services.pdf_export import build_cover_letter_pdf, build_resume_pdf

router = APIRouter(prefix="/api", tags=["resume"])

MIN_JD_LENGTH = 50


def _max_file_size_mb() -> int:
    try:
        return int(os.getenv("MAX_FILE_SIZE_MB", "5"))
    except ValueError:
        return 5


def _validate_jd(jd: str) -> str:
    cleaned = (jd or "").strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Job description is required.")
    if len(cleaned) < MIN_JD_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Job description is too short. Please paste at least {MIN_JD_LENGTH} characters.",
        )
    return cleaned


@router.post("/customize", response_model=CustomizeResponse)
async def customize(
    jd: str = Form(...),
    resume: UploadFile = File(...),
):
    print("[api] POST /api/customize received")
    jd_text = _validate_jd(jd)
    data = await resume.read()
    validate_file(resume.filename or "", resume.content_type, len(data), _max_file_size_mb())
    resume_text = extract_resume_text(resume.filename or "resume.pdf", data)
    customized = customize_resume(jd_text, resume_text)
    print("[api] POST /api/customize completed")
    return CustomizeResponse(resume=customized, original_text=resume_text)


@router.post("/customize/stream")
async def customize_stream(
    jd: str = Form(...),
    resume: UploadFile = File(...),
):
    """SSE stream of LLM tokens, ending with a `result` event containing parsed JSON."""
    jd_text = _validate_jd(jd)
    data = await resume.read()
    validate_file(resume.filename or "", resume.content_type, len(data), _max_file_size_mb())
    resume_text = extract_resume_text(resume.filename or "resume.pdf", data)

    def event_generator():
        accumulated = []
        try:
            # Send original text first so the client can keep it for cover letter
            yield f"event: meta\ndata: {json.dumps({'original_text': resume_text})}\n\n"

            for chunk in stream_customize_resume(jd_text, resume_text):
                accumulated.append(chunk)
                yield f"event: token\ndata: {json.dumps({'text': chunk})}\n\n"

            raw = "".join(accumulated)
            customized = parse_customized_resume(raw)
            payload = {
                "resume": customized.model_dump(),
                "original_text": resume_text,
            }
            yield f"event: result\ndata: {json.dumps(payload)}\n\n"
        except HTTPException as exc:
            yield f"event: error\ndata: {json.dumps({'detail': exc.detail})}\n\n"
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/cover-letter", response_model=CoverLetterResponse)
async def cover_letter(body: CoverLetterRequest):
    jd_text = _validate_jd(body.jd)
    letter = generate_cover_letter(jd_text, body.resume_text, body.customized_summary)
    return CoverLetterResponse(cover_letter=letter)


@router.post("/download")
async def download(body: DownloadRequest):
    name = body.candidate_name or body.resume.contact.name or "Resume"
    pdf_bytes = build_resume_pdf(body.resume, name)
    filename = f"{name.replace(' ', '_')}_resume.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/download/cover-letter")
async def download_cover_letter(body: CoverLetterDownloadRequest):
    name = body.candidate_name or "Cover Letter"
    pdf_bytes = build_cover_letter_pdf(body.cover_letter, name)
    filename = f"{name.replace(' ', '_')}_cover_letter.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
