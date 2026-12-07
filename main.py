import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.resume import router as resume_router

load_dotenv()

app = FastAPI(
    title="Resume Customizer API",
    description="Tailor resumes to job descriptions using Gemini",
    version="1.0.0",
)

cors_origins = [
    o.strip().rstrip("/")
    for o in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,https://tailored-resume-frontend.vercel.app",
    ).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

app.include_router(resume_router)


@app.get("/health")
def health():
    return {"status": "ok"}
