"""Every report shows dates in the Excel day-month-year style."""

from datetime import date, datetime
from unittest import TestCase

from openpyxl import load_workbook

from app.date_format import EXCEL_DATE_FORMAT, EXCEL_MONTH_FORMAT, fmt_date, fmt_datetime, fmt_month
from app.services.analytics_service import export_analytics_excel


def _analytics(kind, keys, labels):
    row = {"plant_name": "Plant A", "volumes": [1.0] * len(keys), "total": float(len(keys)),
           "invoiced_volumes": [0.0] * len(keys), "invoiced_total": 0.0}
    sub = {k: v for k, v in row.items() if k != "plant_name"}
    data = {"type": kind, "regions": [{"name": "North", "plants": [row], "subtotal": sub}],
            "company_total": sub}
    if kind == "daywise":
        data.update(from_date=keys[0], to_date=keys[-1], dates=keys, date_labels=labels)
    else:
        data.update(from_month=keys[0], to_month=keys[-1], months=keys, month_labels=labels)
    return data


class DateFormatTests(TestCase):
    def test_text_formats(self):
        self.assertEqual(fmt_date(date(2026, 12, 9)), "09-12-2026")
        self.assertEqual(fmt_date("2026-12-09"), "09-12-2026")
        self.assertEqual(fmt_date(datetime(2026, 12, 9, 23, 59)), "09-12-2026")
        self.assertEqual(fmt_date(None), "")
        self.assertEqual(fmt_month("2026-12-01"), "Dec-26")
        self.assertEqual(fmt_datetime(datetime(2026, 12, 9, 7, 5)), "09-12-2026 07:05")

    def test_daywise_export_uses_real_dates(self):
        keys = ["2026-12-08", "2026-12-09"]
        ws = load_workbook(export_analytics_excel(_analytics("daywise", keys, ["08-12-2026", "09-12-2026"]))).active
        self.assertEqual(ws.cell(2, 1).value, "Period: 08-12-2026 to 09-12-2026")
        for col, iso in ((3, keys[0]), (4, keys[1])):
            cell = ws.cell(4, col)
            self.assertEqual(cell.value.date(), date.fromisoformat(iso))
            self.assertEqual(cell.number_format, EXCEL_DATE_FORMAT)

    def test_monthly_export_uses_real_months(self):
        keys = ["2026-11-01", "2026-12-01"]
        ws = load_workbook(export_analytics_excel(_analytics("monthly", keys, ["Nov-26", "Dec-26"]))).active
        self.assertEqual(ws.cell(2, 1).value, "Period: Nov-26 to Dec-26")
        self.assertEqual(ws.cell(4, 3).value.date(), date(2026, 11, 1))
        self.assertEqual(ws.cell(4, 3).number_format, EXCEL_MONTH_FORMAT)
