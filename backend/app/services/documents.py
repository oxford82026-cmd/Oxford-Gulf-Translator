from io import BytesIO, StringIO
from pathlib import Path
from csv import reader as csv_reader
from html.parser import HTMLParser
import json
import zipfile

from docx import Document
from pypdf import PdfReader
from openpyxl import load_workbook
from pptx import Presentation
from striprtf.striprtf import rtf_to_text
from odf.opendocument import load as load_odt
from odf.text import P, H
from odf import teletype

SUPPORTED = {
    ".docx", ".pdf", ".txt", ".md", ".csv", ".tsv", ".xlsx",
    ".pptx", ".html", ".htm", ".rtf", ".odt", ".json", ".xml",
    ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"
}
OCR_MAX_PDF_PAGES = 40

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        value = data.strip()
        if value:
            self.parts.append(value)

def _docx_text(data: bytes) -> str:
    doc = Document(BytesIO(data))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(parts)

def _xlsx_text(data: bytes) -> str:
    book = load_workbook(BytesIO(data), read_only=True, data_only=True)
    lines = []
    for sheet in book.worksheets:
        lines.append(f"[{sheet.title}]")
        for row in sheet.iter_rows(values_only=True):
            values = [str(v) if v is not None else "" for v in row]
            if any(values):
                lines.append(" | ".join(values))
    return "\n".join(lines)

def _pptx_text(data: bytes) -> str:
    deck = Presentation(BytesIO(data))
    slides = []
    for index, slide in enumerate(deck.slides, start=1):
        slides.append(f"[Slide {index}]")
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False) and shape.text.strip():
                slides.append(shape.text.strip())
            if getattr(shape, "has_table", False):
                for row in shape.table.rows:
                    slides.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(slides)

def _odt_text(data: bytes) -> str:
    document = load_odt(BytesIO(data))
    nodes = document.getElementsByType(P) + document.getElementsByType(H)
    return "\n".join(teletype.extractText(node) for node in nodes if teletype.extractText(node).strip())

def _ocr_image(image) -> str:
    try:
        import pytesseract
        from PIL import Image
        if not isinstance(image, Image.Image):
            image = Image.open(BytesIO(image))
        image = image.convert("RGB")
        return pytesseract.image_to_string(image, lang="ara+eng", config="--psm 3").strip()
    except Exception as exc:
        raise ValueError(f"OCR failed. Check that Tesseract Arabic and English language data are installed: {exc}") from exc

def _pdf_text_with_ocr(data: bytes) -> str:
    reader = PdfReader(BytesIO(data))
    if len(reader.pages) > OCR_MAX_PDF_PAGES:
        raise ValueError(f"PDF has {len(reader.pages)} pages; OCR is limited to {OCR_MAX_PDF_PAGES} pages per file.")
    try:
        import fitz
        from PIL import Image
    except ImportError as exc:
        raise ValueError("OCR support for scanned PDFs is not installed on this server.") from exc
    try:
        pdf = fitz.open(stream=data, filetype="pdf")
        pages = []
        for index, page in enumerate(pdf):
            text = (reader.pages[index].extract_text() or "").strip()
            if not text:
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.open(BytesIO(pix.tobytes("png")))
                text = _ocr_image(image)
            pages.append(text)
        return "\n\n".join(text for text in pages if text).strip()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Could not OCR scanned PDF: {exc}") from exc

def extract_text(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED:
        raise ValueError(f"Unsupported format: {suffix or 'unknown'}")
    if suffix == ".docx":
        return _docx_text(data)
    if suffix == ".pdf":
        return _pdf_text_with_ocr(data)
    if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}:
        return _ocr_image(data)
    if suffix in {".txt", ".md", ".csv", ".tsv", ".json", ".xml"}:
        encoding = "utf-8-sig"
        text = data.decode(encoding, errors="replace")
        if suffix == ".tsv":
            rows = csv_reader(StringIO(text), delimiter="\t")
            return "\n".join(" | ".join(row) for row in rows)
        if suffix == ".csv":
            rows = csv_reader(StringIO(text))
            return "\n".join(" | ".join(row) for row in rows)
        if suffix == ".json":
            try:
                return json.dumps(json.loads(text), ensure_ascii=False, indent=2)
            except json.JSONDecodeError:
                return text
        return text
    if suffix in {".html", ".htm"}:
        parser = TextExtractor()
        parser.feed(data.decode("utf-8", errors="replace"))
        return "\n".join(parser.parts)
    if suffix == ".rtf":
        return rtf_to_text(data.decode("utf-8", errors="replace"))
    if suffix == ".xlsx":
        return _xlsx_text(data)
    if suffix == ".pptx":
        return _pptx_text(data)
    if suffix == ".odt":
        return _odt_text(data)
    raise ValueError("This file format is not supported.")

def make_docx(text: str) -> bytes:
    doc = Document()
    for paragraph in text.splitlines():
        doc.add_paragraph(paragraph)
    output = BytesIO()
    doc.save(output)
    return output.getvalue()
