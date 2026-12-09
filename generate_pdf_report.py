"""
Generate the final stakeholder-ready PDF report for the RELIANCE vs ASIANPAINT
stock market analysis.

Run:
    python generate_pdf_report.py

The script reuses the verified analysis results already in
FINAL_STOCK_MARKET_ANALYSIS_REPORT.md and the eight PNG charts in visualizations/.
It does not modify the original CSV or recalculate the analytical findings.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from textwrap import dedent

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Frame,
    HRFlowable,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

# ---------------------------------------------------------------------------
# Project paths and constants
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
CHART_DIR = BASE_DIR / "visualizations"
OUTPUT_PDF = BASE_DIR / "FINAL_STOCK_MARKET_ANALYSIS_REPORT.pdf"
REPORT_DATE = "09 December 2026"
SEC_OFFSET = 2  # Cover and Table of Contents are numbered sections 01 and 02

PAGE_W, PAGE_H = A4
LEFT = RIGHT = 0.62 * inch
CONTENT_W = PAGE_W - LEFT - RIGHT
CONTENT_TOP = PAGE_H - 0.95 * inch
CONTENT_BOTTOM = 0.80 * inch
CONTENT_H = CONTENT_TOP - CONTENT_BOTTOM

# Palette
NAVY = HexColor("#0B2545")
NAVY_2 = HexColor("#13315C")
TEAL = HexColor("#1B998B")
TEAL_LIGHT = HexColor("#E8F4F2")
BLUE = HexColor("#2F6690")
BLUE_LIGHT = HexColor("#EDF3F8")
TEXT = HexColor("#22313F")
GREY = HexColor("#5B6770")
MUTED = HexColor("#8795A1")
BORDER = HexColor("#D6E0E8")
WHITE = colors.white
RED = HexColor("#A23B4A")
GREEN = HexColor("#277A63")

# ---------------------------------------------------------------------------
# Fonts
# ---------------------------------------------------------------------------
FONT_DIR = Path(r"C:\Windows\Fonts")
FONT_FILES = {
    "Calibri": "calibri.ttf",
    "Calibri-Bold": "calibrib.ttf",
    "Calibri-Italic": "calibrii.ttf",
    "Calibri-BoldItalic": "calibriz.ttf",
}
for name, filename in FONT_FILES.items():
    font_path = FONT_DIR / filename
    if font_path.exists():
        pdfmetrics.registerFont(TTFont(name, str(font_path)))
    else:  # pragma: no cover - fallback for non-Windows environments
        pdfmetrics.registerFont(TTFont(name, "DejaVuSans.ttf"))

pdfmetrics.registerFontFamily(
    "Calibri",
    normal="Calibri",
    bold="Calibri-Bold",
    italic="Calibri-Italic",
    boldItalic="Calibri-BoldItalic",
)

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
styles = getSampleStyleSheet()

H1 = ParagraphStyle(
    "H1",
    parent=styles["Heading1"],
    fontName="Calibri-Bold",
    fontSize=16,
    leading=20,
    textColor=NAVY,
    spaceBefore=10,
    spaceAfter=2,
    keepWithNext=1,
)
H1_HIDDEN = ParagraphStyle(
    "H1_HIDDEN",
    parent=H1,
    fontSize=0.1,
    leading=0.1,
    spaceBefore=0,
    spaceAfter=0,
)
H2 = ParagraphStyle(
    "H2",
    parent=styles["Heading2"],
    fontName="Calibri-Bold",
    fontSize=11.2,
    leading=14,
    textColor=NAVY,
    spaceBefore=9,
    spaceAfter=3,
    keepWithNext=1,
)
ChartH = ParagraphStyle(
    "ChartH",
    parent=styles["Heading2"],
    fontName="Calibri-Bold",
    fontSize=10.8,
    leading=13.5,
    textColor=NAVY,
    spaceBefore=6,
    spaceAfter=2,
    keepWithNext=1,
)
BODY = ParagraphStyle(
    "BODY",
    parent=styles["BodyText"],
    fontName="Calibri",
    fontSize=9.45,
    leading=13.3,
    textColor=TEXT,
    alignment=TA_JUSTIFY,
    spaceAfter=5,
    splitLongWords=1,
)
BODY_LEFT = ParagraphStyle(
    "BODY_LEFT",
    parent=BODY,
    alignment=TA_LEFT,
)
BULLET = ParagraphStyle(
    "BULLET",
    parent=BODY,
    leftIndent=13,
    firstLineIndent=-9,
    bulletIndent=2,
    spaceAfter=3.5,
)
SMALL = ParagraphStyle(
    "SMALL",
    parent=BODY,
    fontSize=7.9,
    leading=10.2,
    textColor=GREY,
    alignment=TA_LEFT,
)
NOTE = ParagraphStyle(
    "NOTE",
    parent=SMALL,
    fontName="Calibri-Italic",
    textColor=GREY,
)
TOCTitle = ParagraphStyle(
    "TOCTitle",
    parent=styles["Title"],
    fontName="Calibri-Bold",
    fontSize=24,
    leading=28,
    textColor=NAVY,
    alignment=TA_LEFT,
    spaceAfter=4,
)
TOCSub = ParagraphStyle(
    "TOCSub",
    parent=BODY,
    fontSize=9.5,
    leading=13,
    textColor=GREY,
    alignment=TA_LEFT,
    spaceAfter=16,
)
TOC0 = ParagraphStyle(
    "TOC0",
    fontName="Calibri-Bold",
    fontSize=10.5,
    leading=16.5,
    textColor=NAVY,
)
TOC1 = ParagraphStyle(
    "TOC1",
    fontName="Calibri",
    fontSize=9.1,
    leading=13.2,
    textColor=GREY,
    leftIndent=20,
)
CELL = ParagraphStyle(
    "CELL",
    fontName="Calibri",
    fontSize=8.1,
    leading=10.3,
    textColor=TEXT,
    alignment=TA_LEFT,
)
CELL_R = ParagraphStyle("CELL_R", parent=CELL, alignment=TA_RIGHT)
CELL_C = ParagraphStyle("CELL_C", parent=CELL, alignment=TA_CENTER)
HEAD = ParagraphStyle(
    "HEAD",
    fontName="Calibri-Bold",
    fontSize=8.0,
    leading=10.0,
    textColor=WHITE,
    alignment=TA_LEFT,
)
HEAD_C = ParagraphStyle("HEAD_C", parent=HEAD, alignment=TA_CENTER)
HEAD_R = ParagraphStyle("HEAD_R", parent=HEAD, alignment=TA_RIGHT)
CHART_TEXT = ParagraphStyle(
    "CHART_TEXT",
    fontName="Calibri",
    fontSize=7.85,
    leading=9.75,
    textColor=TEXT,
)
CHART_LABEL = ParagraphStyle(
    "CHART_LABEL",
    fontName="Calibri-Bold",
    fontSize=7.55,
    leading=9.4,
    textColor=TEAL,
)
CHART_TITLE = ParagraphStyle(
    "CHART_TITLE",
    fontName="Calibri-Bold",
    fontSize=10.4,
    leading=12.5,
    textColor=NAVY,
    spaceAfter=3,
)
CALLOUT = ParagraphStyle(
    "CALLOUT",
    fontName="Calibri",
    fontSize=9.0,
    leading=12.4,
    textColor=TEXT,
)
CARD_VALUE = ParagraphStyle(
    "CARD_VALUE",
    fontName="Calibri-Bold",
    fontSize=18,
    leading=21,
    textColor=NAVY,
    alignment=TA_CENTER,
)
CARD_LABEL = ParagraphStyle(
    "CARD_LABEL",
    fontName="Calibri",
    fontSize=7.6,
    leading=9.5,
    textColor=GREY,
    alignment=TA_CENTER,
)
KICKER = ParagraphStyle(
    "KICKER",
    fontName="Calibri-Bold",
    fontSize=7.6,
    leading=9.5,
    textColor=TEAL,
    alignment=TA_LEFT,
)

# ---------------------------------------------------------------------------
# Small layout helpers
# ---------------------------------------------------------------------------


def P(text: str, style: ParagraphStyle = BODY) -> Paragraph:
    return Paragraph(text, style)


def bullet(text: str) -> Paragraph:
    return Paragraph(f"<bullet color='#1B998B'>&bull;</bullet>{text}", BULLET)


def section(num: int, title: str) -> list:
    heading = Paragraph(
        f"<font color='#1B998B' size='10'>{num + SEC_OFFSET:02d}</font>&nbsp;&nbsp;{title}", H1
    )
    rule = HRFlowable(
        width="100%", thickness=0.9, color=TEAL, spaceBefore=1, spaceAfter=7
    )
    return [CondPageBreak(1.55 * inch), heading, rule]


def subheading(title: str) -> Paragraph:
    return Paragraph(title, H2)


def note(text: str) -> Paragraph:
    return Paragraph(text, NOTE)


def callout(title: str, text: str, color: HexColor = TEAL, bg: HexColor = TEAL_LIGHT) -> Table:
    content = Paragraph(
        f"<font name='Calibri-Bold' color='{color.hexval()}'>{title}</font><br/>{text}",
        CALLOUT,
    )
    table = Table([[content]], colWidths=[CONTENT_W])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("BOX", (0, 0), (-1, -1), 0.6, color),
                ("LINEBEFORE", (0, 0), (0, 0), 3.2, color),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def metric_cards(cards: list[tuple[str, str]]) -> Table:
    cell_width = CONTENT_W / len(cards)
    cells = []
    for value, label in cards:
        cells.append(
            [
                Paragraph(value, CARD_VALUE),
                Paragraph(label, CARD_LABEL),
            ]
        )
    data = [[c[0] for c in cells], [c[1] for c in cells]]
    table = Table(data, colWidths=[cell_width] * len(cards))
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), BLUE_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, WHITE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, 0), 7),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
                ("TOPPADDING", (0, 1), (-1, 1), 0),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def data_table(
    rows: list[list],
    widths: list[float],
    *,
    header: bool = True,
    font_size: float = 8.1,
    leading: float = 10.3,
    align: list[str] | None = None,
    group_header: list[tuple[int, int, str]] | None = None,
) -> Table:
    """Build a styled table. Widths are passed in inches."""
    col_widths = [w * inch for w in widths]
    prepared = []
    for r_index, row in enumerate(rows):
        line = []
        for c_index, value in enumerate(row):
            if isinstance(value, Paragraph):
                line.append(value)
                continue
            if header and r_index == 0:
                style = HEAD_C if (align and align[c_index] == "C") else HEAD_R if (align and align[c_index] == "R") else HEAD
            else:
                if align and align[c_index] == "R":
                    style = CELL_R
                elif align and align[c_index] == "C":
                    style = CELL_C
                else:
                    style = CELL
            line.append(Paragraph(str(value), style))
        prepared.append(line)

    table = Table(
        prepared,
        colWidths=col_widths,
        repeatRows=1 if header else 0,
        hAlign="LEFT",
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY if header else WHITE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 2.8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8),
                ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
                ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
                ("BOX", (0, 0), (-1, -1), 0.65, BORDER),
            ]
        )
    )
    if header:
        table.setStyle(
            TableStyle(
                [
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, BLUE_LIGHT]),
                ]
            )
        )
    if group_header:
        for start, end, label in group_header:
            table.setStyle(
                TableStyle(
                    [
                        ("SPAN", (start, 0), (end, 0)),
                        ("BACKGROUND", (start, 0), (end, 0), NAVY_2),
                        ("TEXTCOLOR", (start, 0), (end, 0), WHITE),
                    ]
                )
            )
    return table


def apply_row_bold(table: Table, row_indices: list[int]) -> Table:
    for row in row_indices:
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, row), (-1, row), BLUE_LIGHT),
                ]
            )
        )
    return table


def chart_block(
    number: int,
    title: str,
    filename: str,
    width: float,
    objective: str,
    shows: str,
    numbers: str,
    insight: str,
    implication: str,
) -> KeepTogether:
    image_path = CHART_DIR / filename
    with PILImage.open(image_path) as img:
        w, h = img.size
    height = width * h / w
    image = Image(str(image_path), width=width * inch, height=height * inch)
    image.hAlign = "CENTER"

    explanation = Table(
        [
            [
                Paragraph("Objective", CHART_LABEL),
                Paragraph(objective, CHART_TEXT),
            ],
            [
                Paragraph("What it shows", CHART_LABEL),
                Paragraph(shows, CHART_TEXT),
            ],
            [
                Paragraph("Important numbers", CHART_LABEL),
                Paragraph(numbers, CHART_TEXT),
            ],
            [
                Paragraph("Key insight", CHART_LABEL),
                Paragraph(insight, CHART_TEXT),
            ],
            [
                Paragraph("Business implication", CHART_LABEL),
                Paragraph(implication, CHART_TEXT),
            ],
        ],
        colWidths=[0.87 * inch, (width - 0.87) * inch],
    )
    explanation.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 0), (0, -1), TEAL_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.55, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
                ("TOPPADDING", (0, 0), (-1, -1), 1.9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1.9),
            ]
        )
    )

    heading = Paragraph(
        f"<font color='#1B998B'>13.{number}</font>&nbsp;&nbsp;"
        f"{title}&nbsp;&nbsp;<font color='#8795A1' size='8'>(Figure {number})</font>",
        ChartH,
    )
    return KeepTogether(
        [
            Spacer(1, 1),
            heading,
            Spacer(1, 1),
            image,
            Spacer(1, 2),
            explanation,
            Spacer(1, 5),
        ]
    )


# ---------------------------------------------------------------------------
# Document and page decorations
# ---------------------------------------------------------------------------
class NumberedCanvas(canvas.Canvas):
    """Canvas that can print 'Page X of Y' after the total page count is known."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            if self._pageNumber != 1:
                self.setFont("Calibri", 7.8)
                self.setFillColor(GREY)
                self.drawRightString(
                    PAGE_W - RIGHT,
                    0.40 * inch,
                    f"Page {self._pageNumber} of {total_pages}",
                )
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)


