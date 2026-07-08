import io

from docx import Document

from modules.editors import docx_editor, pdf_editor, text_editor


def test_text_roundtrip():
    original = "Hello there.\nThis is a test."
    data = text_editor.write_text(original)
    assert text_editor.read_text(data) == original


def test_docx_read_extracts_paragraphs():
    doc = Document()
    doc.add_paragraph("First paragraph.")
    doc.add_paragraph("Second paragraph.")
    buf = io.BytesIO()
    doc.save(buf)

    text = docx_editor.read_docx(buf.getvalue())

    assert "First paragraph." in text
    assert "Second paragraph." in text


def test_docx_write_produces_readable_document():
    corrected = "Line one.\nLine two."
    data = docx_editor.write_docx(corrected)

    text = docx_editor.read_docx(data)

    assert "Line one." in text
    assert "Line two." in text


def test_pdf_read_truncates_long_text(monkeypatch):
    class FakePage:
        def extract_text(self):
            return "x" * 1000

    class FakeReader:
        def __init__(self, _stream):
            self.pages = [FakePage() for _ in range(300)]

    monkeypatch.setattr(pdf_editor, "PdfReader", FakeReader)
    monkeypatch.setattr(pdf_editor, "MAX_CHARS", 2500)

    text = pdf_editor.read_pdf_text(b"fake-pdf-bytes")

    assert len(text) == 2500
