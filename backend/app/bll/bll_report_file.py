"""L'écriture d'un rapport (US-029) en Excel (openpyxl) ou en PDF (fpdf2).

Des fonctions pures : un `EntReport` entre, des octets sortent. Le PDF embarque
Liberation Sans (`app/assets/fonts`, licence SIL OFL) : les polices de base de
fpdf2 ne savent écrire ni les accents hors latin-1 ni « — »."""

import io
import re
import unicodedata
from datetime import date
from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.entities.ent_report import Cell, ColumnKind, EntReport, EntSection, ExportFormat, Orientation

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
ORGANISATION = "AAN — CUFDC"
MEDIA_TYPES = {
    ExportFormat.XLSX: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ExportFormat.PDF: "application/pdf",
}


def file_slug(*parts: str) -> str:
    """« Conduite sur la rampe », « 2026-12-02 » → « conduite-sur-la-rampe-2026-12-02 »."""
    text = "-".join(p for p in parts if p)
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-") or "export"


def file_name(report: EntReport, fmt: ExportFormat) -> str:
    return f"{report.file_stem}.{fmt.value}"


def french_date(value: date) -> str:
    return value.strftime("%d/%m/%Y")


def _text(value: Cell) -> str:
    if value is None:
        return ""
    if isinstance(value, date):
        return french_date(value)
    return str(value)


def edited_line(report: EntReport) -> str:
    return f"Édité le {report.edited_at.strftime('%d/%m/%Y à %H:%M')} par {report.edited_by}"


def render(report: EntReport, fmt: ExportFormat) -> bytes:
    return to_xlsx(report) if fmt is ExportFormat.XLSX else to_pdf(report)


# --- Excel -------------------------------------------------------------------


def to_xlsx(report: EntReport) -> bytes:
    """Une feuille : le titre, les détails, « Édité le … », puis chaque section
    à la suite (son titre, sa ligne de titres, ses lignes, sa note). Les dates
    sont de vraies dates (format JJ/MM/AAAA). Un rapport d'une seule section
    garde un filtre automatique et sa ligne de titres figée."""
    book = Workbook()
    sheet = book.active
    sheet.title = report.title[:31]
    sheet.append([f"{ORGANISATION} — {report.title}"])
    sheet["A1"].font = Font(bold=True, size=13)
    for line in report.details:
        sheet.append([line])
    sheet.append([edited_line(report)])
    single = len(report.sections) == 1
    widths: dict[int, int] = {}
    for section in report.sections:
        sheet.append([])
        if section.title:
            sheet.append([section.title])
            sheet.cell(row=sheet.max_row, column=1).font = Font(bold=True, size=12)
        header_row = sheet.max_row + 1
        sheet.append([c.title for c in section.columns])
        for cell in sheet[header_row]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="DCE6F5")
            cell.alignment = Alignment(vertical="center")
        for row in section.rows:
            sheet.append(list(row))
            for index, column in enumerate(section.columns, start=1):
                if column.kind is ColumnKind.DATE:
                    sheet.cell(row=sheet.max_row, column=index).number_format = "DD/MM/YYYY"
        if not section.rows:
            sheet.append([section.empty_text])
        elif single:
            sheet.auto_filter.ref = f"A{header_row}:{get_column_letter(len(section.columns))}{sheet.max_row}"
        if single:
            sheet.freeze_panes = f"A{header_row + 1}"
        if section.note:
            sheet.append([section.note])
            sheet.cell(row=sheet.max_row, column=1).font = Font(italic=True, size=9)
        for index, column in enumerate(section.columns, start=1):
            longest = max([len(column.title), *(len(_text(r[index - 1])) for r in section.rows)])
            widths[index] = max(widths.get(index, 0), longest)
    for index, longest in widths.items():
        sheet.column_dimensions[get_column_letter(index)].width = min(max(longest + 2, 10), 60)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


# --- PDF ---------------------------------------------------------------------


class _ReportPdf(FPDF):
    def __init__(self, report: EntReport) -> None:
        super().__init__(orientation="L" if report.orientation is Orientation.LANDSCAPE else "P", format="A4")
        self.report = report
        self.add_font("Liberation", "", str(FONTS / "LiberationSans-Regular.ttf"))
        self.add_font("Liberation", "B", str(FONTS / "LiberationSans-Bold.ttf"))
        self.set_margins(15, 15, 15)
        self.set_auto_page_break(auto=True, margin=18)
        self.set_title(f"{ORGANISATION} — {report.title}")
        self.set_creator("CUFDC")

    def header(self) -> None:
        self.set_font("Liberation", "B", 9)
        self.set_text_color(60, 60, 60)
        self.cell(0, 5, ORGANISATION, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(180, 180, 180)
        self.line(self.l_margin, self.get_y() + 1, self.w - self.r_margin, self.get_y() + 1)
        self.ln(4)
        self.set_text_color(0, 0, 0)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Liberation", "", 8)
        self.set_text_color(90, 90, 90)
        self.cell(0, 5, edited_line(self.report), align="L")
        self.set_x(self.l_margin)
        self.cell(0, 5, f"Page {self.page_no()} / {{nb}}", align="R")


def to_pdf(report: EntReport) -> bytes:
    """A4, l'en-tête « AAN — CUFDC », le titre et les détails, puis chaque
    section : son titre, son tableau, dont la ligne de titres se répète en haut
    de chaque page, et sa note."""
    pdf = _ReportPdf(report)
    pdf.add_page()
    pdf.set_font("Liberation", "B", 14)
    pdf.multi_cell(0, 7, report.title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Liberation", "", 10)
    for line in report.details:
        pdf.multi_cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")
    for index, section in enumerate(report.sections):
        pdf.ln(3 if index == 0 else 6)
        if section.title:
            pdf.set_font("Liberation", "B", 11)
            pdf.multi_cell(0, 6, section.title, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
        _pdf_section(pdf, section)
    return bytes(pdf.output())


def _pdf_section(pdf: FPDF, section: EntSection) -> None:
    if not section.rows:
        pdf.set_font("Liberation", "", 10)
        pdf.multi_cell(0, 6, section.empty_text, new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.set_font("Liberation", "", 9)
        align = tuple("RIGHT" if c.kind is ColumnKind.NUMBER else "LEFT" for c in section.columns)
        with pdf.table(
            col_widths=tuple(c.weight for c in section.columns),
            text_align=align,
            line_height=5,
            headings_style=FontFace(emphasis="BOLD", fill_color=(220, 230, 245)),
            borders_layout="HORIZONTAL_LINES",
            padding=1,
        ) as table:
            table.row([c.title for c in section.columns])
            for row in section.rows:
                table.row([_text(v) for v in row])
    if section.note:
        pdf.ln(1)
        pdf.set_font("Liberation", "", 8)
        pdf.set_text_color(90, 90, 90)
        pdf.multi_cell(0, 4, section.note, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
