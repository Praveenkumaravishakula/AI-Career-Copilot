from docx import Document
from pypdf import PdfReader


def extract_text(file):
    """Return the text of an uploaded PDF, DOCX or TXT file."""
    name = file.filename.lower()

    if name.endswith(".pdf"):
        return "\n".join(page.extract_text() or "" for page in PdfReader(file.stream).pages)

    if name.endswith(".docx"):
        doc = Document(file.stream)
        lines = [p.text for p in doc.paragraphs]
        # many resumes keep their content in tables
        for table in doc.tables:
            for row in table.rows:
                lines.extend(cell.text for cell in row.cells)
        return "\n".join(lines)

    if name.endswith(".txt"):
        return file.stream.read().decode("utf-8", errors="ignore")

    raise ValueError("Please upload a PDF, DOCX or TXT file.")
