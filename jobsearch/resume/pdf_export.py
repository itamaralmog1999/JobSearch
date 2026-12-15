from pathlib import Path
import re

from bidi.algorithm import get_display
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from pypdf import PdfReader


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


def count_pdf_pages(output_path):
    reader = PdfReader(str(output_path))
    return len(reader.pages)


def wrap_text(pdf, text, font_name, font_size, max_width):
    lines = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if pdf.stringWidth(candidate, font_name, font_size) <= max_width:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def split_contact_links(raw_links):
    if not raw_links:
        return []
    values = re.split(r"[\n|,]+", raw_links)
    return list(dict.fromkeys(
        value.strip().rstrip(".")
        for value in values
        if value.strip()
    ))


def estimate_pdf_pages(language, name, sections, contact=None):
    font_path = find_font()
    font_name = "ResumeFont"
    if font_path:
        try:
            pdfmetrics.registerFont(TTFont(font_name, font_path))
        except Exception:
            font_name = "Helvetica"
    else:
        font_name = "Helvetica"

    from io import BytesIO
    pdf = canvas.Canvas(BytesIO(), pagesize=A4)
    width, height = A4
    y = height - 10 * mm
    y -= 8 * mm
    y -= 6 * mm

    contact = contact or {}
    contact_items = [
        contact.get("email"),
        contact.get("phone"),
        *split_contact_links(contact.get("links")),
    ]
    contact_items = [item for item in contact_items if item]
    for item in contact_items:
        lines = wrap_text(pdf, prepare_text(item, language), font_name, 8.5, width - 20 * mm)
        y -= len(lines) * 4 * mm
    y -= 8 * mm

    for section in sections:
        y -= 6 * mm
        for paragraph in section["paragraphs"]:
            if not paragraph.strip():
                continue
            lines = wrap_text(
                pdf,
                prepare_text(paragraph.strip(), language),
                font_name,
                9.5,
                width - 20 * mm,
            )
            y -= len(lines) * 4.6 * mm + 1 * mm
        y -= 2.5 * mm

    return 1 if y >= 18 * mm else 2


def export_resume_pdf(output_path, language, name, sections, contact=None):
    contact = contact or {}
    font_path = find_font()
    font_name = "ResumeFont"
    if font_path:
        pdfmetrics.registerFont(TTFont(font_name, font_path))
    else:
        font_name = "Helvetica"

    pdf = canvas.Canvas(str(output_path), pagesize=A4)
    width, height = A4
    right = width - 10 * mm
    left = 10 * mm
    top = height - 10 * mm
    y = top
    font_size = 9.5
    title_size = 11.5
    line_height = 4.6 * mm
    section_gap = 2.5 * mm

    pdf.setFillColor(HexColor("#0f172a"))
    pdf.setFont(font_name, 18)
    if language == "he":
        pdf.drawRightString(right, y, prepare_text(name, language))
    else:
        pdf.drawString(left, y, name)
    y -= 8 * mm

    contact_items = []
    if contact.get("email"):
        contact_items.append(("email", contact["email"]))
    if contact.get("phone"):
        contact_items.append(("phone", contact["phone"]))
    for link in split_contact_links(contact.get("links")):
        contact_items.append(("link", link))

    if contact_items:
        pdf.setFillColor(HexColor("#475569"))
        pdf.setFont(font_name, 8.5)
        for kind, value in contact_items:
            prepared = prepare_text(value, language)
            for line in wrap_text(pdf, prepared, font_name, 8.5, width - 20 * mm):
                if language == "he":
                    x = right - pdf.stringWidth(line, font_name, 8.5)
                    pdf.drawString(x, y, line)
                else:
                    x = left
                    pdf.drawString(x, y, line)

                text_width = pdf.stringWidth(line, font_name, 8.5)
                target = value
                if kind == "email" and "@" in value:
                    target = "mailto:" + value
                elif kind == "phone":
                    target = "tel:" + re.sub(r"[^\d+]", "", value)
                elif kind == "link" and not re.match(r"^https?://", value, re.I):
                    target = "https://" + value

                if kind in {"email", "phone", "link"}:
                    if language == "he":
                        pdf.linkURL(
                            target,
                            (x, y - 1 * mm, x + text_width, y + 3 * mm),
                            relative=0,
                        )
                    else:
                        pdf.linkURL(
                            target,
                            (x, y - 1 * mm, x + text_width, y + 3 * mm),
                            relative=0,
                        )
                y -= 4 * mm
    y -= 2 * mm

    pdf.setStrokeColor(HexColor("#2563eb"))
    pdf.setLineWidth(1.2)
    pdf.line(left, y, right, y)
    y -= 6 * mm

    for section in sections:
        title = prepare_text(section["title"], language)
        pdf.setFillColor(HexColor("#1d4ed8"))
        pdf.setFont(font_name, title_size)
        if language == "he":
            pdf.drawRightString(right, y, title)
        else:
            pdf.drawString(left, y, title)
        y -= 6 * mm

        pdf.setFillColor(HexColor("#334155"))
        pdf.setFont(font_name, font_size)
        for paragraph in section["paragraphs"]:
            if not paragraph.strip():
                continue
            prepared = prepare_text(paragraph.strip(), language)
            lines = wrap_text(pdf, prepared, font_name, font_size, width - 20 * mm)

            for line_text in lines:
                if y < 18 * mm:
                    pdf.save()
                    raise ValueError("Resume content exceeds one A4 page")
                if language == "he":
                    pdf.drawRightString(right, y, line_text)
                else:
                    pdf.drawString(left, y, line_text)
                y -= line_height
            y -= 1 * mm
        y -= section_gap

    pdf.save()
    return output_path