class StockReportDoc(BaseDocTemplate):
    def __init__(self, filename: str, **kwargs):
        super().__init__(filename, **kwargs)
        self.toc = TableOfContents()
        self.toc.dotsMinLevel = 0
        self.toc.levelStyles = [TOC0, TOC1]
        self._seq = 0

    def afterFlowable(self, flowable):
        if not isinstance(flowable, Paragraph):
            return
        style_name = flowable.style.name
        if style_name not in ("H1", "H1_HIDDEN", "ChartH"):
            return
        text = flowable.getPlainText()
        level = 0 if style_name in ("H1", "H1_HIDDEN") else 1
        self.notify("TOCEntry", (level, text, self.page))


def draw_cover(canv: canvas.Canvas, doc: StockReportDoc) -> None:
    canv.saveState()

    # Background top band
    canv.setFillColor(NAVY)
    canv.rect(0, PAGE_H - 330, PAGE_W, 330, stroke=0, fill=1)
    canv.setFillColor(TEAL)
    canv.rect(0, PAGE_H - 334, PAGE_W, 4, stroke=0, fill=1)

    # Subtle grid inside the band
    canv.setStrokeColor(HexColor("#24456B"))
    canv.setLineWidth(0.4)
    for x in range(50, int(PAGE_W), 70):
        canv.line(x, PAGE_H - 326, x, PAGE_H - 8)
    for y in range(int(PAGE_H - 320), int(PAGE_H - 8), 42):
        canv.line(36, y, PAGE_W - 36, y)

    # Decorative sparkline (abstract, non-data illustration)
    canv.setStrokeColor(HexColor("#2A9D8F"))
    canv.setLineWidth(1.6)
    canv.setStrokeAlpha(0.55)
    points = [
        (40, PAGE_H - 300), (95, PAGE_H - 292), (135, PAGE_H - 306),
        (190, PAGE_H - 286), (235, PAGE_H - 294), (285, PAGE_H - 270),
        (330, PAGE_H - 282), (380, PAGE_H - 252), (430, PAGE_H - 266),
        (480, PAGE_H - 228), (530, PAGE_H - 244), (560, PAGE_H - 210),
    ]
    path = canv.beginPath()
    path.moveTo(points[0][0], points[0][1])
    for x, y in points[1:]:
        path.lineTo(x, y)
    canv.drawPath(path, stroke=1, fill=0)
    canv.setStrokeAlpha(1)

    # Header labels
    canv.setFillColor(TEAL)
    canv.setFont("Calibri-Bold", 8.5)
    canv.drawString(42, PAGE_H - 56, "01   DATA ANALYTICS REPORT")
    canv.setFillColor(HexColor("#C9D6E2"))
    canv.setFont("Calibri", 8.0)
    canv.drawRightString(PAGE_W - 42, PAGE_H - 56, "HISTORICAL MARKET ANALYSIS")

    # Monogram
    canv.setStrokeColor(HexColor("#7FA8B8"))
    canv.setLineWidth(0.8)
    canv.rect(PAGE_W - 102, PAGE_H - 108, 58, 45, stroke=1, fill=0)
    canv.setFillColor(WHITE)
    canv.setFont("Calibri-Bold", 16)
    canv.drawCentredString(PAGE_W - 73, PAGE_H - 92, "DA")

    # Title
    canv.setFillColor(WHITE)
    canv.setFont("Calibri-Bold", 34)
    canv.drawString(42, PAGE_H - 165, "Stock Market")
    canv.drawString(42, PAGE_H - 207, "Data Analytics")

    # Subtitle
    canv.setFillColor(TEAL)
    canv.setFont("Calibri-Bold", 17.5)
    canv.drawString(42, PAGE_H - 255, "RELIANCE  vs  ASIANPAINT")
    canv.setFillColor(HexColor("#D7E3EC"))
    canv.setFont("Calibri", 10.6)
    canv.drawString(
        42,
        PAGE_H - 280,
        "Historical Performance, Risk Analysis and Business Insights",
    )

    # KPI cards
    card_y = PAGE_H - 445
    card_w = 155
    card_gap = 12
    cards = [
        ("10,612", "Daily records"),
        ("2", "Companies compared"),
        ("5,305", "Return observations each"),
    ]
    for index, (value, label) in enumerate(cards):
        x = 42 + index * (card_w + card_gap)
        canv.setFillColor(BLUE_LIGHT)
        canv.roundRect(x, card_y, card_w, 72, 5, stroke=0, fill=1)
        canv.setFillColor(NAVY)
        canv.setFont("Calibri-Bold", 19)
        canv.drawString(x + 12, card_y + 38, value)
        canv.setFillColor(GREY)
        canv.setFont("Calibri", 7.8)
        canv.drawString(x + 12, card_y + 21, label)

    # Prepared by / date
    canv.setFillColor(MUTED)
    canv.setFont("Calibri-Bold", 7.5)
    canv.drawString(42, card_y - 38, "PREPARED BY")
    canv.setFillColor(NAVY)
    canv.setFont("Calibri-Bold", 12)
    canv.drawString(42, card_y - 57, "Data Analyst")

    canv.setFillColor(MUTED)
    canv.setFont("Calibri-Bold", 7.5)
    canv.drawString(250, card_y - 38, "REPORT DATE")
    canv.setFillColor(NAVY)
    canv.setFont("Calibri", 12)
    canv.drawString(250, card_y - 57, REPORT_DATE)

    canv.setFillColor(MUTED)
    canv.setFont("Calibri-Bold", 7.5)
    canv.drawString(400, card_y - 38, "DATASET")
    canv.setFillColor(NAVY)
    canv.setFont("Calibri", 12)
    canv.drawString(400, card_y - 57, "2 stocks | 15 columns")

    # Dataset box
    box_y = 178
    canv.setFillColor(HexColor("#F5F8FB"))
    canv.setStrokeColor(BORDER)
    canv.roundRect(42, box_y, PAGE_W - 84, 122, 6, stroke=1, fill=1)
    canv.setFillColor(TEAL)
    canv.setFont("Calibri-Bold", 7.5)
    canv.drawString(58, box_y + 98, "DATASET DETAILS")
    canv.setFillColor(TEXT)
    canv.setFont("Calibri", 8.8)
    canv.drawString(
        58, box_y + 78, "RELIANCE_plus_ASIANPAINT_historical_data.csv"
    )
    canv.drawString(58, box_y + 58, "03 January 2000  to  30 April 2021")
    canv.drawString(
        58,
        box_y + 38,
        "10,612 daily observations  |  2 companies  |  EQ series",
    )
    canv.setFillColor(GREY)
    canv.setFont("Calibri-Italic", 7.5)
    canv.drawString(
        58,
        box_y + 18,
        "Raw, unadjusted market prices. Corporate-action limitations are disclosed in the report.",
    )

    # Footer
    canv.setStrokeColor(BORDER)
    canv.line(42, 102, PAGE_W - 42, 102)
    canv.setFillColor(NAVY)
    canv.setFont("Calibri-Bold", 8.5)
    canv.drawString(42, 80, "FINAL_STOCK_MARKET_ANALYSIS_REPORT")
    canv.setFillColor(GREY)
    canv.setFont("Calibri", 7.5)
    canv.drawRightString(
        PAGE_W - 42,
        80,
        "Prepared for analytical discussion  |  Not investment advice",
    )
    canv.restoreState()


