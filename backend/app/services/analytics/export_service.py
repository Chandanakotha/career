"""Analytics Export Service (Stage 14).

Serialises the computed analytics payload to a downloadable CSV, Excel (XLSX) or
PDF. Reuses the libraries already in the project — ``csv`` / ``openpyxl`` (as in
the Stage-11 contact export) and PyMuPDF (``fitz``, as in the Stage-7 ATS PDF) —
so no new dependency is introduced. Pure serialisation: it never queries or
mutates data.
"""

from __future__ import annotations

import csv
import io

FORMATS = ("csv", "xlsx", "pdf")

# (section, metric, value) tuples are the common intermediate form both the
# tabular and PDF exporters render.


def _rows(payload: dict) -> list[tuple[str, str, str]]:
    ats = payload.get("ats", {})
    jobs = payload.get("jobs", {})
    apps = payload.get("applications", {})
    emails = payload.get("emails", {})
    perf = payload.get("performance", {})

    def val(v) -> str:
        return "" if v is None else str(v)

    rows: list[tuple[str, str, str]] = [
        ("ATS", "Current Score", val(ats.get("current_score"))),
        ("ATS", "Highest Score", val(ats.get("highest_score"))),
        ("ATS", "Lowest Score", val(ats.get("lowest_score"))),
        ("ATS", "Average Score", val(ats.get("average_score"))),
        ("ATS", "Score Trend", val(ats.get("score_trend"))),
        ("ATS", "Total Analyses", val(ats.get("total_analyses"))),

        ("JD Match", "Total Analyzed", val(jobs.get("total_analyzed"))),
        ("JD Match", "Highest Match", val(jobs.get("highest_score"))),
        ("JD Match", "Lowest Match", val(jobs.get("lowest_score"))),
        ("JD Match", "Average Match", val(jobs.get("average_score"))),
        ("JD Match", "Recommended Jobs", val(jobs.get("recommended_jobs"))),
        ("JD Match", "Not Recommended Jobs", val(jobs.get("not_recommended_jobs"))),

        ("Applications", "Total", val(apps.get("total"))),
        ("Applications", "Waiting", val(apps.get("waiting"))),
        ("Applications", "Assessments", val(apps.get("assessments"))),
        ("Applications", "Interviews", val(apps.get("interviews"))),
        ("Applications", "Offers", val(apps.get("offers"))),
        ("Applications", "Selected", val(apps.get("selected"))),
        ("Applications", "Rejected", val(apps.get("rejected"))),
        ("Applications", "Withdrawn", val(apps.get("withdrawn"))),
        ("Applications", "Response Rate %", val(apps.get("response_rate"))),
        ("Applications", "Interview Rate %", val(apps.get("interview_rate"))),
        ("Applications", "Offer Rate %", val(apps.get("offer_rate"))),
        ("Applications", "Selection Rate %", val(apps.get("selection_rate"))),

        ("Cold Email", "Total Contacts", val(emails.get("total_contacts"))),
        ("Cold Email", "Emails Sent", val(emails.get("emails_sent"))),
        ("Cold Email", "Emails Failed", val(emails.get("emails_failed"))),
        ("Cold Email", "Pending Emails", val(emails.get("pending_emails"))),
        ("Cold Email", "Retry Count", val(emails.get("retry_count"))),
        ("Cold Email", "Success Rate %", val(emails.get("success_rate"))),
        ("Cold Email", "Failure Rate %", val(emails.get("failure_rate"))),
    ]
    if perf:
        rows.append(("Overall", "Health Score", val(perf.get("health_score"))))
    return rows


