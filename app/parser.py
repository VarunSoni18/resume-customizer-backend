import io

import pdfplumber
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from fastapi import HTTPException, UploadFile

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


async def read_resume(file: UploadFile) -> tuple[str, int]:
    filename = file.filename or ""
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in {"pdf", "docx"}:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported.")

    data = await file.read()
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File is too large. Maximum size is 5 MB.")

    if extension == "pdf":
        try:
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                text = "\n".join((page.extract_text() or "") for page in pdf.pages).strip()
        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Could not read this PDF. It may be corrupted.",
            )
    else:
        try:
            document = Document(io.BytesIO(data))
            blocks = []
            for block in document.iter_inner_content():
                if isinstance(block, Paragraph):
                    if block.text.strip():
                        blocks.append(block.text.strip())
                elif isinstance(block, Table):
                    for row in block.rows:
                        cells = [cell.text.strip() for cell in row.cells]
                        if any(cells):
                            blocks.append(" | ".join(cell for cell in cells if cell))
            text = "\n".join(blocks).strip()
        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Could not read this DOCX. It may be corrupted.",
            )

    if not text:
        raise HTTPException(
            status_code=422,
            detail=(
                "No text found in this PDF. It may be a scanned image."
                if extension == "pdf"
                else "No readable text found in this DOCX."
            ),
        )
    return text, len(data)