import os
from pathlib import Path
from io import BytesIO
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from .auth import router as auth_router, require_user
from .services.documents import extract_text, make_docx, SUPPORTED
from .services.translator import get_translator

app = FastAPI(
    title="Oxford Gulf Translator API",
    description="Multilingual document extraction and Word export API. Machine output is not certified.",
    version="0.2.0",
)

app.include_router(auth_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Oxford Gulf Translator", "version": "0.2.0"}

@app.get("/api/formats")
def formats():
    return {"accepted_extensions": sorted(SUPPORTED), "output_format": ".docx"}

@app.post("/api/translate")
async def translate_document(
    file: UploadFile = File(...),
    source_language: str = Form("auto"),
    target_language: str = Form("ar"),
    current_user: str = __import__("fastapi").Depends(require_user),
):
    filename = Path(file.filename or "document").name
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED:
        accepted = ", ".join(sorted(SUPPORTED))
        raise HTTPException(415, f"Unsupported format. Accepted formats: {accepted}")
    data = await file.read()
    if not data:
        raise HTTPException(400, "The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File exceeds the {MAX_UPLOAD_MB} MB limit.")
    try:
        source_text = extract_text(filename, data)
    except Exception as exc:
        raise HTTPException(400, f"Could not read document: {exc}") from exc
    if not source_text.strip():
        raise HTTPException(422, "No extractable text found. Scanned PDFs and image-only files need OCR.")
    result = get_translator().translate(source_text, source_language, target_language)
    output = make_docx(result.text)
    headers = {
        "Content-Disposition": 'attachment; filename="oxford-gulf-translation.docx"',
        "X-Translation-Provider": result.provider,
        "X-Demo-Mode": str(result.is_demo).lower(),
        "X-Source-Format": suffix.lstrip("."),
    }
    return StreamingResponse(
        BytesIO(output),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers=headers,
    )
