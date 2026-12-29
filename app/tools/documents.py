"""Bounded local file extraction; never executes a document or follows links."""
import base64
import binascii
import io
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from ..config import MAX_FILE_BYTES, MAX_TEXT_CHARS


class DocumentError(ValueError):
    pass


def _docx_text(data):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            info = z.getinfo("word/document.xml")
            if info.file_size > 3_000_000:
                raise DocumentError("The DOCX document is too large to process safely.")
            xml = z.read(info)
            if b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
                raise DocumentError("Unsupported XML declaration.")
            root = ET.fromstring(xml)
            ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            return "\n".join("".join(t.text or "" for t in p.iter(ns + "t")) for p in root.iter(ns + "p"))
    except (zipfile.BadZipFile, KeyError, ET.ParseError, RuntimeError) as exc:
        raise DocumentError("Invalid or unreadable DOCX file.") from exc


def _pdf_text(data):
    try:
        import fitz
        with fitz.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass:
                raise DocumentError("Password-protected PDFs are not supported.")
            if len(doc) > 30:
                raise DocumentError("Please use a PDF with at most 30 pages.")
            return "\n".join(page.get_text(sort=True) for page in doc)
    except DocumentError:
        raise
    except ImportError as exc:
        raise DocumentError("Install the PDF dependency using requirements.txt.") from exc
    except Exception as exc:
        raise DocumentError("Invalid or unreadable PDF file.") from exc


def read_resume(text="", filename="", encoded=""):
    if encoded:
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise DocumentError("The file upload is invalid.") from exc
        if len(raw) > MAX_FILE_BYTES:
            raise DocumentError("Resume files must be 5 MB or smaller.")
        suffix = Path(filename).suffix.lower()
        if suffix == ".txt":
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise DocumentError("Please use a UTF-8 text file.") from exc
        elif suffix == ".pdf":
            text = _pdf_text(raw)
        elif suffix == ".docx":
            text = _docx_text(raw)
        else:
            raise DocumentError("Use a PDF, DOCX or TXT resume.")
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n").strip()
    text = re.sub(r"[\t ]+", " ", text)
    if len(text) > MAX_TEXT_CHARS:
        raise DocumentError("Resume text is too long.")
    if len(text) < 10 or not any(c.isalpha() for c in text):
        raise DocumentError("No readable resume text. For scanned PDFs, use OCR first or paste the text.")
    return text
