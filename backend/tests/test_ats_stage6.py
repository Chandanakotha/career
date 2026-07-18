"""Stage 6 verification — resume parsing & ATS compatibility checks.

Runnable without a database or the HTTP stack: it builds real PDF/DOCX fixtures
in memory, runs the parser + validation services directly, and asserts the
resulting compatibility report. Run with the project venv:

    ./venv/bin/python tests/test_ats_stage6.py
"""

from __future__ import annotations

import io
import os
import sys

# Make ``app`` importable when run as a plain script.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fitz  # noqa: E402
import docx  # noqa: E402

from app.utils.resume_parser import parse_resume, ResumeParseError  # noqa: E402
from app.services.ats_validation_service import ATSValidationService  # noqa: E402


# ---------------------------------------------------------------------------
# Tiny test helpers (no pytest dependency)
# ---------------------------------------------------------------------------

_passed = 0
_failed = 0


def check(cond: bool, label: str) -> None:
    global _passed, _failed
    if cond:
        _passed += 1
        print(f"  \033[32m✓\033[0m {label}")
    else:
        _failed += 1
        print(f"  \033[31m✗ {label}\033[0m")


class FakeResume:
    """Stand-in for the SQLAlchemy Resume model (validation only reads attrs)."""

    def __init__(self, file_type, file_name="resume", file_size=12345, id=1, name="My Resume"):
        self.id = id
        self.resume_name = name
        self.file_name = file_name
        self.file_size = file_size
        self.file_type = file_type


def status_of(report, check_id):
    for c in report["checks"]:
        if c["id"] == check_id:
            return c["status"]
    return None


def get_check(report, check_id):
    for c in report["checks"]:
        if c["id"] == check_id:
            return c
    return None


# ---------------------------------------------------------------------------
# Fixture builders
# ---------------------------------------------------------------------------

def build_good_pdf() -> bytes:
    """Single-column, all key sections, complete contact info, 11pt body."""
    doc = fitz.open()
    page = doc.new_page()
    lines = [
        ("Jane Alexander Smith", 18),
        ("Email: jane.smith@example.com  |  Phone: +1 (415) 555-0198", 11),
        ("linkedin.com/in/janesmith  |  github.com/janesmith  |  janesmith.dev", 11),
        ("", 11),
        ("PROFESSIONAL SUMMARY", 13),
        ("Senior software engineer with 8 years building scalable web platforms.", 11),
        ("", 11),
        ("EXPERIENCE", 13),
        ("• Led a team of 6 engineers delivering a payments platform.", 11),
        ("• Reduced API latency by 40% through caching and query tuning.", 11),
        ("Acme Corp — Jan 2020 to Mar 2024", 11),
        ("", 11),
        ("EDUCATION", 13),
        ("B.S. Computer Science, State University — Aug 2012 to May 2016", 11),
        ("", 11),
        ("SKILLS", 13),
        ("Python, JavaScript, React, FastAPI, PostgreSQL, Docker, AWS", 11),
        ("", 11),
        ("PROJECTS", 13),
        ("• Open-source resume parser with 2k GitHub stars.", 11),
    ]
    y = 60
    for text, size in lines:
        if text:
            page.insert_text((60, y), text, fontsize=size)
        y += size + 8
    return doc.tobytes()


def build_two_column_pdf() -> bytes:
    """Two visually distinct columns + a tiny font line."""
    doc = fitz.open()
    page = doc.new_page()
    # Left column
    left = ["EXPERIENCE", "Engineer at Acme", "Built things", "Shipped features",
            "SKILLS", "Python, React"]
    # Right column
    right = ["EDUCATION", "B.S. CS 2016", "State University", "GPA 3.8",
             "CONTACT", "a@b.com"]
    y = 100
    for l, r in zip(left, right):
        page.insert_text((60, y), l, fontsize=11)
        page.insert_text((330, y), r, fontsize=11)
        y += 26
    # A very small font line
    page.insert_text((60, y + 20), "Tiny disclaimer text rendered at six points here", fontsize=6)
    return doc.tobytes()