def draw_header_footer(canv: canvas.Canvas, doc: StockReportDoc) -> None:
    canv.saveState()
    # Header
    canv.setFillColor(NAVY)
    canv.setFont("Calibri-Bold", 7.5)
    canv.drawString(LEFT, PAGE_H - 0.52 * inch, "STOCK MARKET DATA ANALYTICS")
    canv.setFillColor(GREY)
    canv.setFont("Calibri", 7.5)
    canv.drawRightString(
        PAGE_W - RIGHT, PAGE_H - 0.52 * inch, "RELIANCE vs ASIANPAINT"
    )
    canv.setStrokeColor(TEAL)
    canv.setLineWidth(0.9)
    canv.line(LEFT, PAGE_H - 0.60 * inch, PAGE_W - RIGHT, PAGE_H - 0.60 * inch)

    # Footer
    canv.setStrokeColor(BORDER)
    canv.setLineWidth(0.6)
    canv.line(LEFT, 0.62 * inch, PAGE_W - RIGHT, 0.62 * inch)
    canv.setFillColor(GREY)
    canv.setFont("Calibri", 7.4)
    canv.drawString(
        LEFT,
        0.43 * inch,
        "Stock Market Data Analytics Project  |  RELIANCE vs ASIANPAINT",
    )
    canv.restoreState()


# ---------------------------------------------------------------------------
# Content helpers
# ---------------------------------------------------------------------------


def cover_page() -> list:
    return [
        Paragraph("01  Report Cover", H1_HIDDEN),
        NextPageTemplate("Content"),
        PageBreak(),
    ]


def table_of_contents(toc: TableOfContents) -> list:
    return [
        Paragraph("02  Table of Contents", H1_HIDDEN),
        Spacer(1, 0.10 * inch),
        Paragraph(
            "<font color='#1B998B' size='15'>02</font>&nbsp;&nbsp;Table of Contents",
            TOCTitle,
        ),
        Paragraph(
            "A structured walk-through of the analysis, evidence and business decisions.",
            TOCSub,
        ),
        toc,
    ]


def executive_summary() -> list:
    story = []
    story += section(1, "Executive Summary")
    story.append(
        P(
            "This report compares RELIANCE and ASIANPAINT over more than two decades of "
            "Indian equity-market history. It examines price behaviour, trading activity, "
            "return distributions, volatility, drawdowns and the relationship between the "
            "two stocks. The analysis is based on 10,612 validated daily observations from "
            "03 January 2000 to 30 April 2021, evenly split between the two companies."
        )
    )
    story.append(
        metric_cards(
            [
                ("10,612", "Validated daily records"),
                ("2", "Large-cap companies"),
                ("5,305", "Daily returns per company"),
                ("4", "Suspected corporate-action breaks"),
            ]
        )
    )
    story.append(Spacer(1, 8))

    story.append(subheading("Most important discoveries"))
    story.append(
        bullet(
            "<b>Nominal price is not performance.</b> ASIANPAINT’s average close is "
            "₹1,247.41 versus ₹1,011.32 for RELIANCE, but its median close is lower "
            "(₹889.47 versus ₹938.27). Raw cumulative price changes of +564.59% and "
            "+692.41% are distorted by unadjusted corporate actions."
        )
    )
    story.append(
        bullet(
            "<b>RELIANCE traded far more shares.</b> Average daily volume is 5,583,028 "
            "versus 509,672 for ASIANPAINT, about 11 times higher. The ratio narrowed "
            "from roughly 254x in 2000-2004 to about 6.9x in 2020-2021."
        )
    )
    story.append(
        bullet(
            "<b>RELIANCE carried higher comparable volatility and a deeper genuine "
            "drawdown.</b> Break-excluded annualized volatility is 34.77% versus 28.15%; "
            "the deepest segmented drawdown is -68.35% versus -44.94%. Raw drawdowns "
            "(-79.01% and -92.48%) cross price resets and are not comparable."
        )
    )
    story.append(
        bullet(
            "<b>ASIANPAINT showed the stronger typical annual price return in the "
            "comparable window.</b> Excluding break years from 2001-2020, average annual "
            "returns are 30.62% versus 19.27%, with 16/21 versus 13/21 positive full years."
        )
    )
    story.append(
        bullet(
            "<b>The two stocks were only weakly correlated.</b> The daily return "
            "correlation is 0.1697, so the pair often responded to different drivers. "
            "This is relevant to diversification, but it is not a portfolio recommendation."
        )
    )

    story.append(subheading("Main business implications"))
    story.append(
        bullet(
            "Use trading volume and delivery data as <b>liquidity and activity signals</b>, "
            "not as directional predictors of returns."
        )
    )
    story.append(
        bullet(
            "Risk monitoring should combine <b>rolling volatility, segmented drawdowns "
            "and stress periods</b>; full-period averages hide regime changes."
        )
    )
    story.append(
        bullet(
            "Any historical performance ranking should wait for <b>verified "
            "corporate-action adjustment factors and dividend data</b>."
        )
    )
    story.append(Spacer(1, 4))
    story.append(
        callout(
            "Critical caveat",
            "Raw prices are not adjusted for splits, bonus issues or other corporate "
            "actions. Four one-day declines below -35% dominate several raw statistics. "
            "The break-excluded and segmented results are sensitivity views, not adjusted "
            "market data, and the figures are historical, not forecasts.",
            color=RED,
            bg=HexColor("#FBEEF0"),
        )
    )
    return story


def business_objectives() -> list:
    story = []
    story += section(2, "Business Objectives")
    story.append(
        P(
            "The project is designed to answer practical questions for investors, market "
            "analysts and financial research teams. It does not attempt to predict prices "
            "or recommend a security. Instead, it converts historical market data into "
            "evidence that can support monitoring, comparison and data-quality decisions."
        )
    )
    rows = [
        ["Business question", "Decision it can support", "Primary evidence"],
        [
            "How did the two stocks behave over the long term?",
            "Set research priorities and identify structural breaks.",
            "Price paths, annual returns, moving averages.",
        ],
        [
            "Which stock traded more actively?",
            "Plan execution size and monitor liquidity conditions.",
            "Volume, trades and delivery statistics.",
        ],
        [
            "How volatile were the stocks?",
            "Calibrate risk limits and scenario ranges.",
            "Annualized and rolling volatility.",
        ],
        [
            "How severe were historical drawdowns?",
            "Design stress tests and drawdown alerts.",
            "Raw and segmented maximum drawdown.",
        ],
        [
            "Which stock showed stronger comparable returns?",
            "Prioritise further research, not immediate investment.",
            "Break-excluded annual return comparison.",
        ],
        [
            "Do the stocks move together?",
            "Assess diversification potential and concentration risk.",
            "Daily return correlation.",
        ],
        [
            "How reliable is the dataset?",
            "Fund data remediation and governance work.",
            "Missing-value audit, consistency checks, breaks.",
        ],
    ]
    story.append(data_table(rows, [2.05, 2.45, 2.45], align=["L", "L", "L"]))
    story.append(Spacer(1, 4))
    story.append(
        callout(
            "Scope boundary",
            "The findings are descriptive and diagnostic. They support analytical "
            "decisions; they are not buy, sell or hold advice, and they should not be "
            "used as a forecast of future prices.",
            color=BLUE,
            bg=BLUE_LIGHT,
        )
    )
    return story


