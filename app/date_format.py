"""One date style for every report, matching Excel's day-month-year display.

Text dates read DD-MM-YYYY (10-12-2026) and months read Mmm-YY (Dec-26).
Workbook cells hold real dates with the matching number format, so Excel
can sort, filter and do arithmetic on them. JSON APIs keep ISO dates.
"""

from datetime import date, datetime

EXCEL_DATE_FORMAT = "DD-MM-YYYY"
EXCEL_MONTH_FORMAT = "MMM-YY"


def to_date(value):
    """Accept a date, datetime or ISO string; return a date (or None)."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def fmt_date(value) -> str:
    d = to_date(value)
    return d.strftime("%d-%m-%Y") if d else ""


def fmt_month(value) -> str:
    d = to_date(value)
    return d.strftime("%b-%y") if d else ""


def fmt_datetime(value) -> str:
    return value.strftime("%d-%m-%Y %H:%M") if value else ""
