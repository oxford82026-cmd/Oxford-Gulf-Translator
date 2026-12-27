from io import BytesIO
from pathlib import Path
from docx import Document
from pypdf import PdfReader

SUPPORTED = {".docx", ".pdf"}

def extract_text(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".docx":
        doc = Document(BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    raise ValueError("Unsupported file type. Upload a DOCX or text-based PDF.")

def make_docx(text: str) -> bytes:
    doc = Document()
    for paragraph in text.splitlines():
        doc.add_paragraph(paragraph)
    output = BytesIO()
    doc.save(output)
    return output.getvalue()