def dataset_overview() -> list:
    story = []
    story += section(3, "Dataset Overview")
    story.append(
        P(
            "The source file contains daily EQ-series market data for RELIANCE and "
            "ASIANPAINT. The original file is immutable; a cleaned copy preserves every "
            "valid record while making data types and missing values explicit."
        )
    )
    overview = [
        ["Property", "Value"],
        ["Total records", "10,612"],
        ["Companies", "ASIANPAINT and RELIANCE"],
        ["Records per company", "5,306 (5,305 daily returns each)"],
        ["Date range", "03 January 2000 to 30 April 2021"],
        ["Columns", "15: Date, Symbol, Series, OHLC, VWAP, Volume, Turnover, Trades, Deliverable Volume, %Deliverble"],
        ["Series", "EQ"],
        ["2021 coverage", "80 records per company (January-April only)"],
        ["Duplicate rows", "0"],
        ["Core OHLC violations", "0"],
        ["Original file status", "Unchanged; SHA-256 verified"],
    ]
    story.append(data_table(overview, [1.55, 5.45], align=["L", "L"]))
    story.append(Spacer(1, 6))

    story.append(subheading("Data quality summary"))
    quality = [
        ["Issue", "Evidence", "Handling and safe use"],
        [
            "Missing Trades",
            "5,700 values; first usable date 01 June 2011.",
            "Retained as missing; activity metrics restricted to the available period.",
        ],
        [
            "Missing deliverable fields",
            "1,023 Deliverable Volume and 1,023 %Deliverble values; 2000-2001 largely missing, isolated later gaps.",
            "No imputation; delivery analysis restricted to valid observations.",
        ],
        [
            "Deliverable above volume",
            "6 records.",
            "Flagged; delivery totals not used for primary conclusions.",
        ],
        [
            "%Deliverble mismatch",
            "17 records differ from Deliverable/Volume by more than 1 percentage point.",
            "Retained and disclosed; recompute ratio before use.",
        ],
        [
            "Turnover scaling",
            "Turnover is about 100,000x Volume x VWAP.",
            "Excluded from liquidity and traded-value comparisons.",
        ],
        [
            "Last-price anomaly",
            "1 record: 2000-10-13 RELIANCE; Last falls outside the high-low range.",
            "Close used for returns; record retained and documented.",
        ],
        [
            "Suspected corporate-action breaks",
            "4 one-day declines below -35%.",
            "Raw and break-aware sensitivity results reported; no adjusted prices invented.",
        ],
        [
            "Partial final year",
            "2021 contains 80 records per company.",
            "Excluded from full-year averages and labelled in charts.",
        ],
    ]
    story.append(data_table(quality, [1.45, 2.85, 2.70], align=["L", "L", "L"]))
    story.append(Spacer(1, 6))

    story.append(subheading("The four suspected corporate-action breaks"))
    breaks = [
        ["Date", "Company", "Previous close", "Close", "One-day move"],
        ["02 August 2000", "ASIANPAINT", "₹464.00", "₹272.10", "-41.36%"],
        ["26 November 2009", "RELIANCE", "₹2,194.70", "₹1,063.75", "-51.53%"],
        ["30 July 2013", "ASIANPAINT", "₹5,118.20", "₹510.75", "-90.02%"],
        ["07 September 2017", "RELIANCE", "₹1,645.40", "₹818.10", "-50.28%"],
    ]
    story.append(data_table(breaks, [1.60, 1.25, 1.40, 1.30, 1.45], align=["L", "L", "R", "R", "R"]))
    story.append(
        note(
            "These falls are consistent with splits, bonus issues or other structural "
            "events. The file contains no adjustment factors, so the exact corporate "
            "actions remain unverified."
        )
    )
    return story


def methodology() -> list:
    story = []
    story += section(4, "Methodology")
    story.append(
        P(
            "The workflow is reproducible through a single Python script. Raw data is "
            "validated first, then transformed into derived return, moving-average, "
            "volatility and drawdown fields. Statistical and risk results are calculated "
            "from the cleaned record set and visualised with consistent labels and caveats."
        )
    )
    steps = [
        ["Stage", "What was done", "Output"],
        [
            "Validation and cleaning",
            "Checked duplicates, dates, numeric types, OHLC logic, zero or negative prices, and missing values. Standardised Symbol and Series text. Kept genuine gaps.",
            "10,612 x 15 cleaned records; record-level integrity check.",
        ],
        [
            "Exploratory analysis",
            "Reviewed price history, yearly and monthly patterns, trading activity, and company-wise distributions.",
            "Long-term trends and structural-break candidates.",
        ],
        [
            "Descriptive statistics",
            "Calculated mean, median, standard deviation, quartiles, minimum, maximum, skewness and excess kurtosis.",
            "Price, return and volume profiles.",
        ],
        [
            "Financial analysis",
            "Built daily returns from Close, calendar-year returns from first and last Close, monthly returns, and 20/50/200-day moving averages.",
            "Return, trend and comparative performance evidence.",
        ],
        [
            "Risk analysis",
            "Annualized volatility with 252 trading days; raw and break-excluded views; full-sample and segmented maximum drawdowns.",
            "Volatility, drawdown and risk-return tables.",
        ],
        [
            "Correlation analysis",
            "Computed Pearson and Spearman correlations for price, volume, delivery, trades and returns; compared the two stocks' daily returns.",
            "Relationship matrix and diversification evidence.",
        ],
        [
            "Visualisation and validation",
            "Produced eight charts with titles, axis labels, units, legends and notes. Re-ran integrity checks and verified the original hash.",
            "Eight PNG exhibits and this PDF report.",
        ],
    ]
    story.append(data_table(steps, [1.45, 3.55, 2.00], align=["L", "L", "L"]))
    story.append(Spacer(1, 4))
    story.append(
        callout(
            "Analytical conventions",
            "Annualization uses 252 trading days. Annual returns use the first and last "
            "Close within each calendar year. Monthly returns use the first and last Close "
            "within each month. The -35% threshold is a documented heuristic for flagging "
            "likely structural breaks. No missing values are imputed and no adjusted prices "
            "are created.",
            color=TEAL,
            bg=TEAL_LIGHT,
        )
    )
    return story


def descriptive_statistics() -> list:
    story = []
    story += section(5, "Descriptive Statistical Analysis")
    story.append(
        P(
            "Both series trend upward over the full period, but their distributions are "
            "not interchangeable. ASIANPAINT has a higher average price and a much wider "
            "price range; RELIANCE has a higher median price and far greater share volume. "
            "The daily-return distributions are sharply non-normal, largely because the "
            "four structural breaks sit in the extreme left tail."
        )
    )
    rows = [
        ["Metric", "ASIANPAINT", "RELIANCE"],
        ["Average close", "₹1,247.41", "₹1,011.32"],
        ["Median close", "₹889.47", "₹938.27"],
        ["Close standard deviation", "₹1,074.48", "₹571.05"],
        ["Minimum close", "₹210.75", "₹203.20"],
        ["Maximum close", "₹5,213.10", "₹3,220.85"],
        ["Close Q1", "₹416.26", "₹572.51"],
        ["Close Q3", "₹1,600.76", "₹1,248.28"],
        ["Close skewness", "1.518", "1.003"],
        ["Close excess kurtosis", "1.770", "0.838"],
        ["Average daily volume", "509,672", "5,583,028"],
        ["Median daily volume", "57,136", "4,213,432"],
        ["Volume coefficient of variation", "1.675", "0.893"],
        ["Average daily return", "0.0804%", "0.0707%"],
        ["Median daily return", "0.0305%", "0.0562%"],
        ["Daily return standard deviation", "2.2355%", "2.4034%"],
        ["Minimum daily return", "-90.02%", "-51.53%"],
        ["Maximum daily return", "10.75%", "21.37%"],
        ["Daily return skewness", "-14.021", "-3.636"],
        ["Daily return excess kurtosis", "528.717", "82.385"],
        ["Positive trading days", "2,694", "2,737"],
        ["Negative trading days", "2,588", "2,561"],
    ]
    story.append(data_table(rows, [2.65, 1.95, 1.95], align=["L", "R", "R"]))
    story.append(Spacer(1, 4))
    story.append(
        P(
            "ASIANPAINT’s volume is far more dispersed than its price: the volume "
            "coefficient of variation is 1.675, versus 0.893 for RELIANCE. Mean volume is "
            "above median volume for both companies, confirming a long right tail of "
            "high-activity days. The average close is not a performance measure, because "
            "share counts and price levels change after corporate actions."
        )
    )
    story.append(
        callout(
            "Distribution warning",
            "Raw daily-return skewness is -14.021 for ASIANPAINT and -3.636 for RELIANCE; "
            "excess kurtosis is 528.717 and 82.385. Masking the four break days reduces "
            "these extremes substantially, but the break-excluded series is a sensitivity "
            "view, not a clean adjusted-return series.",
            color=RED,
            bg=HexColor("#FBEEF0"),
        )
    )
    return story


def kpi_summary() -> list:
    story = []
    story += section(6, "KPI Summary")
    story.append(
        P(
            "The KPI table consolidates the headline comparison. Volatility and drawdown "
            "are shown on a comparable basis where possible; raw values are disclosed in "
            "the notes so that users can see the effect of the suspected corporate actions."
        )
    )
    rows = [
        ["KPI", "ASIANPAINT", "RELIANCE", "Basis and note"],
        ["Average closing price", "₹1,247.41", "₹1,011.32", "Arithmetic mean of daily Close"],
        ["Median closing price", "₹889.47", "₹938.27", "50th percentile of daily Close"],
        ["Average trading volume", "509,672", "5,583,028", "Shares per day; split-affected"],
        ["Annualized volatility", "28.15%", "34.77%", "Break-excluded; raw: 35.49% / 38.15%"],
        ["Maximum drawdown", "-44.94%", "-68.35%", "Deepest segmented; raw: -92.48% / -79.01%"],
        ["Average annual price return", "30.62%", "19.27%", "2001-2020, break years removed"],
        ["Positive full years", "16 / 21", "13 / 21", "2000-2020 full calendar years"],
        ["Daily return correlation", "0.1697", "0.1697", "Pairwise; same value for both"],
        ["Share of days above 200DMA", "71.30%", "59.52%", "Full period; unadjusted Close"],
    ]
    story.append(data_table(rows, [2.00, 1.30, 1.30, 2.40], align=["L", "R", "R", "L"]))
    story.append(Spacer(1, 5))
    story.append(subheading("How to read the KPIs"))
    story.append(
        bullet(
            "<b>Volatility and drawdown are not interchangeable.</b> RELIANCE has higher "
            "break-excluded volatility and a deeper segmented drawdown, but ASIANPAINT's "
            "raw drawdown is larger because the 2013 price reset crosses the raw series."
        )
    )
    story.append(
        bullet(
            "<b>Average annual return is a sensitivity result.</b> It excludes calendar "
            "years containing suspected breaks and uses price-only returns, not total returns."
        )
    )
    story.append(
        bullet(
            "<b>Correlation is a pairwise statistic.</b> It describes co-movement over the "
            "sample and can change over time; it is not a forecast or a causal claim."
        )
    )
    return story


