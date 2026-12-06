# Resume Customizer: Backend

FastAPI service that parses a resume PDF, sends it with a job description to an LLM, and returns a tailored resume as JSON. It can also turn that JSON into a `.docx` file.

## Tech stack

- Python 3.12
- FastAPI + Uvicorn
- pdfplumber (PDF text extraction)
- python-docx (DOCX export)
- Pydantic (response validation)
- Groq API, model `openai/gpt-oss-120b`

## Setup

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `LLM_API_KEY` in `.env` (free key: <https://console.groq.com/keys>), then run:
```powershell
uvicorn app.main:app --reload --port 8000
```

```bash
uvicorn app.main:app --reload --port 8000
```

- Health check: <http://127.0.0.1:8000/health>
- Interactive docs: <http://127.0.0.1:8000/docs>

## Environment variables

| Variable | Description | Example |
|---|---|---|
| `LLM_API_KEY` | Groq API key. Never commit it. | `gsk_...` |
| `LLM_MODEL` | Groq model name | `openai/gpt-oss-120b` |
| `ALLOWED_ORIGINS` | Comma-separated origins allowed by CORS | `http://localhost:3000` |

## Endpoints

### `GET /health`

Returns `{"status": "ok"}`.

### `POST /extract`

Multipart form with one field, `file` (a PDF). Returns the file name, size in bytes and the extracted text.

### `POST /customize`

Multipart form:

| Field | Type | Rules |
|---|---|---|
| `jd_text` | string | at least 50 and at most 15,000 characters |
| `file` | PDF | up to 5 MB, must contain selectable text |

Example (use `curl.exe` in Windows PowerShell):

```bash
curl -X POST http://127.0.0.1:8000/customize \
  -F "jd_text=<paste the full job description here>" \
  -F "file=@resume.pdf"
```

Response shape:

```json
{
  "name": "string",
  "contact": "string",
  "summary": "string",
  "skills": ["string"],
  "experience": [
    { "title": "string", "company": "string", "dates": "string", "bullets": ["string"] }
  ],
  "projects": [{ "name": "string", "bullets": ["string"] }],
  "education": ["string"],
  "missing_keywords": ["string"],
  "match_score": 0
}
```

### `POST /download/docx`

Send the resume JSON (the fields above, without `missing_keywords` and `match_score` if you like) as the request body. Returns `customized_resume.docx`.

## How it works

1. `parser.py` validates the upload (PDF only, not empty, up to 5 MB) and extracts the text with pdfplumber.
2. `prompts.py` holds the system prompt and builds the user prompt from the JD and the resume text.
3. `llm.py` calls Groq in JSON mode, parses the reply into a Pydantic model, and retries once if the reply is not valid JSON.
4. `main.py` exposes the routes, validates the JD, and configures CORS from `ALLOWED_ORIGINS`.
5. `docx_export.py` builds the Word document from the resume JSON.

## Prompt rules (summary)

- Use only facts that are in the resume; never invent skills, employers, dates or numbers.
- Rewrite the summary around the JD's role, using the JD's keywords only where true.
- List matching skills first and remove nothing.
- Keep every role and project; put the most relevant bullets first; keep all numbers.
- Return at most 8 missing keywords as suggestions only, never inserted into the resume. Do not list alternatives the resume already covers.
- Return a strict `match_score` for the original resume.
- Output JSON only.

## Error responses

| Status | When |
|---|---|
| 400 | Not a PDF, empty file, unreadable PDF, JD too short or too long |
| 413 | File larger than 5 MB |
| 422 | PDF has no extractable text (probably scanned) |
| 429 | LLM rate limit reached |
| 502 | LLM call failed or returned an invalid response after one retry |
| 500 | Server is missing `LLM_API_KEY` |

Errors are returned as `{"detail": "message"}` and the frontend shows the message to the user.

## Deploy on Render

- Service type: Web Service, root directory `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Environment variables: `LLM_API_KEY`, `LLM_MODEL`, `ALLOWED_ORIGINS` (exact frontend URL, no trailing slash), `PYTHON_VERSION=3.12.3`

On the free plan the service sleeps when idle and the first request can take up to a minute.

## Frontend set-up instruction are defined in readme file of resume-customizer-frontend repsitory.

## Known limitations

- No OCR, so scanned PDFs are rejected.
- Subject to the Groq free-tier rate limits.
