from pathlib import Path

from bidi.algorithm import get_display
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


def find_font():
    candidates = [
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    return None


def prepare_text(text, language):
    if language == "he":
        return get_display(text)
    return text


def export_resume_pdf(output_path, language, name, sections):
    font_path = find_font()
    font_name = "ResumeFont"
    if font_path:
        pdfmetrics.registerFont(TTFont(font_name, font_path))
    else:
        font_name = "Helvetica"

    pdf = canvas.Canvas(str(output_path), pagesize=A4)
    width, height = A4
    right = width - 18 * mm
    left = 18 * mm
    top = height - 18 * mm
    y = top

    pdf.setFillColor(HexColor("#0f172a"))
    pdf.setFont(font_name, 22)
    pdf.drawRightString(right, y, prepare_text(name, language)) if language == "he" else pdf.drawString(left, y, name)
    y -= 12 * mm

    pdf.setStrokeColor(HexColor("#2563eb"))
    pdf.setLineWidth(1.2)
    pdf.line(left, y, right, y)
    y -= 10 * mm

    for section in sections:
        title = prepare_text(section["title"], language)
        if y < 35 * mm:
            pdf.showPage()
            y = top
            pdf.setFont(font_name, 22)

        pdf.setFillColor(HexColor("#1d4ed8"))
        pdf.setFont(font_name, 13)
        if language == "he":
            pdf.drawRightString(right, y, title)
        else:
            pdf.drawString(left, y, title)
        y -= 7 * mm

        pdf.setFillColor(HexColor("#334155"))
        pdf.setFont(font_name, 10)
        for paragraph in section["paragraphs"]:
            if not paragraph.strip():
                continue
            prepared = prepare_text(paragraph.strip(), language)
            max_width = width - 36 * mm
            words = prepared.split()
            lines = []
            line = ""
            for word in words:
                candidate = f"{line} {word}".strip()
                if pdf.stringWidth(candidate, font_name, 10) <= max_width:
                    line = candidate
                else:
                    if line:
                        lines.append(line)
                    line = word
            if line:
                lines.append(line)

            for line_text in lines:
                if y < 18 * mm:
                    pdf.showPage()
                    y = top
                    pdf.setFont(font_name, 10)
                if language == "he":
                    pdf.drawRightString(right, y, line_text)
                else:
                    pdf.drawString(left, y, line_text)
                y -= 5 * mm
            y -= 2 * mm
        y -= 4 * mm

    pdf.save()
    return output_path