def historical_price_analysis() -> list:
    story = []
    story += section(7, "Historical Stock Price Analysis")
    story.append(
        P(
            "The unadjusted price paths show two very different nominal histories. "
            "ASIANPAINT rose from ₹381.65 on 03 January 2000 to a peak above ₹5,200 before "
            "the 2013 price reset, then rebuilt from a much lower nominal base. RELIANCE "
            "peaked around ₹3,220 in 2008, fell sharply during the financial crisis, and "
            "recovered gradually before the 2017 reset. These are nominal prices, not "
            "total-return series."
        )
    )
    rows = [
        ["Selected year", "ASIANPAINT average close", "RELIANCE average close"],
        ["2000", "₹344.88", "₹325.50"],
        ["2005", "₹433.00", "₹656.65"],
        ["2010", "₹2,352.68", "₹1,037.19"],
        ["2015", "₹820.47", "₹915.56"],
        ["2020", "₹1,895.39", "₹1,743.40"],
        ["2021 (partial)", "₹2,523.53", "₹2,008.50"],
    ]
    story.append(data_table(rows, [1.55, 2.70, 2.70], align=["L", "R", "R"]))
    story.append(Spacer(1, 4))
    story.append(
        P(
            "The dotted lines in Figure 1 mark the four suspected corporate-action dates. "
            "They are not ordinary market losses. The 2013 ASIANPAINT event is a -90.02% "
            "one-day move, consistent with a large split; the RELIANCE events in 2009 and "
            "2017 are roughly -50% moves, consistent with 2-for-1-style resets. The 2000 "
            "ASIANPAINT decline is a smaller but still extreme -41.36% move."
        )
    )
    story.append(subheading("Latest trend position"))
    trend = [
        ["Indicator (30 April 2021)", "ASIANPAINT", "RELIANCE"],
        ["Close", "₹2,536.40", "₹1,994.50"],
        ["20-day moving average", "₹2,579.86", "₹1,963.37"],
        ["50-day moving average", "₹2,479.52", "₹2,038.96"],
        ["200-day moving average", "₹2,261.66", "₹2,051.01"],
        ["Close above 20-day MA?", "No", "Yes"],
        ["Close above 50-day MA?", "Yes", "No"],
        ["Close above 200-day MA?", "Yes", "No"],
    ]
    story.append(data_table(trend, [2.55, 2.20, 2.20], align=["L", "R", "R"]))
    story.append(
        P(
            "At the end of the sample, ASIANPAINT was below its 20-day average but above "
            "its 50-day and 200-day averages, while RELIANCE was above its 20-day average "
            "but below its 50-day and 200-day averages. Over the full period, ASIANPAINT "
            "closed above its 200-day average on 71.30% of days versus 59.52% for RELIANCE, "
            "consistent with a stronger long-term nominal uptrend."
        )
    )
    return story


def financial_performance() -> list:
    story = []
    story += section(8, "Financial Performance Analysis")
    story.append(
        P(
            "Annual returns are calculated from the first and last Close in each calendar "
            "year. They are price-only, exclude dividends, and are not adjusted for "
            "corporate actions. The 2021 figure is partial (January-April) and is not "
            "comparable with full years."
        )
    )
    # Two calendar columns side by side
    annual_values = [
        ("2000", "-27.51%", "+34.66%", "2011", "-9.82%", "-34.35%"),
        ("2001", "+0.64%", "-10.40%", "2012", "+71.12%", "+18.82%"),
        ("2002", "+22.46%", "-2.31%", "2013", "-88.92%", "+6.48%"),
        ("2003", "+2.97%", "+92.36%", "2014", "+50.54%", "+0.26%"),
        ("2004", "-4.79%", "-6.48%", "2015", "+17.94%", "+14.27%"),
        ("2005", "+81.37%", "+63.52%", "2016", "+1.40%", "+6.60%"),
        ("2006", "+24.84%", "+41.47%", "2017", "+28.06%", "-15.12%"),
        ("2007", "+48.47%", "+125.05%", "2018", "+20.06%", "+23.25%"),
        ("2008", "-21.09%", "-56.72%", "2019", "+30.14%", "+35.06%"),
        ("2009", "+102.39%", "-13.08%", "2020", "+54.17%", "+31.51%"),
        ("2010", "+60.94%", "-1.56%", "2021*", "-8.62%", "+0.35%"),
    ]
    rows = [
        ["Year", "AP", "REL", "Year", "AP", "REL"]
    ] + [list(r) for r in annual_values]
    annual_table = data_table(
        rows, [0.72, 1.10, 1.10, 0.72, 1.10, 1.10], align=["L", "R", "R", "L", "R", "R"]
    )
    story.append(annual_table)
    story.append(
        note(
            "*2021 is partial. Years containing suspected corporate actions: 2000 and "
            "2013 for ASIANPAINT; 2009 and 2017 for RELIANCE. The 2000 break lies outside "
            "the comparable 2001-2020 window."
        )
    )
    story.append(Spacer(1, 4))

    story.append(subheading("Annual-return summary"))
    summary = [
        ["Measure", "ASIANPAINT", "RELIANCE"],
        ["Positive full years (2000-2020)", "16 / 21", "13 / 21"],
        ["Average annual return, full years", "22.16%", "16.82%"],
        ["Best full year", "2009: +102.39%", "2007: +125.05%"],
        ["Worst full year", "2013: -88.92%", "2008: -56.72%"],
        ["Comparable years (2001-2020, break years removed)", "19", "18"],
        ["Comparable average annual return", "30.62%", "19.27%"],
        ["Comparable median annual return", "24.84%", "10.44%"],
        ["Comparable annual-return standard deviation", "33.35%", "42.84%"],
    ]
    story.append(data_table(summary, [2.65, 1.95, 1.95], align=["L", "R", "R"]))
    story.append(Spacer(1, 4))

    story.append(subheading("Monthly return summary"))
    monthly = [
        ["Metric", "ASIANPAINT", "RELIANCE"],
        ["Months observed", "256", "256"],
        ["Positive months", "158", "134"],
        ["Negative months", "98", "122"],
        ["Average monthly return", "1.44%", "1.16%"],
        ["Median monthly return", "1.72%", "0.44%"],
        ["Monthly standard deviation", "9.65%", "9.99%"],
        ["Best month", "2020-12: +23.97%", "2020-04: +35.68%"],
        ["Worst month", "2013-07: -89.23%", "2017-09: -51.50%"],
    ]
    story.append(data_table(monthly, [2.65, 1.95, 1.95], align=["L", "R", "R"]))
    story.append(
        P(
            "The worst months coincide with the suspected breaks and should not be read "
            "as ordinary monthly losses. Calendar-month averages show no stable, "
            "high-confidence seasonal pattern; with roughly 22 observations per calendar "
            "month, apparent seasonality is weak evidence."
        )
    )
    story.append(subheading("Moving-average trend"))
    story.append(
        P(
            "The 50-day average was above the 200-day average on 71.79% of days for "
            "ASIANPAINT and 60.14% for RELIANCE. Moving averages lag price and are "
            "distorted near corporate-action resets, so they are best used as trend "
            "descriptions rather than trading signals."
        )
    )
    return story


def risk_analysis() -> list:
    story = []
    story += section(9, "Risk and Volatility Analysis")
    story.append(
        P(
            "Volatility is annualized with the square root of 252 trading days. The raw "
            "measure includes the four extreme one-day declines; the break-excluded measure "
            "masks those dates so that ordinary volatility regimes can be compared. The "
            "latter is a sensitivity view, not adjusted market data."
        )
    )
    vol = [
        ["Measure", "ASIANPAINT", "RELIANCE"],
        ["Raw annualized volatility", "35.49%", "38.15%"],
        ["Break-excluded annualized volatility", "28.15%", "34.77%"],
        ["Latest 20-day annualized volatility", "29.17%", "22.55%"],
        ["Latest 50-day annualized volatility", "31.52%", "27.90%"],
        ["Peak 20-day volatility (break-masked)", "121.22%", "125.70%"],
        ["Peak 20-day date", "29 August 2003", "11 November 2008"],
        ["Peak 50-day volatility (break-masked)", "77.39%", "96.28%"],
        ["Peak 50-day date", "11 September 2003", "17 December 2008"],
    ]
    story.append(data_table(vol, [2.70, 2.15, 2.15], align=["L", "R", "R"]))
    story.append(
        P(
            "On the break-excluded basis RELIANCE is clearly more volatile. The largest "
            "ordinary volatility regimes were the 2008-2009 financial crisis for RELIANCE "
            "and the 2003 episode plus the 2020 COVID period for ASIANPAINT. Both stocks "
            "experienced a sharp 2020 volatility spike, visible in Figure 7."
        )
    )
    story.append(subheading("Maximum drawdown"))
    dd = [
        ["Measure", "ASIANPAINT", "RELIANCE"],
        ["Raw maximum drawdown", "-92.48%", "-79.01%"],
        ["Raw peak date", "18 July 2013", "14 January 2008"],
        ["Raw trough date", "28 August 2013", "16 May 2012"],
        ["Raw recovery date", "Not observed", "Not observed"],
        ["Deepest segmented drawdown", "-44.94%", "-68.35%"],
    ]
    story.append(data_table(dd, [2.70, 2.15, 2.15], align=["L", "R", "R"]))
    story.append(Spacer(1, 4))
    story.append(
        P(
            "The raw drawdowns are not comparable risk measures because they cross price "
            "resets. The segmented view is more informative: RELIANCE’s 2008 crisis decline "
            "was a genuine and severe drawdown, while a large part of ASIANPAINT’s raw "
            "maximum drawdown is the 2013 price reset."
        )
    )
    seg = [
        ["Company", "Segment", "Period", "Max DD", "Peak to trough", "Recovery", "Days"],
        ["ASIANPAINT", "1", "2000-01-03 to 2000-08-01", "-27.54%", "2000-01-25 to 2000-05-22", "Not observed", "-"],
        ["ASIANPAINT", "2", "2000-08-02 to 2013-07-29", "-44.94%", "2008-06-11 to 2009-03-12", "2009-07-22", "132"],
        ["ASIANPAINT", "3", "2013-07-30 to 2021-04-30", "-28.86%", "2016-10-13 to 2016-12-21", "2017-09-11", "264"],
        ["RELIANCE", "1", "2000-01-03 to 2009-11-25", "-68.35%", "2008-01-14 to 2008-10-24", "Not observed", "-"],
        ["RELIANCE", "2", "2009-11-26 to 2017-09-06", "-40.15%", "2010-04-07 to 2012-05-16", "2017-02-22", "1,743"],
        ["RELIANCE", "3", "2017-09-07 to 2021-04-30", "-45.09%", "2019-12-19 to 2020-03-23", "2020-06-15", "84"],
    ]
    story.append(data_table(seg, [0.82, 0.55, 1.44, 0.62, 1.46, 0.90, 0.55], align=["L", "C", "L", "R", "L", "L", "R"]))
    story.append(
        note(
            "Recovery is measured only within the same segment. ‘Not observed’ means the "
            "price did not regain the prior segment peak before the next break or before "
            "the data ends."
        )
    )
    story.append(subheading("Risk-return comparison"))
    rr = [
        ["Measure", "ASIANPAINT", "RELIANCE"],
        ["Break-excluded average annual return", "30.62%", "19.27%"],
        ["Break-excluded annualized volatility", "28.15%", "34.77%"],
        ["Deepest segmented drawdown", "-44.94%", "-68.35%"],
        ["Descriptive return-to-volatility ratio", "1.09", "0.55"],
    ]
    story.append(data_table(rr, [2.70, 2.15, 2.15], align=["L", "R", "R"]))
    story.append(
        note(
            "The return-to-volatility ratio is a simple descriptive calculation "
            "(average annual return divided by annualized volatility). It is not a Sharpe "
            "ratio: the dataset has no risk-free rate, dividends, taxes or transaction costs."
        )
    )
    return story


