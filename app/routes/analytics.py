"""Dynamic analytics routes — day-wise and monthly production volume reports."""

from datetime import datetime, date

from flask import Blueprint, render_template, jsonify, request, send_file
from flask_login import login_required

from app.decorators import admin_required
from app.services.analytics_service import (
    generate_daywise_report,
    generate_monthly_report,
    export_analytics_excel,
)

analytics_bp = Blueprint("analytics", __name__)

_MAX_DAYWISE_DAYS   = 92   # ~one quarter
_MAX_MONTHLY_MONTHS = 36   # 3 years


def _parse_plant_codes() -> list | None:
    """Parse the optional ?plants=code1,code2 query param. Returns None if absent."""
    raw = request.args.get("plants", "").strip()
    if not raw:
        return None
    codes = [c.strip() for c in raw.split(",") if c.strip()]
    return codes if codes else None


def _parse_dates() -> tuple[date, date]:
    """Read ?from=&to= as dates. Raises ValueError with a message for the user."""
    from_str, to_str = request.args.get("from"), request.args.get("to")
    if not from_str or not to_str:
        raise ValueError("'from' and 'to' query parameters are required")
    try:
        from_date = datetime.strptime(from_str, "%Y-%m-%d").date()
        to_date   = datetime.strptime(to_str,   "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Invalid date format. Use YYYY-MM-DD") from None
    return from_date, to_date


def _daywise_range() -> tuple[date, date]:
    from_date, to_date = _parse_dates()
    if from_date > to_date:
        raise ValueError("'from' date must be on or before 'to' date")
    span = (to_date - from_date).days + 1
    if span > _MAX_DAYWISE_DAYS:
        raise ValueError(
            f"Date range is {span} days — max is {_MAX_DAYWISE_DAYS}. "
            "Use the Monthly Summary tab for longer periods."
        )
    return from_date, to_date


def _monthly_range() -> tuple[date, date]:
    from_date, to_date = _parse_dates()
    from_month = from_date.replace(day=1)
    to_month   = to_date.replace(day=1)
    if from_month > to_month:
        raise ValueError("'from' month must be on or before 'to' month")
    n_months = (to_month.year - from_month.year) * 12 + (to_month.month - from_month.month) + 1
    if n_months > _MAX_MONTHLY_MONTHS:
        raise ValueError(f"Month range is {n_months} months — max is {_MAX_MONTHLY_MONTHS}.")
    return from_month, to_month


def _send_workbook(data: dict, filename: str):
    view = "invoiced" if request.args.get("view") == "invoiced" else "production"
    suffix = "_Invoiced" if view == "invoiced" else ""
    return send_file(
        export_analytics_excel(data, view=view),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"{filename}{suffix}.xlsx",
    )


def _hide_zero() -> bool:
    return request.args.get("hide_zero", "false").lower() == "true"


# ── Page ──────────────────────────────────────────────────────────────────────

@analytics_bp.route("/analytics")
@admin_required
def analytics_page():
    return render_template("analytics.html")


# ── Day-wise API ──────────────────────────────────────────────────────────────

@analytics_bp.route("/api/analytics/daywise")
@admin_required
def api_analytics_daywise():
    try:
        from_date, to_date = _daywise_range()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(generate_daywise_report(from_date, to_date, _hide_zero(), _parse_plant_codes()))


@analytics_bp.route("/api/analytics/daywise/export")
@admin_required
def api_analytics_daywise_export():
    try:
        from_date, to_date = _daywise_range()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    data = generate_daywise_report(from_date, to_date, _hide_zero(), _parse_plant_codes())
    return _send_workbook(data, f"Daywise_Volume_{from_date}_{to_date}")


# ── Monthly API ───────────────────────────────────────────────────────────────

@analytics_bp.route("/api/analytics/monthly")
@admin_required
def api_analytics_monthly():
    try:
        from_month, to_month = _monthly_range()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(generate_monthly_report(from_month, to_month, _hide_zero(), _parse_plant_codes()))


@analytics_bp.route("/api/analytics/monthly/export")
@admin_required
def api_analytics_monthly_export():
    try:
        from_month, to_month = _monthly_range()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    data = generate_monthly_report(from_month, to_month, _hide_zero(), _parse_plant_codes())
    return _send_workbook(data, f"Monthly_Volume_{from_month:%Y-%m}_{to_month:%Y-%m}")
