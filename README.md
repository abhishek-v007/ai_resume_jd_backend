# TailorResume — Backend API

Python FastAPI service that parses resumes (PDF/DOCX), calls Gemini to tailor them to a job description, and exports PDF downloads.

## Stack

- FastAPI + Uvicorn
- Gemini (`gemini-4-hydrogen`)
- pdfplumber, python-docx, reportlab

## Related repos

- Frontend: https://github.com/abhishek-v007/ai_resume_jd_frontend
- Backend (this repo): https://github.com/abhishek-v007/ai_resume_jd_backend

## Local setup

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Set GEMINI_API_KEY in .env

uvicorn main:app --reload --port 8001
```

Health: http://localhost:8001/health  
Docs: http://localhost:8001/docs

## Environment

| Variable | Description |
|----------|-------------|
| `GEMINI_API_KEY` | Google AI Studio API key |
| `CORS_ORIGINS` | Comma-separated allowed origins |
| `MAX_FILE_SIZE_MB` | Max upload size (default `5`) |
| `GEMINI_MODEL` | Default `gemini-4-hydrogen` |

Never commit real API keys.

## API

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/api/customize` | Customize resume (multipart: `jd`, `resume`) |
| `POST` | `/api/customize/stream` | SSE streaming customize |
| `POST` | `/api/cover-letter` | Generate cover letter |
| `POST` | `/api/download` | Download resume PDF |
| `POST` | `/api/download/cover-letter` | Download cover letter PDF |

## Deploy (Render)

1. Create a Web Service from this repo
2. Build: `pip install -r requirements.txt`
3. Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Set env vars: `GEMINI_API_KEY`, `CORS_ORIGINS` (your Vercel frontend URL), `GEMINI_MODEL`

## License

MIT