def correlation_analysis() -> list:
    story = []
    story += section(10, "Correlation and Relationship Analysis")
    story.append(
        P(
            "Correlation describes how variables moved together in the sample. It does "
            "not establish causation, and it can change over time. Price-level correlations "
            "are also affected by long-term trends; return correlations are more relevant "
            "for diversification analysis."
        )
    )
    rows = [
        ["Relationship", "ASIANPAINT", "RELIANCE", "Interpretation"],
        ["Open vs Close", "0.9997", "0.9989", "Same-day price fields are nearly redundant."],
        ["High vs Low", "0.9997", "0.9991", "Daily range fields move together."],
        ["Volume vs Trades", "0.8928", "0.9541", "Strong activity relationship, available period only."],
        ["Volume vs Deliverable Volume", "0.9064", "0.8185", "Strong delivery-activity relationship."],
        ["Volume vs Daily Return (Pearson)", "0.0331", "0.0591", "Weak linear direction relationship."],
        ["Volume vs Daily Return (Spearman)", "0.0622", "0.0617", "Weak rank relationship."],
        ["Volume vs Absolute Return", "0.1287", "0.2956", "Busier days tend to have somewhat larger moves."],
        ["Close vs Volume", "0.0638", "0.1499", "Weak to modest; affected by long-term trends."],
    ]
    story.append(data_table(rows, [2.05, 1.15, 1.15, 2.65], align=["L", "R", "R", "L"]))
    story.append(Spacer(1, 5))
    story.append(
        callout(
            "Cross-company relationship",
            "The daily return correlation between ASIANPAINT and RELIANCE is 0.1697, a "
            "weak positive relationship. The correlation between their close price levels "
            "is 0.232. The stocks often responded to different industry and stock-specific "
            "drivers, which is relevant to diversification analysis.",
            color=TEAL,
            bg=TEAL_LIGHT,
        )
    )
    story.append(
        P(
            "Volume is strongly linked to trades and deliverable volume, but only weakly "
            "linked to the direction of daily returns. The volume-to-absolute-return "
            "correlation is higher for RELIANCE (0.2956) than for ASIANPAINT (0.1287), "
            "suggesting that high-activity days for RELIANCE were somewhat more likely to "
            "coincide with larger absolute moves. This does not mean volume predicts direction."
        )
    )
    story.append(
        callout(
            "What the heatmap does not show",
            "A high correlation between Open, High, Low and Close is mechanical: all four "
            "fields describe the same trading day. It does not provide independent evidence "
            "about returns. Similarly, correlation between price levels can be driven by "
            "shared trends rather than by economic linkage.",
            color=BLUE,
            bg=BLUE_LIGHT,
        )
    )
    return story


def visualization_interpretation() -> list:
    story = []
    story += section(11, "Visualization Interpretation")
    story.append(
        P(
            "Each exhibit below is drawn from the existing `visualizations/` folder. The "
            "five-part explanation covers the objective, what the chart shows, the most "
            "important numbers, the key insight and the business implication. Charts 1-4 "
            "are presented first, followed by the correlation, trend, volatility and "
            "drawdown exhibits."
        )
    )
    story.append(
        note(
            "All charts use raw, unadjusted prices unless explicitly labelled otherwise. "
            "Dotted vertical lines mark the four suspected corporate-action breaks."
        )
    )
    story.append(Spacer(1, 4))

    story.append(
        chart_block(
            1,
            "Historical Price Comparison",
            "historical_price_comparison.png",
            5.70,
            "Show the long-term nominal price paths and locate the suspected corporate-action breaks.",
            "Two closing-price series from 2000 to 2021, with dotted vertical lines at the four extreme one-day declines.",
            "First close: ₹381.65 AP and ₹251.70 REL. Last close: ₹2,536.40 and ₹1,994.50. Peak closes: ₹5,213.10 AP and ₹3,220.85 REL.",
            "The two paths diverge sharply in level and timing; the 2013 AP reset and the 2009/2017 REL resets create artificial steps.",
            "Use the chart to explain why raw price levels cannot rank the companies. Adjusted total-return data is required for performance comparison.",
        )
    )
    story.append(
        chart_block(
            2,
            "Trading Volume Comparison",
            "trading_volume_comparison.png",
            5.70,
            "Compare daily share volume and its trend using a log scale.",
            "Thin lines show daily volume; bold lines show the 90-day average. The log axis makes multi-order-of-magnitude changes visible.",
            "Average volume: 509,672 AP vs 5,583,028 REL, about 11x. Period ratio falls from 253.7x in 2000-2004 to 6.9x in 2020-2021.",
            "RELIANCE consistently traded more shares, but ASIANPAINT’s activity rose sharply after the 2013 price reset.",
            "Use volume as a liquidity and execution indicator. Share counts are split-affected, so do not treat the series as a like-for-like ownership measure.",
        )
    )

    story.append(
        chart_block(
            3,
            "Annual Returns Comparison",
            "annual_returns_comparison.png",
            5.70,
            "Compare calendar-year price returns and identify break-affected years.",
            "Grouped bars for each calendar year. Large negative bars in 2013, 2009 and 2017 coincide with suspected corporate actions.",
            "Best year: AP 2009 +102.39%, REL 2007 +125.05%. Worst year: AP 2013 -88.92%, REL 2008 -56.72%. Positive full years: 16/21 vs 13/21.",
            "Annual performance is cyclical and break-affected; one or two extreme years dominate the visual impression.",
            "Use annual returns with the break-year caveat. For long-term comparison, report both full-year and break-excluded averages.",
        )
    )
    story.append(
        chart_block(
            4,
            "Daily Returns Distribution",
            "daily_returns_distribution.png",
            5.60,
            "Show the shape and tails of daily returns after clipping the axis to ±10%.",
            "Overlapping density-style histograms for each company; 26 observations outside ±10% are excluded from the plotted axis only.",
            "Raw daily standard deviation: 2.24% AP and 2.40% REL. Raw skew: -14.02 and -3.64. Raw excess kurtosis: 528.7 and 82.4.",
            "The raw distributions are extremely fat-tailed because of the four structural breaks; ordinary daily variation is much narrower.",
            "Risk models should not assume normality. Use break-aware volatility and explicit tail scenarios rather than relying on a single standard deviation.",
        )
    )

    story.append(
        chart_block(
            5,
            "Correlation Heatmap",
            "correlation_heatmap.png",
            5.60,
            "Summarise relationships among price, volume, delivery, trades and returns.",
            "Two correlation matrices, one per company, with coefficients from -1 to +1.",
            "Open-Close: 1.00 / 0.999. Volume-Trades: 0.893 / 0.954. Volume-Absolute Return: 0.129 / 0.296. Cross-company return correlation: 0.1697.",
            "OHLC fields are nearly redundant; volume is an activity signal, not a directional signal; the two stocks are weakly related.",
            "Use the heatmap to select non-redundant variables for monitoring. Do not interpret correlation as causation or as a stable forecast.",
        )
    )
    story.append(
        chart_block(
            6,
            "Moving Average Analysis",
            "moving_average_analysis.png",
            6.10,
            "Show price trends relative to 20-, 50- and 200-day moving averages.",
            "Two panels, one per company, with Close and three moving averages. Dotted lines mark the suspected breaks.",
            "At 30 April 2021: AP close ₹2,536.40 is below MA20 but above MA50/MA200; REL close ₹1,994.50 is above MA20 but below MA50/MA200. Days above MA200: 71.30% vs 59.52%.",
            "ASIANPAINT shows the stronger long-term nominal trend; RELIANCE shows a short-term bounce within a weaker medium-term trend.",
            "Moving averages are descriptive and lag price. Use them for trend monitoring, not as standalone trading rules, especially near corporate actions.",
        )
    )

    story.append(
        chart_block(
            7,
            "Rolling Volatility Comparison",
            "rolling_volatility_comparison.png",
            6.10,
            "Reveal how volatility changed through time rather than relying on a single full-period average.",
            "20-day and 50-day rolling annualized volatility for both companies, with break days masked.",
            "Latest 20-day volatility: 29.17% AP vs 22.55% REL. Peak 20-day volatility: 121.22% AP on 2003-08-29 and 125.70% REL on 2008-11-11.",
            "Volatility clusters around crises and shocks; the full-period average hides large regime changes and the 2020 spike.",
            "Use rolling volatility and regime alerts for risk monitoring. Set limits by regime, not only by long-run averages.",
        )
    )
    story.append(
        callout(
            "Monitoring takeaway",
            "A volatility dashboard should track at least the 20-day and 50-day measures, "
            "flag breaches of historical percentiles, and annotate known structural breaks. "
            "The break-masked view in the chart is a sensitivity aid, not a substitute for "
            "corporate-action-adjusted prices.",
            color=TEAL,
            bg=TEAL_LIGHT,
        )
    )

    story.append(
        chart_block(
            8,
            "Maximum Drawdown",
            "maximum_drawdown.png",
            6.10,
            "Separate the literal raw drawdown from a more comparable within-segment view.",
            "Top panel: raw drawdown including corporate-action resets. Bottom panel: drawdown within segments split at the four suspected breaks.",
            "Raw maximum drawdown: -92.48% AP and -79.01% REL. Deepest segmented drawdown: -44.94% AP and -68.35% REL. Raw recovery: not observed for either.",
            "The raw drawdown ranking is misleading. The segmented view shows that RELIANCE’s 2008 crisis decline was deeper than ASIANPAINT’s worst within-segment decline.",
            "Use segmented or adjusted drawdowns for stress testing and drawdown limits; disclose the heuristic segment boundaries.",
        )
    )
    story.append(
        callout(
            "Drawdown monitoring",
            "Track peak-to-trough loss, recovery time and current distance from the prior "
            "peak. For RELIANCE, the 2008 segment had not recovered before the next break; "
            "for ASIANPAINT, the 2013 reset makes the raw drawdown unsuitable for "
            "cross-company risk ranking.",
            color=BLUE,
            bg=BLUE_LIGHT,
        )
    )
    return story