class AnalyticsExportService:
    def export(self, payload: dict, fmt: str) -> tuple[bytes, str, str]:
        """Return (bytes, media_type, extension) for the requested format."""
        fmt = fmt if fmt in FORMATS else "csv"
        if fmt == "xlsx":
            return (
                self._to_xlsx(payload),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "xlsx",
            )
        if fmt == "pdf":
            return self._to_pdf(payload), "application/pdf", "pdf"
        return self._to_csv(payload), "text/csv", "csv"

    # ------------------------------------------------------------------
    def _to_csv(self, payload: dict) -> bytes:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["Section", "Metric", "Value"])
        for section, metric, value in _rows(payload):
            writer.writerow([section, metric, value])
        writer.writerow([])
        writer.writerow(["Insights", "", ""])
        for ins in payload.get("insights", []):
            writer.writerow([ins.get("type", ""), ins.get("title", ""), ins.get("message", "")])
        writer.writerow([])
        writer.writerow(["Recommendations", "", ""])
        for rec in payload.get("recommendations", []):
            writer.writerow(["", rec.get("title", ""), rec.get("message", "")])
        return buffer.getvalue().encode("utf-8-sig")

    def _to_xlsx(self, payload: dict) -> bytes:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Analytics"
        ws.append(["Section", "Metric", "Value"])
        for row in _rows(payload):
            ws.append(list(row))

        insights = wb.create_sheet("Insights")
        insights.append(["Type", "Title", "Message"])
        for ins in payload.get("insights", []):
            insights.append([ins.get("type", ""), ins.get("title", ""), ins.get("message", "")])

        recs = wb.create_sheet("Recommendations")
        recs.append(["Title", "Message"])
        for rec in payload.get("recommendations", []):
            recs.append([rec.get("title", ""), rec.get("message", "")])

        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

    def _to_pdf(self, payload: dict) -> bytes:
        import fitz

        ink = (0.11, 0.13, 0.16)
        muted = (0.42, 0.45, 0.50)
        rule = (0.80, 0.82, 0.85)
        page_w, page_h = 595, 842  # A4
        margin = 54
        max_y = page_h - margin

        doc = fitz.open()
        page = doc.new_page(width=page_w, height=page_h)
        y = margin

        def new_page():
            nonlocal page, y
            page = doc.new_page(width=page_w, height=page_h)
            y = margin

        def ensure(space: float):
            if y + space > max_y:
                new_page()

        def text(s: str, size: float, color=ink, gap: float = 4, bold: bool = False):
            nonlocal y
            ensure(size + gap)
            font = "helv" if not bold else "hebo"
            page.insert_text((margin, y), s, fontsize=size, color=color, fontname=font)
            y += size + gap

        def hr():
            nonlocal y
            ensure(10)
            page.draw_line((margin, y), (page_w - margin, y), color=rule, width=0.6)
            y += 10

        text("Career Analytics Report", 20, ink, gap=6, bold=True)
        user = payload.get("user", {})
        if user.get("full_name"):
            text(user["full_name"], 11, muted, gap=2)
        if payload.get("generated_at"):
            text(f"Generated: {payload['generated_at']}", 9, muted, gap=8)
        hr()

        current_section = None
        for section, metric, value in _rows(payload):
            if section != current_section:
                text(section, 13, ink, gap=5, bold=True)
                current_section = section
            text(f"    {metric}: {value or '-'}", 10, muted, gap=3)

        hr()
        text("Insights", 13, ink, gap=5, bold=True)
        for ins in payload.get("insights", []):
            text(f"• {ins.get('title', '')}", 10, ink, gap=2, bold=True)
            for line in _wrap(ins.get("message", ""), 90):
                text(f"    {line}", 9, muted, gap=2)

        hr()
        text("Recommendations", 13, ink, gap=5, bold=True)
        for rec in payload.get("recommendations", []):
            text(f"• {rec.get('title', '')}", 10, ink, gap=2, bold=True)
            for line in _wrap(rec.get("message", ""), 90):
                text(f"    {line}", 9, muted, gap=2)

        return doc.tobytes()


def _wrap(text: str, width: int) -> list[str]:
    import textwrap
    return textwrap.wrap(text or "", width=width) or [""]
