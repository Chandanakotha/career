"""Render a scored ATS report to a downloadable PDF using PyMuPDF (fitz).

Reuses the PDF library already in the project — no extra dependency. Produces a
clean, single-column, text-based document (title, score, summary, category
breakdown, critical issues, recommendations, strengths) that is itself
ATS-readable.
"""

from __future__ import annotations

import textwrap

import fitz

# Theme-ish colours (RGB 0-1) matching the frontend score colours.
_COLOR = {
    "green": (0.13, 0.70, 0.36),
    "light-green": (0.40, 0.73, 0.22),
    "yellow": (0.85, 0.65, 0.13),
    "orange": (0.90, 0.49, 0.13),
    "red": (0.86, 0.20, 0.20),
}
_INK = (0.11, 0.13, 0.16)
_MUTED = (0.42, 0.45, 0.50)
_RULE = (0.80, 0.82, 0.85)

_PAGE_W, _PAGE_H = 595, 842  # A4 in points
_MARGIN = 54
_MAX_Y = _PAGE_H - _MARGIN


class _Canvas:
    """A tiny text cursor with automatic wrapping and page breaks."""

    def __init__(self) -> None:
        self.doc = fitz.open()
        self._new_page()

    def _new_page(self) -> None:
        self.page = self.doc.new_page(width=_PAGE_W, height=_PAGE_H)
        self.y = _MARGIN

    def _ensure(self, needed: float) -> None:
        if self.y + needed > _MAX_Y:
            self._new_page()

    def text(self, s: str, size: float = 10, color=_INK, bold: bool = False,
             indent: float = 0, wrap: int = 95, gap: float = 3) -> None:
        font = "helv" if not bold else "hebo"
        # Wrap by character count (approximate but reliable for a report).
        width = max(20, int(wrap * (10 / size)))
        lines = []
        for para in str(s).split("\n"):
            lines.extend(textwrap.wrap(para, width=width) or [""])
        for line in lines:
            self._ensure(size + gap)
            self.page.insert_text(
                (_MARGIN + indent, self.y + size), line, fontsize=size,
                fontname=font, color=color,
            )
            self.y += size + gap

    def spacer(self, h: float = 8) -> None:
        self.y += h

    def rule(self) -> None:
        self._ensure(10)
        self.page.draw_line(
            fitz.Point(_MARGIN, self.y), fitz.Point(_PAGE_W - _MARGIN, self.y),
            color=_RULE, width=0.7,
        )
        self.y += 8

    def heading(self, s: str) -> None:
        self.spacer(6)
        self.text(s, size=12, bold=True, color=_INK, gap=4)
        self.rule()

    def bytes(self) -> bytes:
        return self.doc.tobytes()


def build_report_pdf(report: dict) -> bytes:
    c = _Canvas()
    color = _COLOR.get(report.get("grade_color"), _INK)

    # Title
    c.text("ATS Compatibility Report", size=18, bold=True)
    c.text(report.get("resume_name") or report.get("file_name") or "Resume",
           size=11, color=_MUTED)
    if report.get("generated_at"):
        c.text(f"Generated: {report['generated_at']}", size=9, color=_MUTED)
    c.spacer(6)
    c.rule()

    # Score
    c.text(f"Overall ATS Score: {report.get('score', 0)}/100", size=15, bold=True, color=color)
    c.text(f"{report.get('grade', '')} — {report.get('interpretation', '')}",
           size=11, color=color)

    # Summary
    summary = report.get("summary") or {}
    c.text(
        f"Passed: {summary.get('passed', 0)}    "
        f"Warnings: {summary.get('warning', 0)}    "
        f"Critical/Failed: {summary.get('failed', 0)}    "
        f"Info: {summary.get('information', 0)}",
        size=10, color=_MUTED,
    )

    # Score breakdown
    breakdown = report.get("breakdown") or []
    if breakdown:
        c.heading("Score Breakdown")
        for b in breakdown:
            c.text(
                f"{b['category']}:  {b['earned']}/{b['weight']}  ({b['percentage']}%)",
                size=10,
            )

    # Critical issues
    critical = report.get("critical_issues") or []
    if critical:
        c.heading("Critical Issues")
        for item in critical:
            c.text(f"[!] {item.get('title', '')}", size=10, bold=True, color=_COLOR["red"])
            if item.get("issue"):
                c.text(f"Issue: {item['issue']}", size=9, indent=12, color=_INK)
            if item.get("fix"):
                c.text(f"Fix: {item['fix']}", size=9, indent=12, color=_MUTED)
            c.spacer(2)

    # Recommendations
    recs = report.get("recommendations") or []
    if recs:
        c.heading("Recommendations")
        for r in recs:
            marker = "X" if r.get("severity") == "failed" else "!"
            c.text(f"[{marker}] {r.get('title', '')}", size=10, bold=True)
            if r.get("issue"):
                c.text(f"Issue: {r['issue']}", size=9, indent=12)
            if r.get("reason"):
                c.text(f"Reason: {r['reason']}", size=9, indent=12, color=_MUTED)
            if r.get("fix"):
                c.text(f"Fix: {r['fix']}", size=9, indent=12, color=_MUTED)
            c.spacer(2)

    # Strengths
    strengths = report.get("strengths") or []
    if strengths:
        c.heading("Strengths")
        for s in strengths:
            c.text(f"[OK] {s.get('title', '')} — {s.get('detail', '')}",
                   size=9, color=_INK)

    return c.bytes()