def key_findings() -> list:
    story = []
    story += section(12, "Key Findings")
    story.append(
        P(
            "The ten findings below are the analytical core of the project. Each combines "
            "a finding, the numerical evidence and what it means for a stakeholder. The "
            "findings are descriptive and should not be read as forecasts."
        )
    )
    rows = [
        ["Finding", "Supporting numerical evidence", "What it means"],
        [
            "<b>1. Equal coverage, partial final year</b>",
            "10,612 records; 5,306 per company; 5,305 daily returns each; 2021 has 80 records per company.",
            "Daily comparisons are balanced, but 2021 must be excluded from full-year averages.",
        ],
        [
            "<b>2. Nominal price is not performance</b>",
            "Average close: ₹1,247.41 AP vs ₹1,011.32 REL. Median close: ₹889.47 vs ₹938.27. Raw cumulative price change: +564.59% vs +692.41%.",
            "Do not rank the companies by nominal price or raw cumulative price change; both are distorted by unadjusted corporate actions.",
        ],
        [
            "<b>3. RELIANCE dominates share volume, but the gap narrowed</b>",
            "Average volume: 5,583,028 vs 509,672, about 11x. Period ratio: 253.7x in 2000-2004 to 6.9x in 2020-2021.",
            "RELIANCE traded more shares, but ASIANPAINT’s activity changed materially after its 2013 reset; share counts are split-affected.",
        ],
        [
            "<b>4. RELIANCE is more volatile on a comparable basis</b>",
            "Break-excluded annualized volatility: 34.77% REL vs 28.15% AP. Raw: 38.15% vs 35.49%.",
            "Risk limits and scenario ranges should be wider for RELIANCE, using break-aware volatility rather than raw volatility.",
        ],
        [
            "<b>5. RELIANCE had the deeper genuine drawdown</b>",
            "Raw maximum drawdown: -79.01% REL vs -92.48% AP. Deepest segmented drawdown: -68.35% vs -44.94%.",
            "Raw drawdown ranking is misleading; the segmented view is the more defensible risk comparison.",
        ],
        [
            "<b>6. ASIANPAINT had stronger typical annual returns in the comparable window</b>",
            "Comparable average annual return: 30.62% AP vs 19.27% REL. Positive full years: 16/21 vs 13/21.",
            "The evidence favours ASIANPAINT on price-only, break-excluded returns, but not on a total-return basis.",
        ],
        [
            "<b>7. The two stocks are only weakly correlated</b>",
            "Daily return correlation: 0.1697. Close-level correlation: 0.232.",
            "The pair offers some diversification potential, but correlation is time-varying and not causal.",
        ],
        [
            "<b>8. Volume is linked to activity, not direction</b>",
            "Volume-Trades: 0.893 AP / 0.954 REL. Volume-Daily Return: 0.033 / 0.059. Volume-Absolute Return: 0.129 / 0.296.",
            "Volume is useful for liquidity and activity monitoring, not as a directional return signal.",
        ],
        [
            "<b>9. Trading activity changed structurally</b>",
            "Average volume: 20,686 to 2,346,435 AP (2000-2004 to 2020-2021); 5,247,470 to 16,149,896 REL. Volume CV: 1.67 vs 0.89.",
            "Liquidity and participation increased, with heavy tails and spike days; monitor structural shifts separately from price.",
        ],
        [
            "<b>10. Volatility is regime-dependent</b>",
            "Peak 20-day volatility: 121.22% AP (2003-08-29) and 125.70% REL (2008-11-11). Peak 50-day: 77.39% and 96.28%.",
            "Risk is not constant; rolling volatility and stress-period monitoring are more informative than a single historical average.",
        ],
    ]
    table = data_table(rows, [1.55, 2.85, 2.60], align=["L", "L", "L"])
    story.append(table)
    story.append(Spacer(1, 4))
    story.append(
        note(
            "Confidence is highest for directly observed counts and distributions. It is "
            "moderate for break-excluded performance comparisons and segmented drawdowns, "
            "because the break dates are inferred and the source prices are unadjusted."
        )
    )
    return story


def recommendations() -> list:
    story = []
    story += section(13, "Business Decisions and Recommendations")
    story.append(
        P(
            "The findings are converted below into practical decisions for an investor, "
            "analyst or financial research team. The table separates the evidence from the "
            "decision, the expected benefit and the limitation. These are analytical "
            "recommendations, not investment advice."
        )
    )
    rows = [
        ["Finding", "Evidence", "Suggested decision", "Expected benefit", "Limitation"],
        [
            "<b>Risk management</b>",
            "Break-excluded volatility is 34.77% for RELIANCE vs 28.15% for ASIANPAINT.",
            "Use higher volatility assumptions and wider scenario ranges for RELIANCE; document the break treatment.",
            "More realistic risk limits and stress scenarios.",
            "No adjusted prices or risk-free rate; the -35% break rule is heuristic.",
        ],
        [
            "<b>Portfolio diversification</b>",
            "Daily return correlation is 0.1697; close-level correlation is 0.232.",
            "Treat the pair as weakly related when assessing concentration; re-estimate correlation over rolling windows.",
            "Better awareness of concentration and diversification limits.",
            "Only two stocks; correlation is unstable and not causal.",
        ],
        [
            "<b>Trading activity</b>",
            "Average volume is 5,583,028 REL vs 509,672 AP, about 11x; the gap narrowed to 6.9x by 2020-2021.",
            "Use volume and delivery data for execution planning and liquidity monitoring, not for directional bets.",
            "Improved execution sizing and liquidity risk awareness.",
            "Share counts are split-affected; delivery fields have gaps and inconsistencies.",
        ],
        [
            "<b>Volatility monitoring</b>",
            "20-day volatility peaks at 121.22% AP and 125.70% REL; both spike in 2020.",
            "Track 20-day and 50-day rolling volatility with regime alerts and historical percentile bands.",
            "Earlier detection of risk-regime changes.",
            "Break-masked volatility is a sensitivity view; raw-return spikes remain possible.",
        ],
        [
            "<b>Drawdown monitoring</b>",
            "Deepest segmented drawdown is -68.35% REL vs -44.94% AP; neither raw series recovered by 2021-04-30.",
            "Use segmented or adjusted drawdown limits and track recovery time, not only peak-to-trough loss.",
            "Better stress testing and capital-preservation discussion.",
            "Segment boundaries are inferred; recovery may be truncated by the next break or the data end.",
        ],
        [
            "<b>Historical performance comparison</b>",
            "Break-excluded average annual return is 30.62% AP vs 19.27% REL; positive full years are 16/21 vs 13/21.",
            "Present the comparison as a sensitivity result and require adjusted total-return data before any ranking.",
            "Avoids misleading performance conclusions.",
            "No dividends, taxes or verified corporate-action adjustments.",
        ],
        [
            "<b>Data quality improvement</b>",
            "5,700 missing Trades; 1,023 missing deliverable values; 6 delivery contradictions; 17 percentage mismatches; Turnover about 100,000x Volume x VWAP.",
            "Prioritise corporate-action factors, activity-data backfill and turnover reconciliation; keep missing values explicit.",
            "Higher confidence in future return and liquidity analysis.",
            "Requires exchange/vendor data and documentation not present in the source file.",
        ],
        [
            "<b>Reporting and communication</b>",
            "Four one-day declines below -35% dominate several raw statistics.",
            "Lead with break-aware metrics, label raw results clearly and disclose the limitations in every stakeholder pack.",
            "Reduces misinterpretation by business users.",
            "A concise report cannot remove the underlying data limitations.",
        ],
    ]
    story.append(data_table(rows, [1.18, 1.58, 1.62, 1.22, 1.40], align=["L", "L", "L", "L", "L"]))
    story.append(Spacer(1, 6))
    story.append(subheading("How different stakeholders can use the findings"))
    story.append(
        bullet(
            "<b>Investor:</b> use the report as a screening input, not a buy/sell signal. "
            "Ask for adjusted total returns, dividend history and a broader peer set before "
            "making a decision."
        )
    )
    story.append(
        bullet(
            "<b>Equity analyst:</b> focus on the break-aware volatility and drawdown "
            "comparison, monitor the moving-average and correlation regimes, and treat "
            "nominal price changes as non-comparable."
        )
    )
    story.append(
        bullet(
            "<b>Risk team:</b> implement rolling-volatility and segmented-drawdown alerts; "
            "document the heuristic break dates and re-test the thresholds when adjustment "
            "factors become available."
        )
    )
    story.append(
        bullet(
            "<b>Data team:</b> obtain corporate-action adjustment factors, backfill Trades "
            "and deliverable history, reconcile the Turnover unit and validate the anomalous "
            "Last record."
        )
    )
    story.append(Spacer(1, 4))
    story.append(
        callout(
            "Investment-advice boundary",
            "These recommendations are about analysis, monitoring and data quality. They "
            "do not constitute investment advice, a recommendation to buy or sell, or a "
            "forecast of future returns. Historical performance does not guarantee future results.",
            color=RED,
            bg=HexColor("#FBEEF0"),
        )
    )
    return story