def build_image_only_pdf() -> bytes:
    """A PDF whose only content is an embedded image (no extractable text)."""
    doc = fitz.open()
    page = doc.new_page()
    # Build a small pixmap and drop it on the page — no text at all.
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 200, 100))
    pix.set_rect(pix.irect, (200, 200, 255))
    page.insert_image(fitz.Rect(50, 50, 250, 150), pixmap=pix)
    return doc.tobytes()


def build_good_docx() -> bytes:
    doc = docx.Document()
    doc.add_paragraph("Robert Chen")
    doc.add_paragraph("robert.chen@example.com | (212) 555-0143")
    doc.add_paragraph("linkedin.com/in/robertchen | github.com/robertchen")
    doc.add_heading("Professional Summary", level=1)
    doc.add_paragraph("Backend engineer focused on distributed systems.")
    doc.add_heading("Experience", level=1)
    doc.add_paragraph("Built microservices at scale.", style="List Bullet")
    doc.add_paragraph("Improved reliability to 99.99%.", style="List Bullet")
    doc.add_paragraph("TechCorp — Jun 2019 to Feb 2024")
    doc.add_heading("Education", level=1)
    doc.add_paragraph("M.S. Computer Science — Sep 2017 to May 2019")
    doc.add_heading("Skills", level=1)
    doc.add_paragraph("Go, Python, Kubernetes, gRPC, Postgres")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def build_docx_with_table_and_missing_sections() -> bytes:
    doc = docx.Document()
    doc.add_paragraph("Maria Garcia")
    doc.add_paragraph("maria@example.com")
    doc.add_heading("Experience", level=1)
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Company"
    table.cell(0, 1).text = "Role"
    table.cell(1, 0).text = "Acme"
    table.cell(1, 1).text = "Engineer, Jan 2021 - 03/2023"  # mixed date formats
    # No Education, no Skills sections -> should be FAILED (essential)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

validator = ATSValidationService()


def test_good_pdf():
    print("\n[Good PDF resume]")
    parsed = parse_resume(build_good_pdf(), "pdf")
    report = validator.validate(FakeResume("pdf"), parsed)

    check(parsed.email == "jane.smith@example.com", f"email extracted ({parsed.email})")
    check(parsed.phone is not None, f"phone extracted ({parsed.phone})")
    check(parsed.linkedin and "linkedin.com" in parsed.linkedin, f"linkedin extracted ({parsed.linkedin})")
    check(parsed.github and "github.com" in parsed.github, f"github extracted ({parsed.github})")
    check(parsed.portfolio and "janesmith.dev" in parsed.portfolio, f"portfolio extracted ({parsed.portfolio})")
    check(parsed.name == "Jane Alexander Smith", f"name extracted ({parsed.name})")

    found = set(parsed.section_headings)
    for sec in ("Professional Summary", "Experience", "Education", "Skills", "Projects"):
        check(sec in found, f"section detected: {sec}")

    check(parsed.extraction_ok, "text extraction ok")
    check(not parsed.is_image_only, "not image-only")
    check(status_of(report, "contact_email") == "passed", "email check passed")
    check(status_of(report, "text_extractable") == "passed", "text extraction check passed")
    check(status_of(report, "layout_columns") == "passed", "single-column check passed")
    check(report["summary"]["failed"] == 0, f"no failed checks (failed={report['summary']['failed']})")
    check(report["summary"]["total"] == len(report["checks"]), "summary total matches checks")
    # No score leaked anywhere
    check("score" not in report and "ats_score" not in report, "no score field in report")


def test_two_column_pdf():
    print("\n[Two-column PDF with tiny font]")
    parsed = parse_resume(build_two_column_pdf(), "pdf")
    report = validator.validate(FakeResume("pdf"), parsed)
    check(parsed.max_columns >= 2, f"multi-column detected (cols={parsed.max_columns})")
    check(status_of(report, "layout_columns") == "warning", "column check warns")
    col = get_check(report, "layout_columns")
    check(bool(col["issue"] and col["reason"] and col["fix"]), "column warning has issue/reason/fix")
    check(min(parsed.fonts.meaningful_sizes() or [11]) < 8 or status_of(report, "layout_fonts") in ("warning", "information"),
          "small font surfaced or font info reported")


