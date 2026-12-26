from pathlib import Path
from pypdf import PdfReader


class Overflow(ValueError):
    pass


def verify(path: Path, email: str) -> None:
    pdf = PdfReader(path)
    if len(pdf.pages) != 1:
        raise Overflow("Expected exactly one page")
    text = pdf.pages[0].extract_text()
    if email not in text or any(s not in text.lower() for s in ("education", "projects", "skills")):
        raise ValueError("Missing or unreadable PDF content")
