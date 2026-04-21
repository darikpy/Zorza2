import os
import sys
from datetime import datetime
from io import BytesIO

from pydantic import BaseModel
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer


class SubstitutionItem(BaseModel):
    no: int
    substitute: str
    group: str
    room: str


class TeacherSubstitutionGroup(BaseModel):
    date_info: str
    teacher_name: str
    items: list[SubstitutionItem]
    
def _register_fonts():
    candidates = []
    if sys.platform == 'win32':
        candidates = [
            ('C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/arialbd.ttf'),
            ('C:/Windows/Fonts/calibri.ttf', 'C:/Windows/Fonts/calibrib.ttf'),
        ]
    candidates += [
        ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
         '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
        ('/usr/share/fonts/dejavu/DejaVuSans.ttf',
         '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'),
        ('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
         '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),
    ]
    for regular, bold in candidates:
        if os.path.exists(regular) and os.path.exists(bold):
            pdfmetrics.registerFont(TTFont('PDFFont', regular))
            pdfmetrics.registerFont(TTFont('PDFFont-Bold', bold))
            return 'PDFFont', 'PDFFont-Bold'
    return 'Helvetica', 'Helvetica-Bold'


_FONT, _FONT_BOLD = _register_fonts()

def format_date(date_str: str) -> str:
    months = [
        "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
        "lipca", "sierpnia", "września", "października", "listopada", "grudnia"
    ]
    weekdays = [
        "Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"
    ]

    dt = datetime.strptime(date_str, "%d.%m.%Y")
    day = dt.day
    month = months[dt.month - 1]
    weekday = weekdays[dt.weekday()]

    return f"{day} {month} ({weekday})"

def generate_substitutions_pdf(groups: list[TeacherSubstitutionGroup]) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontName=_FONT_BOLD,
        alignment=1,
        spaceAfter=20
    )
    header_style = ParagraphStyle(
        'HeaderStyle',
        parent=styles['Normal'],
        fontName=_FONT_BOLD,
        alignment=1,
        fontSize=11,
        spaceBefore=15,
        spaceAfter=5
    )

    elements.append(Paragraph("Zastępstwa", title_style))

    for group in groups:
        group_header = f"<b>{group.date_info} – {group.teacher_name}</b>"
        elements.append(Paragraph(group_header, header_style))

        data = [["Nr", "Zastępca", "Grupa", "Sala"]]
        for item in group.items:
            data.append([
                str(item.no),
                item.substitute,
                item.group,
                item.room
            ])

        table = Table(data, colWidths=[40, 160, 140, 100])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), _FONT),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0, colors.white),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 10))

    doc.build(elements)
    pdf_value = buffer.getvalue()
    buffer.close()
    return pdf_value