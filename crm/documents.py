"""Формирование документов .docx и .xlsx из данных CRM."""

from io import BytesIO

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _file_response(buffer, filename, content_type):
    """Отдаёт сформированный файл браузеру для скачивания."""
    response = HttpResponse(buffer.getvalue(), content_type=content_type)
    response["Content-Disposition"] = f"attachment; filename*=UTF-8''{filename}"
    return response


def contract_docx(contract):
    """Договор об оказании платных образовательных услуг по данным сделки."""
    deal = contract.deal
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)

    head = doc.add_paragraph()
    head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = head.add_run(
        f"ДОГОВОР № {contract.number}\nоб оказании платных образовательных услуг"
    )
    run.bold = True
    doc.add_paragraph(f"г. Москва{' ' * 90}{contract.date:%d.%m.%Y}")
    doc.add_paragraph(
        "ЧОУ ВО «Московский университет имени С.Ю. Витте», именуемое в дальнейшем «Исполнитель», "
        f"и {deal.client.full_name}, именуемый(ая) в дальнейшем «Заказчик», заключили настоящий договор "
        "о нижеследующем."
    )
    doc.add_paragraph("1. Предмет договора", style="Heading 2")
    doc.add_paragraph(
        f"Исполнитель обязуется оказать образовательную услугу по программе «{deal.program.title}» "
        f"в объёме {deal.program.hours} ак. ч, форма обучения - {deal.program.get_study_format_display().lower()}, "
        f"количество слушателей - {deal.seats}. По окончании выдаётся документ: {deal.program.document}."
    )
    doc.add_paragraph("2. Стоимость и порядок оплаты", style="Heading 2")
    doc.add_paragraph(
        f"Полная стоимость услуг составляет {contract.amount:,.2f} руб. "
        "(НДС не облагается). Оплата производится по графику.".replace(",", " ")
    )
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    for cell, text in zip(table.rows[0].cells, ["№", "Срок оплаты", "Сумма, руб."]):
        cell.text = text
    for i, p in enumerate(contract.payments.all(), 1):
        row = table.add_row().cells
        row[0].text, row[1].text, row[2].text = (
            str(i),
            f"{p.due_date:%d.%m.%Y}",
            f"{p.amount:.2f}",
        )
    doc.add_paragraph("3. Реквизиты и подписи сторон", style="Heading 2")
    doc.add_paragraph(
        "Исполнитель: ____________________        Заказчик: ____________________"
    )
    doc.add_paragraph(
        f"Документ сформирован в CRM {timezone.localtime():%d.%m.%Y %H:%M}. "
        f"Ответственный менеджер: {deal.manager}."
    )
    buffer = BytesIO()
    doc.save(buffer)
    return _file_response(buffer, f"dogovor_{contract.pk}.docx", DOCX_TYPE)


def table_xlsx(title, headers, rows, filename):
    """Универсальная выгрузка таблицы в Excel с оформлением шапки."""
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.append([title])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append(
        [f"Сформировано: {timezone.localtime():%d.%m.%Y %H:%M}, {settings.SITE_NAME}"]
    )
    ws.append(headers)
    fill = PatternFill("solid", fgColor="8A1538")
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=3, column=col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = fill
        cell.alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True
        )
        ws.column_dimensions[get_column_letter(col)].width = 22
    for row in rows:
        ws.append(list(row))
    buffer = BytesIO()
    wb.save(buffer)
    return _file_response(buffer, filename, XLSX_TYPE)


def report_docx(title, headers, rows, filename, note=""):
    """Отчёт в Word: заголовок, таблица и примечание."""
    doc = Document()
    doc.styles["Normal"].font.name = "Times New Roman"
    doc.styles["Normal"].font.size = Pt(12)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(title).bold = True
    doc.add_paragraph(f"Дата формирования: {timezone.localtime():%d.%m.%Y %H:%M}")
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for cell, text in zip(table.rows[0].cells, headers):
        cell.text = str(text)
    for row in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = "" if value is None else str(value)
    if note:
        doc.add_paragraph(note)
    buffer = BytesIO()
    doc.save(buffer)
    return _file_response(buffer, filename, DOCX_TYPE)
