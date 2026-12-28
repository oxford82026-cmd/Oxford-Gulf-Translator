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
    """Verify preinstalled models; never download large models in a live web worker."""
    source = source_language.strip().lower()
    target = target_language.strip().lower()
    supported = {"ar", "en", "fr", "de", "es", "it", "tr", "ur", "hi", "zh", "ja", "ru"}
    if source not in supported or target not in supported:
        raise HTTPException(400, "Unsupported language selection.")
    if source == target:
        raise HTTPException(400, "Source and target languages must be different.")
    try:
        import argostranslate.translate
        from_lang = argostranslate.translate.get_language_from_code(source)
        to_lang = argostranslate.translate.get_language_from_code(target)
        route = from_lang.get_translation(to_lang) if from_lang and to_lang else None
        if route is None:
            raise HTTPException(
                409,
                f"حزمة الترجمة {source} → {target} غير موجودة على الخادم. "
                "أعد نشر الخادم لتثبيت الحزم الافتراضية؛ لن يتم تنزيل نموذج كبير أثناء تشغيل الخدمة."
            )
        return {
            "status": "already_installed",
            "source": source,
            "target": target,
            "provider": "argos-local",
            "message": "Translation model is installed and ready."
        }
    except HTTPException:
        raise
    except ImportError as exc:
        raise HTTPException(503, "محرك Argos غير مثبت على الخادم.") from exc
    except Exception as exc:
        raise HTTPException(503, f"تعذر التحقق من حزمة الترجمة: {exc}") from exc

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
