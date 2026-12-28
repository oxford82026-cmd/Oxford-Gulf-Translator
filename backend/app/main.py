import os
import unicodedata
from pathlib import Path
from io import BytesIO
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from .auth import router as auth_router, require_user
from .services.documents import extract_text, make_docx, SUPPORTED
from .services.translator import get_translator, TranslationModelMissing

app = FastAPI(
    title="Oxford Gulf Translator API",
    description="Multilingual document translation with local Argos models. Machine output is not certified.",
    version="0.3.0",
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
    return {"status": "ok", "service": "Oxford Gulf Translator", "version": "0.3.0"}


@app.get("/api/formats")
def formats():
    return {"accepted_extensions": sorted(SUPPORTED), "output_format": ".docx"}


@app.get("/api/languages")
def language_status(current_user: str = Depends(require_user)):
    try:
        import argostranslate.translate
        installed = sorted({lang.code for lang in argostranslate.translate.get_installed_languages()})
    except ImportError:
        installed = []
    return {
        "provider": os.getenv("TRANSLATION_PROVIDER", "argos"),
        "installed_language_codes": installed,
        "note": "Install each required language direction. Model files are stored on this server.",
    }


@app.post("/api/languages/install")
def install_language_pair(
    source_language: str = Form(...),
    target_language: str = Form(...),
    current_user: str = Depends(require_user),
):
    source = source_language.strip().lower()
    target = target_language.strip().lower()
    if source not in {"ar", "en", "fr", "de", "es", "it", "tr", "ur", "hi", "zh", "ja", "ru"} or target not in {"ar", "en", "fr", "de", "es", "it", "tr", "ur", "hi", "zh", "ja", "ru"}:
        raise HTTPException(400, "Unsupported language selection.")
    if source == target:
        raise HTTPException(400, "Source and target languages must be different.")
    try:
        import argostranslate.package
        import argostranslate.translate
        argostranslate.package.update_package_index()
        available = argostranslate.package.get_available_packages()
        def has_route(from_code, to_code):
            from_lang = argostranslate.translate.get_language_from_code(from_code)
            to_lang = argostranslate.translate.get_language_from_code(to_code)
            return bool(from_lang and to_lang and from_lang.get_translation(to_lang))

        if has_route(source, target):
            return {"status": "already_installed", "source": source, "target": target}

        # Prefer a direct model; otherwise install an English pivot route when available.
        pairs = [(source, target)] if any(p.from_code == source and p.to_code == target for p in available) else [(source, "en"), ("en", target)]
        for from_code, to_code in pairs:
            if from_code == to_code or has_route(from_code, to_code):
                continue
            model = next((p for p in available if p.from_code == from_code and p.to_code == to_code), None)
            if model is None:
                raise HTTPException(404, f"No free Argos model is listed for {from_code} → {to_code}.")
            argostranslate.package.install_from_path(model.download())
        return {"status": "installed", "source": source, "target": target, "provider": "argos-local"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"Could not install language model: {exc}") from exc


@app.post("/api/translate")
async def translate_document(
    file: UploadFile = File(...),
    source_language: str = Form("auto"),
    target_language: str = Form("ar"),
    current_user: str = Depends(require_user),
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
        # Normalize Arabic presentation forms and compatibility glyphs before language detection.
        source_text = unicodedata.normalize("NFKC", source_text)
    except Exception as exc:
        raise HTTPException(400, f"Could not read document: {exc}") from exc
    if not source_text.strip():
        raise HTTPException(422, "No text could be recognized. Make sure the scan is clear and contains Arabic or English text; OCR supports up to 40 PDF pages.")
    try:
        result = get_translator().translate(source_text, source_language, target_language)
    except TranslationModelMissing as exc:
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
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
