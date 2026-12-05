import os

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from fastapi import Response  # noqa: E402

from .docx_export import build_docx  # noqa: E402
from .llm import CustomizedResume, customize_resume  # noqa: E402
from .parser import read_resume  # noqa: E402

MIN_JD_LENGTH = 50
MAX_JD_LENGTH = 15000

app = FastAPI()

origins = [
    o.strip()
    for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/extract")
async def extract(file: UploadFile = File(...)):
    text, size = await read_resume(file)
    return {"filename": file.filename, "size_bytes": size, "text": text}


@app.post("/customize")
async def customize(jd_text: str = Form(...), file: UploadFile = File(...)):
    jd_text = jd_text.strip()
    if len(jd_text) < MIN_JD_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Job description is too short. Use at least {MIN_JD_LENGTH} characters.",
        )
    if len(jd_text) > MAX_JD_LENGTH:
        raise HTTPException(status_code=400, detail="Job description is too long.")

    resume_text, _ = await read_resume(file)
    result = await customize_resume(jd_text, resume_text)
    return result

@app.post("/download/docx")
def download_docx(resume: CustomizedResume):
    content = build_docx(resume)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": 'attachment; filename="customized_resume.docx"'},
    )