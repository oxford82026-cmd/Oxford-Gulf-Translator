# Oxford Gulf Translator

Open-source multilingual document extraction and translation workspace.

## Accepted input formats
DOCX, PDF (text-based), TXT, Markdown, CSV, TSV, XLSX, PPTX, HTML, RTF, ODT, JSON and XML. The result is always generated as an editable Word DOCX file.

**Not literally every file format is supported.** Legacy binary Office formats (DOC/XLS/PPT), image-only documents, scanned PDFs, audio/video, archives and proprietary formats require conversion or additional modules. Scanned documents need OCR (for example Tesseract) before text can be extracted.

## Important translation status
The current built-in provider is a demo placeholder. It proves the upload, extraction and Word-export workflow but does not perform a real translation. Configure a production translation provider before using it for translation work. Never treat machine output as certified legal translation.

## Run locally

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. API docs: http://localhost:8000/docs.

## API
- `GET /api/health`: health check.
- `GET /api/formats`: supported extensions and output format.
- `POST /api/translate`: upload a supported file and receive a DOCX response.

## Security and fidelity
Uploads are processed in memory and are not intentionally persisted. Configure HTTPS, authentication, rate limits, malware scanning and retention controls before public deployment. Text extraction does not preserve original page layout, charts, images, seals, signatures or complex tables exactly. Always review exported documents.

## License
MIT.
