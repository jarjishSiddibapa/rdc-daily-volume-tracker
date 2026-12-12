# Changelog

## Unreleased

### Polish pass: interface, behaviour and speed
- Dialogs: Esc, click outside, Enter to save, focus kept inside, a warning before discarding edits, opening animation.
- Manual entry: plant search, Areas order, and Save All now sends only the days you changed (blank days are no longer saved as zero).
- Targets: Enter/Esc editing, unsaved markers, dark-theme month banner, blank cells in an upload are skipped.
- Fixed: analytics date presets off by a day before 05:30 IST; month pickers on phones; ERP sync reported as failed while still running; overlapping syncs; analytics exports ignoring range limits; four audit filters rejected; plant download ignoring Areas order.
- Fixed: saving two or more database backup times always failed; backup settings were cut off on phones; the targets month now reads "December 2026".
- Accessibility labels, keyboard access for switches and ERP Sync, mobile top bar, faster page entrance, SQL totals for monthly invoiced quantity.

- UI: added a "Daily slip" button on Dashboard and Report that prints the day's figures as a receipt-style slip (MTD, balance days, produced, invoiced, budget, last month, last year, by-area totals) with an On track / Watch / Behind seal.
- UI: delete confirmations now need a press-and-hold; primary buttons press down; KPI digits settle when values change; Sync ERP reports its result on the button; the targets upload accepts a dropped Excel file; wide tables fade at scrollable edges; success toasts draw a tick; sign-in shows the app mark while loading. All skip motion when the device asks for reduced motion.
- Reports: every date now uses the Excel day-month-year style, DD-MM-YYYY (09-12-2026), and months read Mmm-YY (Dec-26). This covers the daily report and its workbook, the day-wise and monthly analytics and their workbooks, the daily and zero-volume emails, the summary line, the audit log and the date pickers. Day and month column headers in exported workbooks are real Excel dates, so they sort and filter. The daily workbook's "Last Year" header now names last year's month instead of this year's. JSON APIs and file names keep ISO dates.
- Security: deactivated users lose their web session and API tokens immediately (previously an open session kept working, and a token lasted up to 24 hours after the account was disabled or deleted).
- Security: password-reset links use the new `APP_BASE_URL` setting instead of the request `Host` header; set it in `.env` (see `.env.example`).
- Security: login and API-token sign-in now spend the same bcrypt time for unknown usernames, the post-login `next` redirect accepts only same-site paths, and JSON login with an empty body no longer errors.
- Security: HTML escaping in the browser now covers quotes, and inline click handlers pass names through `jsAttr()`, so an apostrophe or quote in a plant, area, user or backup name can no longer break out of a handler or attribute.
- Security: database errors are logged instead of being returned to the browser; backup times are validated as `HH:MM` lists; `X-XSS-Protection` is set to `0`.
- UI: replaced `transition: all` with named property lists, added a visible keyboard focus ring for every control, tabular figures in tables and KPI values, `overflow-x: clip` on the page, and sentence-case headings, table heads and KPI labels instead of tracked capitals.
- ERP sync now activates any inactive plant that produces or invoices within 14 days unless an admin or the baseline reset switched it off on or after that day, and reports the rest in the sync response and toast.
- Shortened the page and login footers to "made with ❤ by Jarjish".
- Added `scripts/backfill_erp_sync.py` to re-sync past months, and let `sync_erp_data` take an explicit month range.
- ERP daily production now adds `XXRDC_IMPORTSO_DATA_STG` (DD-MM-YYYY dates) to `rdc_batch_trx_headers`, summing both sources per plant and day, because some plants record batches only in the staging table.
- Fixed ERP sync dropping invoiced quantity on days a plant had no production: invoice-only days are now stored with volume 0 and any existing volume is left untouched.
- Made `reconcile_active_plants.py --apply` show its impact, warn about plants that would be deactivated despite recent production, and require typed confirmation (or `--yes`).
- Added ERP organization-master discovery so plants appear before their first production transaction.
- Added an idempotent active-plant reconciliation command that matches Excel tracker names by organization code, establishes the approved active/inactive baseline, and preserves it during later ERP syncs.
- Added new-plant details to ERP sync responses and immediate UI notification while keeping existing statuses and tracker names unchanged.
- Added a one-click `start-all.bat` launcher designed for Windows Task Scheduler, including safe `.env` creation and secret generation.
- Added a lightweight, delayed loading-status message alongside the progress animation.
- Added versioned long-term caching and low-CPU gzip for static and dynamic assets.
- Reduced shared-server footprint with configurable Waitress threads, database pool limits, and selective request logging.
- Added a bounded, invalidated report cache for burst dashboard/report traffic.
- Removed continuous smooth-scroll, background, cursor-tilt, ripple, and count-up animation work.
- Added immediate route/API progress, button busy states, skeleton table loading, and reduced-motion support.
- Added an RDC Daily Volume Tracker favicon and conditional date-picker loading.
- Documented the decision to retain Flask instead of performing a low-value framework rewrite.

## 1.0.0 — 2026-08-28

- Published the Flask application, templates, static assets, configuration template, and API reference.
- Added portable Windows startup and Waitress production-style serving.
- Added repository security exclusions and setup documentation.