def limitations() -> list:
    story = []
    story += section(14, "Limitations")
    story.append(
        P(
            "The conclusions are conditional on the source data. The most important "
            "limitations are structural rather than cosmetic, and they should be disclosed "
            "alongside every headline metric."
        )
    )
    rows = [
        ["Limitation", "Effect on the analysis"],
        ["Unadjusted stock prices", "Returns, volatility, moving averages and drawdowns are distorted around the four suspected corporate actions."],
        ["Corporate-action uncertainty", "The -35% threshold is a heuristic; the exact event type, effective date and adjustment factor are not in the file."],
        ["No dividend information", "All performance figures are price-only, not total returns."],
        ["Partial 2021", "The final year ends on 30 April 2021 and contains only 80 records per company."],
        ["Missing activity data", "5,700 Trades values and 1,023 deliverable values are missing; activity metrics cover shorter periods."],
        ["Delivery inconsistencies", "6 records have deliverable volume above volume; 17 percentage values differ by more than 1 percentage point."],
        ["Turnover scaling anomaly", "Turnover is about 100,000x Volume x VWAP and is excluded from liquidity conclusions."],
        ["One anomalous Last price", "The 2000-10-13 RELIANCE record is retained; Close, not Last, is used for returns."],
        ["Only two companies", "Results are not market-wide and may reflect survivorship or selection bias."],
        ["Correlation is not causation", "Volume, price and volatility relationships are descriptive and can change over time."],
        ["No risk-free rate, taxes or costs", "No Sharpe ratio, net-return conclusion or investable performance claim is possible."],
        ["Break-excluded view is a sensitivity analysis", "Masking four days does not recreate an adjusted price series."],
    ]
    story.append(data_table(rows, [2.30, 4.70], align=["L", "L"]))
    return story


def future_scope() -> list:
    story = []
    story += section(15, "Future Scope")
    story.append(
        P(
            "The project can be extended without changing its core objective: better "
            "evidence for comparison, risk monitoring and data quality."
        )
    )
    rows = [
        ["Extension", "Next step", "Data required"],
        ["Corporate-action adjusted return analysis", "Rebuild prices and returns with verified split and bonus factors.", "Exchange corporate-action history and adjustment factors."],
        ["Broader company comparison", "Add more large-cap and mid-cap companies with the same validation workflow.", "Consistent daily OHLCV and delivery data."],
        ["Sector-level analysis", "Group companies by sector and compare volatility, drawdown and liquidity.", "Sector classification and peer universes."],
        ["Advanced risk analysis", "Add beta, Value-at-Risk, stress scenarios and factor exposures.", "Market index, risk-free rate and factor data."],
        ["Portfolio diversification", "Estimate rolling correlations and portfolio-level drawdowns for multiple assets.", "Multi-asset return history and covariance inputs."],
        ["Data quality and backfill", "Automate reconciliation of trades, delivery and turnover fields.", "Exchange archives, vendor feeds and unit documentation."],
        ["Real-time monitoring", "Connect the metrics to a live market feed and alerting layer.", "Streaming prices, volumes and corporate-action updates."],
    ]
    story.append(data_table(rows, [1.85, 2.90, 2.25], align=["L", "L", "L"]))
    return story


def conclusion() -> list:
    story = []
    story += section(16, "Conclusion")
    story.append(
        P(
            "The dataset is structurally clean: 10,612 records, 5,306 per company, no "
            "duplicates, no invalid dates, complete OHLCV fields and no core OHLC "
            "violations. The analysis also demonstrates why data quality is not only about "
            "missing values: four extreme price resets materially change the interpretation "
            "of returns and risk."
        )
    )
    story.append(
        P(
            "RELIANCE was the more heavily traded stock and the more volatile stock after "
            "likely corporate-action breaks were isolated. It also suffered the deeper "
            "genuine drawdown in 2008. ASIANPAINT had the higher nominal average price and, "
            "on a break-excluded, price-only basis, the stronger typical annual return and "
            "lower volatility. The two return series were only weakly correlated."
        )
    )
    story.append(
        P(
            "These findings support four practical uses: liquidity and execution monitoring, "
            "risk-limit calibration, segmentation-aware drawdown review, and diversification "
            "discussion. They do not support a total-return ranking, a price forecast or an "
            "investment recommendation. The next step is to obtain verified corporate-action "
            "adjustment factors, dividend data and better activity history, then repeat the "
            "return, volatility and drawdown analysis on an adjusted basis."
        )
    )
    story.append(
        callout(
            "Decision readiness",
            "High confidence: record coverage, volume levels, price distributions and the "
            "four extreme dates. Moderate confidence: break-excluded volatility, segmented "
            "drawdowns and comparable annual returns. Low confidence: any claim about "
            "investable performance or future returns. Additional data is required before "
            "the low-confidence decisions can be upgraded.",
            color=TEAL,
            bg=TEAL_LIGHT,
        )
    )
    return story


def appendix() -> list:
    story = []
    story += section(17, "Appendix – Delivered Files")
    story.append(
        P(
            "The project keeps one original dataset, one cleaned dataset, one reproducible "
            "analysis script, one Markdown report, one PDF report and eight chart exhibits."
        )
    )
    files = [
        ["File", "Purpose"],
        ["RELIANCE_plus_ASIANPAINT_historical_data.csv", "Original immutable source; SHA-256 verified."],
        ["cleaned_stock_market_data.csv", "Cleaned 10,612 x 15 dataset with explicit missing values."],
        ["run_analysis.py", "Single reproducible analysis pipeline."],
        ["requirements.txt", "Python dependencies for the analysis and PDF generation."],
        ["FINAL_STOCK_MARKET_ANALYSIS_REPORT.md", "Detailed analytical Markdown report."],
        ["FINAL_STOCK_MARKET_ANALYSIS_REPORT.pdf", "This stakeholder-ready PDF report."],
        ["visualizations/", "Eight PNG exhibits used throughout this report."],
    ]
    story.append(data_table(files, [3.05, 3.95], align=["L", "L"]))
    story.append(Spacer(1, 6))
    story.append(subheading("Chart exhibits"))
    charts = [
        ["Figure", "File", "Section"],
        ["Figure 1", "historical_price_comparison.png", "13.1"],
        ["Figure 2", "trading_volume_comparison.png", "13.2"],
        ["Figure 3", "annual_returns_comparison.png", "13.3"],
        ["Figure 4", "daily_returns_distribution.png", "13.4"],
        ["Figure 5", "correlation_heatmap.png", "13.5"],
        ["Figure 6", "moving_average_analysis.png", "13.6"],
        ["Figure 7", "rolling_volatility_comparison.png", "13.7"],
        ["Figure 8", "maximum_drawdown.png", "13.8"],
    ]
    story.append(data_table(charts, [1.05, 4.25, 1.70], align=["L", "L", "C"]))
    story.append(Spacer(1, 6))
    story.append(
        note(
            "Verification completed: the original CSV hash was unchanged; the cleaned "
            "dataset contains 10,612 records and 15 columns; the cleaned values were "
            "record-level checked against the original; and all eight required charts "
            "were present when the PDF was generated."
        )
    )
    return story


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def build() -> None:
    doc = StockReportDoc(
        str(OUTPUT_PDF),
        pagesize=A4,
        leftMargin=LEFT,
        rightMargin=RIGHT,
        topMargin=0.95 * inch,
        bottomMargin=0.80 * inch,
        title="Stock Market Data Analytics: RELIANCE vs ASIANPAINT",
        author="Data Analyst",
        subject="Historical Performance, Risk Analysis and Business Insights",
        creator="ReportLab",
        keywords="stock market, RELIANCE, ASIANPAINT, volatility, drawdown, correlation",
    )

    cover_frame = Frame(
        0, 0, PAGE_W, PAGE_H,
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
        id="cover-frame",
    )
    content_frame = Frame(
        LEFT,
        CONTENT_BOTTOM,
        CONTENT_W,
        CONTENT_H,
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
        id="content-frame",
    )
    doc.addPageTemplates(
        [
            PageTemplate(id="Cover", frames=[cover_frame], onPage=draw_cover),
            PageTemplate(id="Content", frames=[content_frame], onPage=draw_header_footer),
        ]
    )

    story = []
    story += cover_page()
    story += table_of_contents(doc.toc)
    story.append(PageBreak())
    story += executive_summary()
    story += business_objectives()
    story += dataset_overview()
    story += methodology()
    story += descriptive_statistics()
    story += kpi_summary()
    story += historical_price_analysis()
    story += financial_performance()
    story += risk_analysis()
    story += correlation_analysis()
    story += visualization_interpretation()
    story.append(PageBreak())
    story += key_findings()
    story += recommendations()
    story += limitations()
    story += future_scope()
    story += conclusion()
    story.append(PageBreak())
    story += appendix()

    doc.multiBuild(story, canvasmaker=NumberedCanvas)
    print(f"PDF generated: {OUTPUT_PDF}")
    print(f"Pages: {doc.page}")


if __name__ == "__main__":
    build()
