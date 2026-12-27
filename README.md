# Oxford Gulf Translator

**Professional multilingual document translation workspace**  
A self-hostable, open-source starter for translating documents while preserving their original structure as far as the source format and translation engine allow.

> **Important:** Machine translation is not a certified/legal translation. Official documents must be reviewed and stamped by an appropriately licensed translator or authorized body before official submission.

## Current starter features
- Arabic/English right-to-left and left-to-right interface.
- Document upload endpoint with file-type and size validation.
- PDF and DOCX text extraction; DOCX output generation.
- Pluggable translation provider interface (demo provider included).
- Translation status and clear disclosure when demo mode is active.
- Docker-ready API and frontend development setup.

## Architecture
- `backend/`: Python FastAPI API, document processing and translation service.
- `frontend/`: React + Vite interface.
- `docker-compose.yml`: local development stack.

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
Open http://localhost:5173. The API runs at http://localhost:8000 and its OpenAPI docs at /docs.

## Translation engine
Set `TRANSLATION_PROVIDER` and provider credentials in the backend environment when integrating a production provider. The included demo provider intentionally returns a clearly marked placeholder and must not be used for official documents.

## Supported formats in this starter
- DOCX: extract and create translated DOCX output.
- PDF: extract text for preview; exact visual-layout preservation and scanned-PDF OCR are planned extensions.
- XLSX/PPTX and image OCR: planned extensions.

Preserving exact page layout, seals, signatures, stamps, embedded images, and fonts is format- and language-dependent. Always compare the output with the source.

## Security
- Uploaded documents are processed in memory and are not intentionally persisted by this starter.
- Configure HTTPS, authentication, rate limits, malware scanning, retention controls, and encrypted storage before public deployment.
- Never upload confidential documents to a third-party translation provider without authorization.

## License
MIT. See [LICENSE](LICENSE).