def test_image_only_pdf():
    print("\n[Image-only PDF]")
    parsed = parse_resume(build_image_only_pdf(), "pdf")
    report = validator.validate(FakeResume("pdf"), parsed)
    check(parsed.image_count > 0, f"image detected (count={parsed.image_count})")
    check(parsed.is_image_only, "flagged image-only")
    check(status_of(report, "text_image_only") == "failed", "image-only check failed")
    check(status_of(report, "text_extractable") == "failed", "text extraction check failed")


def test_good_docx():
    print("\n[Good DOCX resume]")
    parsed = parse_resume(build_good_docx(), "docx")
    report = validator.validate(FakeResume("docx"), parsed)
    check(parsed.email == "robert.chen@example.com", f"email extracted ({parsed.email})")
    check(parsed.phone is not None, f"phone extracted ({parsed.phone})")
    check(parsed.linkedin is not None, f"linkedin extracted ({parsed.linkedin})")
    check(len(parsed.bullets) >= 2, f"bullets extracted ({len(parsed.bullets)})")
    found = set(parsed.section_headings)
    for sec in ("Professional Summary", "Experience", "Education", "Skills"):
        check(sec in found, f"section detected: {sec}")
    check(status_of(report, "contact_email") == "passed", "email check passed")
    check(report["summary"]["failed"] == 0, f"no failed checks (failed={report['summary']['failed']})")


def test_docx_table_and_missing_sections():
    print("\n[DOCX with table + missing essential sections + mixed dates]")
    parsed = parse_resume(build_docx_with_table_and_missing_sections(), "docx")
    report = validator.validate(FakeResume("docx"), parsed)
    check(parsed.table_count >= 1, f"table detected (count={parsed.table_count})")
    check(status_of(report, "layout_tables") == "warning", "table check warns")
    check(status_of(report, "section_education") == "failed", "missing Education -> failed")
    check(status_of(report, "section_skills") == "failed", "missing Skills -> failed")
    check(status_of(report, "content_dates") == "warning", "mixed date formats -> warning")


def test_error_handling():
    print("\n[Error handling]")
    # Empty file
    try:
        parse_resume(b"", "pdf")
        check(False, "empty file raises")
    except ResumeParseError as e:
        check(e.kind == "empty", f"empty file raises ({e.kind})")

    # Corrupted PDF
    try:
        parse_resume(b"%PDF-not-really-a-pdf", "pdf")
        check(False, "corrupted PDF raises")
    except ResumeParseError as e:
        check(e.kind == "corrupted", f"corrupted PDF raises ({e.kind})")

    # Corrupted / non-docx
    try:
        parse_resume(b"not a docx at all", "docx")
        check(False, "corrupted DOCX raises")
    except ResumeParseError as e:
        check(e.kind in ("corrupted", "encrypted"), f"corrupted DOCX raises ({e.kind})")

    # Unsupported type
    try:
        parse_resume(b"hello", "txt")
        check(False, "unsupported type raises")
    except ResumeParseError as e:
        check(e.kind == "unsupported", f"unsupported type raises ({e.kind})")


def test_categories_and_shape():
    print("\n[Report shape & four categories]")
    parsed = parse_resume(build_good_pdf(), "pdf")
    report = validator.validate(FakeResume("pdf"), parsed)
    valid_statuses = {"passed", "warning", "failed", "information"}
    check(all(c["status"] in valid_statuses for c in report["checks"]),
          "every check has a valid category")
    check(all({"id", "group", "title", "status", "detail"} <= set(c) for c in report["checks"]),
          "every check has the required keys")
    non_passing = [c for c in report["checks"] if c["status"] in ("warning", "failed")]
    check(all(c["issue"] and c["reason"] and c["fix"] for c in non_passing),
          "every warning/failed check has issue + reason + fix")
    check(len(report["group_order"]) == 6, "six display groups defined")


if __name__ == "__main__":
    test_good_pdf()
    test_two_column_pdf()
    test_image_only_pdf()
    test_good_docx()
    test_docx_table_and_missing_sections()
    test_error_handling()
    test_categories_and_shape()

    print(f"\n{'='*50}")
    print(f"  Passed: {_passed}   Failed: {_failed}")
    print(f"{'='*50}")
    sys.exit(1 if _failed else 0)
