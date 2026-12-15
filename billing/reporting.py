"""Sales date ranges and Excel export helpers for the reports page."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from io import BytesIO
import zipfile
from typing import Mapping

from django.db.models import Count, Sum
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .models import Invoice

RANGE_CHOICES = (
    ('today', 'Today'),
    ('yesterday', 'Yesterday'),
    ('this_week', 'This Week (Mon - Sun)'),
    ('last_week', 'Last Week (Mon - Sun)'),
    ('this_month', 'This Month'),
    ('last_month', 'Last Month'),
    ('this_year', 'This Year'),
    ('custom', 'Custom Range'),
)

RANGE_LABELS = dict(RANGE_CHOICES)

HEADER_FILL = PatternFill('solid', fgColor='19282F')
HEADER_FONT = Font(color='FFFFFF', bold=True)
TITLE_FONT = Font(bold=True, size=14, color='19282F')
META_FONT = Font(italic=True, size=10, color='555555')
TOTAL_FONT = Font(bold=True)
_MONEY_FORMAT = '#,##0.00;[Red]-#,##0.00'
_THIN = Side(style='thin', color='9AA5AE')
BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)


def _parse_date(value) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value).strip())
    except (TypeError, ValueError):
        return None


def _start_of_day(day: date):
    return timezone.make_aware(datetime.combine(day, time.min))


def _month_window(anchor: date) -> tuple[date, date]:
    first = anchor.replace(day=1)
    next_month = (first + timedelta(days=32)).replace(day=1)
    return first, next_month - timedelta(days=1)


def resolve_range(params: Mapping[str, str]) -> dict:
    """Resolve ``range`` (plus custom ``start_date``/``end_date``) into a window.

    The returned ``start`` is inclusive and ``end`` is exclusive so filtering
    can use ``created_at__gte=start, created_at__lt=end``.
    """
    key = str(params.get('range') or '').strip() or 'this_month'
    if key not in RANGE_LABELS:
        key = 'this_month'

    today = timezone.localdate()

    if key == 'today':
        start_day = end_day = today
    elif key == 'yesterday':
        start_day = end_day = today - timedelta(days=1)
    elif key == 'this_week':
        start_day = today - timedelta(days=today.weekday())
        end_day = start_day + timedelta(days=6)
    elif key == 'last_week':
        start_day = today - timedelta(days=today.weekday() + 7)
        end_day = start_day + timedelta(days=6)
    elif key == 'this_month':
        start_day, end_day = _month_window(today)
    elif key == 'last_month':
        start_day, end_day = _month_window(today - timedelta(days=28))
    elif key == 'this_year':
        start_day = date(today.year, 1, 1)
        end_day = date(today.year, 12, 31)
    else:  # custom
        start_day = _parse_date(params.get('start_date')) or today.replace(day=1)
        end_day = _parse_date(params.get('end_date')) or today
        if end_day < start_day:
            start_day, end_day = end_day, start_day

    window = f"{start_day.strftime('%d %b %Y')} - {end_day.strftime('%d %b %Y')}"
    return {
        'key': key,
        'label': RANGE_LABELS[key],
        'window': window,
        'start': _start_of_day(start_day),
        'end': _start_of_day(end_day + timedelta(days=1)),
        'start_date': start_day,
        'end_date': end_day,
        'is_custom': key == 'custom',
    }


def invoices_in_range(rng: dict):
    return (
        Invoice.objects
        .filter(created_at__gte=rng['start'], created_at__lt=rng['end'])
        .prefetch_related('items')
        .order_by('created_at')
    )


def range_summary(rng: dict) -> dict:
    totals = Invoice.objects.filter(
        created_at__gte=rng['start'],
        created_at__lt=rng['end'],
    ).aggregate(
        orders=Count('id'),
        revenue=Sum('total_amount'),
        cost=Sum('total_cost'),
    )
    revenue = totals['revenue'] or 0
    cost = totals['cost'] or 0
    orders = totals['orders'] or 0
    return {
        'orders': orders,
        'revenue': revenue,
        'cost': cost,
        'profit': revenue - cost,
        'average': (revenue / orders) if orders else 0,
    }


def sales_filename(rng: dict) -> str:
    return f"TPK-Sales_{rng['start_date'].isoformat()}_to_{rng['end_date'].isoformat()}.xlsx"


def _invoice_row(invoice) -> list:
    items = list(invoice.items.all())
    quantity = sum(item.quantity for item in items)
    return [
        f'INV-{invoice.invoice_number}',
        invoice.created_at.strftime('%d-%m-%Y'),
        invoice.created_at.strftime('%H:%M'),
        invoice.customer_name,
        invoice.customer_phone or '-',
        invoice.get_payment_mode_display(),
        len(items),
        quantity,
        float(invoice.total_amount),
        float(invoice.total_cost),
        float(invoice.profit),
    ]


def _style_sheet(ws, header_row: int, widths: list[int], money_columns: list[int]) -> None:
    for cell in ws[header_row]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = BORDER
    for index, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(index)].width = width
    for row in ws.iter_rows(min_row=header_row + 1):
        for cell in row:
            cell.border = BORDER
            if cell.column in money_columns and isinstance(cell.value, (int, float)):
                cell.number_format = _MONEY_FORMAT
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)


def build_sales_workbook(invoices, rng: dict, summary: dict | None = None) -> bytes:
    """Build an .xlsx workbook with invoice level and item level sale data."""
    summary = summary or range_summary(rng)
    invoices = list(invoices)

    wb = Workbook()

    # ---- Sheet 1: invoice level sales -------------------------------
    ws = wb.active
    ws.title = 'Sales'
    headers = [
        'Invoice No', 'Date', 'Time', 'Customer', 'Phone', 'Payment Mode',
        'Items', 'Quantity', 'Revenue (INR)', 'Cost (INR)', 'Profit (INR)',
    ]
    ws.append(['Thaatha Petti Kadai - Sales Report'])
    ws.append([f"Period: {rng['label']} ({rng['window']})"])
    ws.append([
        f"Orders: {summary['orders']}   |   Revenue: Rs {summary['revenue']:,.2f}   |   "
        f"Cost: Rs {summary['cost']:,.2f}   |   Profit: Rs {summary['profit']:,.2f}"
    ])
    ws.append([])
    ws.append(headers)

    for invoice in invoices:
        ws.append(_invoice_row(invoice))

    first_data_row = 6
    last_data_row = first_data_row + len(invoices) - 1
    if invoices:
        ws.append(['TOTAL', '', '', '', '', '', '', ''] + [
            f'=SUM(I{first_data_row}:I{last_data_row})',
            f'=SUM(J{first_data_row}:J{last_data_row})',
            f'=SUM(K{first_data_row}:K{last_data_row})',
        ])
        for cell in ws[ws.max_row]:
            cell.font = TOTAL_FONT
            cell.fill = PatternFill('solid', fgColor='D3ECA7')

    ws['A1'].font = TITLE_FONT
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=len(headers))
    ws['A2'].font = META_FONT
    ws['A3'].font = META_FONT
    _style_sheet(
        ws,
        header_row=5,
        widths=[16, 12, 8, 24, 15, 14, 8, 10, 15, 14, 14],
        money_columns=[9, 10, 11],
    )

    # ---- Sheet 2: item level sales ----------------------------------
    detail = wb.create_sheet('Item Sales')
    detail_headers = [
        'Invoice No', 'Date', 'Customer', 'Product', 'HSN/SAC', 'GST %',
        'Quantity', 'Rate (INR)', 'Amount (INR)', 'Cost (INR)', 'Profit (INR)',
    ]
    detail.append(['Thaatha Petti Kadai - Item Wise Sales'])
    detail.append([f"Period: {rng['label']} ({rng['window']})"])
    detail.append([])
    detail.append(detail_headers)

    for invoice in invoices:
        for item in invoice.items.all():
            detail.append([
                f'INV-{invoice.invoice_number}',
                invoice.created_at.strftime('%d-%m-%Y'),
                invoice.customer_name,
                item.product_name,
                item.hsn_code or '-',
                float(item.gst_rate),
                item.quantity,
                float(item.selling_price),
                float(item.total),
                float(item.cost_price) * item.quantity,
                float(item.profit),
            ])

    if detail.max_row >= 5:
        detail_start = 5
        detail_end = detail.max_row
        detail.append(['TOTAL', '', '', '', '', '', '', ''] + [
            f'=SUM(I{detail_start}:I{detail_end})',
            f'=SUM(J{detail_start}:J{detail_end})',
            f'=SUM(K{detail_start}:K{detail_end})',
        ])
        for cell in detail[detail.max_row]:
            cell.font = TOTAL_FONT
            cell.fill = PatternFill('solid', fgColor='D3ECA7')

    detail['A1'].font = TITLE_FONT
    detail.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(detail_headers))
    detail.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(detail_headers))
    detail['A2'].font = META_FONT
    _style_sheet(
        detail,
        header_row=4,
        widths=[16, 12, 24, 26, 12, 9, 10, 13, 14, 13, 13],
        money_columns=[8, 9, 10, 11],
    )

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def zip_filename(rng: dict) -> str:
    return f"TPK-Sales_{rng['start_date'].isoformat()}_to_{rng['end_date'].isoformat()}.zip"


def build_sales_zip(rng: dict, render_pdf) -> tuple[bytes, str, int]:
    """Bundle the sales workbook + invoice PDFs of ``rng`` into one ZIP.

    ``render_pdf`` is a callable that takes an invoice and returns its PDF
    bytes (kept as a parameter so this module stays import-cycle free).

    Returns ``(zip_bytes, filename, invoice_count)``.
    """
    invoices = list(invoices_in_range(rng))
    summary = range_summary(rng)
    excel = build_sales_workbook(invoices, rng, summary)

    buffer = BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(sales_filename(rng), excel)
        for invoice in invoices:
            archive.writestr(
                f'invoices/INV-{invoice.invoice_number}.pdf',
                render_pdf(invoice),
            )
    return buffer.getvalue(), zip_filename(rng), len(invoices)
