# Oxford Gulf Translator

Open-source multilingual document extraction and translation workspace.

## Accepted input formats
DOCX, PDF (text-based), TXT, Markdown, CSV, TSV, XLSX, PPTX, HTML, RTF, ODT, JSON and XML. The result is always generated as an editable Word DOCX file.

## Real translation engine
The backend uses **Argos Translate** (open source, offline-capable neural machine translation). The server does not send document text to a commercial translation API. The Docker image preinstalls both English → Arabic and Arabic → English models from the official Argos package index, so those directions are ready immediately after deployment. Other language directions can be installed from the app's language section while online. Auto source-language detection is supported.

Language models are installed on the backend host, not bundled in the Android APK or Windows installer. Therefore, the current mobile/desktop offline mode still queues files for later upload; it does not translate locally while disconnected. The two default language models are baked into the Docker image and survive ordinary restarts; a new deployment rebuilds them. Additional models installed at runtime on Render Free are ephemeral and may be lost after a restart or redeploy. Memory limits may constrain larger models. For reliable persistent server-side models, use a host with persistent disk; for true device-offline translation, a separate desktop/mobile model-packaging build is required.

**Not literally every file format is supported.** Legacy binary Office formats (DOC/XLS/PPT), image-only documents, scanned PDFs, audio/video, archives and proprietary formats require conversion or additional modules. Scanned documents need OCR (for example Tesseract) before text can be extracted.

## Translation status
The backend uses the local Argos neural translation engine by default. The Docker image preinstalls English → Arabic and Arabic → English models during image build; other language directions are not guaranteed to be available. The API verifies model availability before translation and returns an explicit error if a requested model is missing. Never treat machine output as certified legal translation.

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


## Desktop EXE and Android APK
GitHub Actions builds a Windows portable EXE and an Android debug APK. Open the repository's **Actions** tab, select **Build desktop and Android apps**, and download the artifacts from a successful run. The APK is a debug-signed installable build, not a Play Store release-signed package.

Both apps call the backend API. Set the GitHub repository variable `VITE_API_URL` to the public HTTPS URL of your deployed API before building; without it, the app falls back to `http://localhost:8000`, which is only suitable for local development. Deploy the backend with HTTPS and persistent storage before using the mobile app remotely.

## Owner account and login
On first launch, create the owner username and a password of at least 12 characters. Only the first account can be created. Passwords are stored as salted scrypt hashes in SQLite; session tokens are signed with a private key generated on the server and persisted beside the database. Keep the database and its `.auth_token_secret` file private and backed up together. Set `AUTH_TOKEN_SECRET` to a long random secret in production if you prefer managing the signing key yourself.

## Offline-ready behavior
The frontend includes a service worker that caches the app shell after the first successful online visit. After the owner has signed in once, the saved session allows opening the workspace offline on that same device. Documents selected while offline are stored in that device's IndexedDB queue and uploaded automatically when connectivity returns; the resulting DOCX files are downloaded after successful server processing.

Offline mode does **not** run document extraction or translation locally. It queues files for later server processing. Real offline translation requires bundling a local translation model and its language data, which is a separate, device-specific feature. Do not rely on browser storage as the only copy of important documents.

