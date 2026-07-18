"""ATS Validation Service (Stage 6).

Turns a :class:`~app.utils.resume_parser.ParsedResume` into a structured list of
ATS compatibility checks. Every check is placed into exactly one of four UI
categories — ``passed`` / ``warning`` / ``failed`` / ``information`` — and every
non-passing check carries an ``issue``, ``reason`` and short ``fix`` so the
frontend can render actionable recommendations.

**This service does not compute a score.** It only reports findings. Scoring and
JD matching arrive in Stage 7 and can consume this same output unchanged.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Optional

from app.models.resume import Resume
from app.utils.resume_parser import (
    BULLET_GLYPHS,
    DATE_PATTERNS,
    SECTION_ALIASES,
    ParsedResume,
)

# Status categories (the four UI buckets).
PASSED = "passed"
WARNING = "warning"
FAILED = "failed"
INFO = "information"

# Display groups (used to lay the report out into sections).
G_FILE = "File & Format"
G_EXTRACTION = "Text Extraction"
G_CONTACT = "Contact Information"
G_SECTIONS = "Sections"
G_FORMATTING = "Formatting & Layout"
G_CONTENT = "Content Quality"

GROUP_ORDER = [G_FILE, G_EXTRACTION, G_CONTACT, G_SECTIONS, G_FORMATTING, G_CONTENT]

# Sections a strong resume is expected to have; the rest are recommended/optional.
ESSENTIAL_SECTIONS = {"Experience", "Education", "Skills"}

# Thresholds (kept together so they are easy to tune).
MAX_TABLES_OK = 0          # any table is worth a warning for strict ATS parsers
EXCESSIVE_ICON_COUNT = 4
MIN_FONT_PT = 8.0
MAX_BODY_FONT_PT = 16.0
DENSE_WORDS_PER_PAGE = 900
SPARSE_WORDS_PER_PAGE = 180
MAX_SPECIAL_CHARS = 0


def _check(
    id: str,
    group: str,
    title: str,
    status: str,
    detail: str,
    issue: Optional[str] = None,
    reason: Optional[str] = None,
    fix: Optional[str] = None,
) -> dict:
    """Build a single check record. ``issue``/``reason``/``fix`` are only meaningful
    for warning/failed items but are always present (nullable) for a stable shape."""
    return {
        "id": id,
        "group": group,
        "title": title,
        "status": status,
        "detail": detail,
        "issue": issue,
        "reason": reason,
        "fix": fix,
    }


class ATSValidationService:
    """Runs every ATS compatibility check against a parsed resume."""

    def validate(self, resume: Resume, parsed: ParsedResume) -> dict:
        """Return the full structured report (no score)."""
        checks: list[dict] = []
        checks += self._file_and_metadata(resume, parsed)
        checks += self._text_extraction(parsed)
        checks += self._contact_information(parsed)
        checks += self._sections(parsed)
        checks += self._formatting(parsed)
        checks += self._content_quality(parsed)

        summary = Counter(c["status"] for c in checks)
        return {
            "resume_id": resume.id,
            "resume_name": resume.resume_name,
            "file_name": resume.file_name,
            "file_type": resume.file_type,
            "summary": {
                "passed": summary.get(PASSED, 0),
                "warning": summary.get(WARNING, 0),
                "failed": summary.get(FAILED, 0),
                "information": summary.get(INFO, 0),
                "total": len(checks),
            },
            "extracted": {
                "name": parsed.name,
                "email": parsed.email,
                "phone": parsed.phone,
                "linkedin": parsed.linkedin,
                "github": parsed.github,
                "portfolio": parsed.portfolio,
                "sections_found": sorted(set(parsed.section_headings)),
                "sections_missing": [
                    s for s in SECTION_ALIASES if s not in set(parsed.section_headings)
                ],
                "word_count": parsed.word_count,
                "page_count": parsed.page_count,
            },
            "group_order": GROUP_ORDER,
            "checks": checks,
        }

    # ------------------------------------------------------------------
    # File format + metadata
    # ------------------------------------------------------------------
    def _file_and_metadata(self, resume: Resume, parsed: ParsedResume) -> list[dict]:
        out: list[dict] = []
        fmt = resume.file_type.upper()
        out.append(_check(
            "file_format", G_FILE, "File format",
            PASSED, f"{fmt} is an ATS-friendly file format.",
        ))
        # Informational metadata items.
        out.append(_check(
            "meta_file_name", G_FILE, "File name", INFO, resume.file_name,
        ))
        out.append(_check(
            "meta_file_size", G_FILE, "File size", INFO, _human_size(resume.file_size),
        ))
        pages = parsed.page_count or "Unknown"
        out.append(_check(
            "meta_pages", G_FILE, "Number of pages", INFO, str(pages),
        ))
        modified = parsed.last_modified.strftime("%Y-%m-%d") if parsed.last_modified else "Not available"
        out.append(_check(
            "meta_modified", G_FILE, "Last modified", INFO, modified,
        ))
        return out

    # ------------------------------------------------------------------
    # Text extraction health
    # ------------------------------------------------------------------
    def _text_extraction(self, parsed: ParsedResume) -> list[dict]:
        out: list[dict] = []

        if parsed.is_encrypted:
            out.append(_check(
                "text_encrypted", G_EXTRACTION, "File is not encrypted",
                FAILED, "The resume is password-protected.",
                issue="The resume file is encrypted / password-protected.",
                reason="ATS software cannot open protected files, so your resume will be skipped.",
                fix="Remove the password and re-upload an unlocked PDF or DOCX.",
            ))
            return out  # nothing else is reliable once encrypted

        if parsed.is_image_only:
            out.append(_check(
                "text_image_only", G_EXTRACTION, "Resume is not image-only",
                FAILED, "No selectable text could be extracted.",
                issue="The resume appears to be a scanned image or image-only file.",
                reason="ATS cannot read text inside images, so none of your content would be parsed.",
                fix="Export the resume as a text-based PDF/DOCX (avoid scanning or 'Save as image').",
            ))
        else:
            out.append(_check(
                "text_image_only", G_EXTRACTION, "Resume is not image-only",
                PASSED, "Selectable text detected (not an image-only file).",
            ))

        if parsed.extraction_ok:
            out.append(_check(
                "text_extractable", G_EXTRACTION, "Text extraction",
                PASSED, f"Extracted {parsed.word_count} words of readable text.",
            ))
        else:
            out.append(_check(
                "text_extractable", G_EXTRACTION, "Text extraction",
                FAILED, "Very little readable text could be extracted.",
                issue="Almost no machine-readable text was found in the resume.",
                reason="If ATS can't extract your text, your application can't be searched or ranked.",
                fix="Use a standard text-based template and avoid embedding text inside graphics.",
            ))

        # Encoding
        if parsed.encoding_issue:
            out.append(_check(
                "text_encoding", G_EXTRACTION, "Text encoding",
                WARNING, "Some characters did not decode cleanly.",
                issue="The extracted text contains replacement or control characters.",
                reason="Broken encoding can corrupt words when an ATS parses your resume.",
                fix="Re-save the file using a standard font and UTF-8 encoding.",
            ))
        else:
            out.append(_check(
                "text_encoding", G_EXTRACTION, "Text encoding",
                PASSED, "Extracted text is cleanly encoded and readable.",
            ))

        # Special characters
        if len(parsed.special_chars) > MAX_SPECIAL_CHARS:
            sample = " ".join(parsed.special_chars[:8])
            out.append(_check(
                "special_characters", G_EXTRACTION, "Special characters",
                WARNING, f"Unusual characters detected: {sample}",
                issue="The resume uses unusual Unicode symbols or characters.",
                reason="Some ATS parsers mis-read uncommon symbols, garbling nearby text.",
                fix="Replace decorative symbols with plain text equivalents.",
            ))
        else:
            out.append(_check(
                "special_characters", G_EXTRACTION, "Special characters",
                PASSED, "No problematic special characters found.",
            ))
        return out

    # ------------------------------------------------------------------
    # Contact information
    # ------------------------------------------------------------------
    def _contact_information(self, parsed: ParsedResume) -> list[dict]:
        out: list[dict] = []

        if parsed.name:
            out.append(_check("contact_name", G_CONTACT, "Name", PASSED, f"Name found: {parsed.name}"))
        else:
            out.append(_check(
                "contact_name", G_CONTACT, "Name",
                WARNING, "A candidate name could not be confidently detected.",
                issue="No clear name line was found near the top of the resume.",
                reason="ATS uses the name to create your candidate profile.",
                fix="Put your full name on its own line at the very top of the resume.",
            ))

        if parsed.email:
            out.append(_check("contact_email", G_CONTACT, "Email", PASSED, f"Email found: {parsed.email}"))
        else:
            out.append(_check(
                "contact_email", G_CONTACT, "Email",
                FAILED, "No email address was found.",
                issue="A contact email address is missing.",
                reason="Recruiters and ATS rely on email as the primary way to reach you.",
                fix="Add a professional email address to your contact header.",
            ))

        if parsed.phone:
            out.append(_check("contact_phone", G_CONTACT, "Phone number", PASSED, f"Phone found: {parsed.phone}"))
        else:
            out.append(_check(
                "contact_phone", G_CONTACT, "Phone number",
                WARNING, "No phone number was found.",
                issue="A phone number is missing.",
                reason="Many recruiters filter or contact candidates by phone.",
                fix="Add a reachable phone number to your contact details.",
            ))

        # Optional links — missing LinkedIn/GitHub is a soft warning; portfolio is info.
        out.append(self._link_check(
            "contact_linkedin", "LinkedIn", parsed.linkedin, WARNING,
            "A LinkedIn profile strengthens your application and is easy to add.",
            "Add your LinkedIn profile URL to the contact section.",
        ))
        out.append(self._link_check(
            "contact_github", "GitHub", parsed.github, WARNING,
            "A GitHub profile lets recruiters review your work directly.",
            "Add your GitHub profile URL if you have relevant public projects.",
        ))
        out.append(self._link_check(
            "contact_portfolio", "Portfolio website", parsed.portfolio, INFO,
            "A portfolio site can showcase work that doesn't fit on the page.",
            "Optionally add a portfolio or personal website URL.",
        ))

        # Hyperlink formatting (format only — never checks availability).
        out += self._hyperlink_formatting(parsed)
        return out

    def _link_check(self, id: str, label: str, value: Optional[str], missing_status: str,
                    reason: str, fix: str) -> dict:
        if value:
            return _check(id, G_CONTACT, label, PASSED, f"{label} found: {value}")
        return _check(
            id, G_CONTACT, label, missing_status, f"{label} not found.",
            issue=f"{label} is missing." if missing_status != INFO else None,
            reason=reason if missing_status != INFO else reason,
            fix=fix,
        )

    def _hyperlink_formatting(self, parsed: ParsedResume) -> list[dict]:
        malformed: list[str] = []
        for label, value in (("LinkedIn", parsed.linkedin), ("GitHub", parsed.github),
                             ("Portfolio", parsed.portfolio)):
            if value and not _looks_like_url(value):
                malformed.append(label)
        if malformed:
            return [_check(
                "hyperlink_format", G_CONTACT, "Hyperlink formatting",
                WARNING, f"Poorly formatted link(s): {', '.join(malformed)}",
                issue="One or more profile links are not written as full URLs.",
                reason="ATS may not recognise a link that isn't a complete, valid URL.",
                fix="Write links in full form, e.g. https://linkedin.com/in/your-name.",
            )]
        if parsed.linkedin or parsed.github or parsed.portfolio:
            return [_check(
                "hyperlink_format", G_CONTACT, "Hyperlink formatting",
                PASSED, "Profile links are well-formatted URLs.",
            )]
        return []

    # ------------------------------------------------------------------
    # Sections
    # ------------------------------------------------------------------
    def _sections(self, parsed: ParsedResume) -> list[dict]:
        out: list[dict] = []
        found = set(parsed.section_headings)

        for section in SECTION_ALIASES:
            if section in found:
                out.append(_check(
                    f"section_{section.lower().replace(' ', '_')}", G_SECTIONS, section,
                    PASSED, f"{section} section detected.",
                ))
            else:
                essential = section in ESSENTIAL_SECTIONS
                out.append(_check(
                    f"section_{section.lower().replace(' ', '_')}", G_SECTIONS, section,
                    FAILED if essential else WARNING, f"{section} section is missing.",
                    issue=f"No {section} section was detected.",
                    reason=(
                        f"{section} is a core section recruiters and ATS look for."
                        if essential
                        else f"A {section} section helps ATS categorise your background."
                    ),
                    fix=f"Add a clearly titled '{section}' section.",
                ))

        # Duplicate sections
        dupes = [s for s, n in Counter(parsed.section_headings).items() if n > 1]
        if dupes:
            out.append(_check(
                "sections_duplicate", G_SECTIONS, "Duplicate sections",
                WARNING, f"Repeated section headings: {', '.join(dupes)}",
                issue="The same section heading appears more than once.",
                reason="Duplicate headings confuse ATS about where a section starts and ends.",
                fix="Merge repeated sections under a single heading.",
            ))
        else:
            out.append(_check(
                "sections_duplicate", G_SECTIONS, "Duplicate sections",
                PASSED, "No duplicate section headings found.",
            ))

        # Empty sections
        empty = [s for s, content in parsed.sections.items() if not any(c.strip() for c in content)]
        if empty:
            out.append(_check(
                "sections_empty", G_SECTIONS, "Empty sections",
                WARNING, f"Headings with no content: {', '.join(empty)}",
                issue="One or more section headings have no meaningful content beneath them.",
                reason="Empty sections look unfinished and add no keywords for ATS matching.",
                fix="Fill in each section or remove the empty heading.",
            ))
        else:
            out.append(_check(
                "sections_empty", G_SECTIONS, "Empty sections",
                PASSED, "All detected sections contain content.",
            ))

        # Unusual headings
        if parsed.unusual_headings:
            sample = ", ".join(parsed.unusual_headings[:5])
            out.append(_check(
                "headings_unusual", G_SECTIONS, "Recognisable headings",
                WARNING, f"Non-standard headings detected: {sample}",
                issue="Some section titles don't match common resume conventions.",
                reason="ATS maps content using standard headings; creative titles may be ignored.",
                fix="Use conventional titles like 'Experience', 'Education', 'Skills'.",
            ))
        else:
            out.append(_check(
                "headings_unusual", G_SECTIONS, "Recognisable headings",
                PASSED, "Section headings use recognisable, standard titles.",
            ))
        return out

    # ------------------------------------------------------------------
    # Formatting & layout
    # ------------------------------------------------------------------
    def _formatting(self, parsed: ParsedResume) -> list[dict]:
        out: list[dict] = []

        # Columns
        if parsed.max_columns >= 2:
            out.append(_check(
                "layout_columns", G_FORMATTING, "Column layout",
                WARNING, f"Multi-column layout detected ({parsed.max_columns} columns).",
                issue="The resume uses a multi-column layout.",
                reason="Some ATS read left-to-right across columns, scrambling your content.",
                fix="Use a single-column layout for maximum ATS compatibility.",
            ))
        else:
            out.append(_check(
                "layout_columns", G_FORMATTING, "Column layout",
                PASSED, "Single-column layout detected.",
            ))

        # Tables
        if parsed.table_count > MAX_TABLES_OK:
            out.append(_check(
                "layout_tables", G_FORMATTING, "Tables",
                WARNING, f"{parsed.table_count} table(s) detected.",
                issue="The resume relies on tables to arrange content.",
                reason="Many ATS flatten or drop table cells, losing structure and text.",
                fix="Replace tables with plain text and simple bullet lists.",
            ))
        else:
            out.append(_check(
                "layout_tables", G_FORMATTING, "Tables",
                PASSED, "No tables detected.",
            ))

        # Images
        if parsed.image_count > 0 and not parsed.is_image_only:
            out.append(_check(
                "layout_images", G_FORMATTING, "Images & graphics",
                WARNING, f"{parsed.image_count} embedded image(s) detected.",
                issue="The resume contains embedded images or graphics.",
                reason="ATS ignores images, so any text or info inside them is lost.",
                fix="Keep important information as real text, not inside images.",
            ))
        elif not parsed.is_image_only:
            out.append(_check(
                "layout_images", G_FORMATTING, "Images & graphics",
                PASSED, "No embedded images detected.",
            ))

        # Icons
        icon_signal = parsed.icon_glyph_count + parsed.small_image_count
        if icon_signal >= EXCESSIVE_ICON_COUNT:
            out.append(_check(
                "layout_icons", G_FORMATTING, "Icons",
                WARNING, f"Heavy icon usage detected ({icon_signal} icon-like elements).",
                issue="The resume uses many icons, possibly in place of text labels.",
                reason="Icon glyphs are invisible to ATS; labels shown only as icons are lost.",
                fix="Pair every icon with a plain-text label (e.g. 'Email: ...').",
            ))
        else:
            out.append(_check(
                "layout_icons", G_FORMATTING, "Icons",
                PASSED, "Icon usage is minimal or absent.",
            ))

        # Fonts
        out.append(self._font_check(parsed))

        # White space / density
        out.append(self._whitespace_check(parsed))

        # Headers & footers
        hf = self._header_footer_check(parsed)
        if hf:
            out.append(hf)

        # Bullet formatting consistency
        out.append(self._bullet_check(parsed))
        return out

    def _font_check(self, parsed: ParsedResume) -> dict:
        body = parsed.fonts.body_size
        meaningful = parsed.fonts.meaningful_sizes()
        if body is None or not meaningful:
            return _check(
                "layout_fonts", G_FORMATTING, "Font sizes",
                INFO, "Font size information was not available for this file.",
            )
        smallest = min(meaningful)
        largest = max(meaningful)
        if smallest < MIN_FONT_PT:
            return _check(
                "layout_fonts", G_FORMATTING, "Font sizes",
                WARNING, f"Very small text detected (~{smallest:g}pt).",
                issue="Part of the resume uses a very small font size.",
                reason="Tiny text is hard to read and can be dropped by some parsers.",
                fix="Keep body text at 10–12pt and headings slightly larger.",
            )
        if body > MAX_BODY_FONT_PT or largest > 26:
            return _check(
                "layout_fonts", G_FORMATTING, "Font sizes",
                WARNING, f"Unusually large text detected (body ~{body:g}pt).",
                issue="The resume uses unusually large fonts throughout.",
                reason="Oversized text wastes space and can signal formatting problems.",
                fix="Use 10–12pt body text and reserve larger sizes for headings.",
            )
        return _check(
            "layout_fonts", G_FORMATTING, "Font sizes",
            PASSED, f"Body font size (~{body:g}pt) is within the readable range.",
        )

    def _whitespace_check(self, parsed: ParsedResume) -> dict:
        pages = parsed.page_count
        words = parsed.word_count
        if pages and words:
            wpp = words / pages
            if wpp > DENSE_WORDS_PER_PAGE:
                return _check(
                    "layout_whitespace", G_FORMATTING, "White space",
                    WARNING, f"Very dense layout (~{int(wpp)} words/page).",
                    issue="The resume is text-dense with little white space.",
                    reason="Cramped layouts are hard to scan and can hurt readability.",
                    fix="Add spacing between sections and trim less-relevant detail.",
                )
            if wpp < SPARSE_WORDS_PER_PAGE:
                return _check(
                    "layout_whitespace", G_FORMATTING, "White space",
                    WARNING, f"Excessive white space (~{int(wpp)} words/page).",
                    issue="The resume has a lot of empty space relative to content.",
                    reason="Large empty areas can make a resume look thin or unfinished.",
                    fix="Tighten spacing or add relevant detail to balance the page.",
                )
        return _check(
            "layout_whitespace", G_FORMATTING, "White space",
            PASSED, "White space and content density look balanced.",
        )

    def _header_footer_check(self, parsed: ParsedResume) -> Optional[dict]:
        hf = parsed.header_footer_text or ""
        # Only reliable for DOCX header/footer parts or multi-page PDFs with a
        # running header — avoids false positives on a single-page PDF's top band.
        reliable = parsed.file_type == "docx" or (parsed.file_type == "pdf" and parsed.page_count >= 2)
        if not reliable or not hf.strip():
            return None
        from app.utils.resume_parser import EMAIL_RE, PHONE_RE

        has_contact = bool(EMAIL_RE.search(hf) or PHONE_RE.search(hf))
        if has_contact:
            return _check(
                "layout_header_footer", G_FORMATTING, "Headers & footers",
                WARNING, "Contact details appear inside a header or footer.",
                issue="Important contact information is placed in a header or footer.",
                reason="Several ATS ignore header/footer regions entirely, losing that info.",
                fix="Move your name, email and phone into the main body of the resume.",
            )
        return _check(
            "layout_header_footer", G_FORMATTING, "Headers & footers",
            PASSED, "No critical information is hidden in headers or footers.",
        )

    def _bullet_check(self, parsed: ParsedResume) -> dict:
        glyphs = Counter()
        for line in parsed.bullets + parsed.lines:
            first = line[:1]
            if first in BULLET_GLYPHS:
                glyphs[first] += 1
        distinct = list(glyphs)
        if len(distinct) > 1:
            return _check(
                "content_bullets", G_CONTENT, "Bullet consistency",
                WARNING, f"Mixed bullet symbols used: {' '.join(distinct)}",
                issue="The resume mixes different bullet-point symbols.",
                reason="Inconsistent bullets look unpolished and can parse unpredictably.",
                fix="Use one consistent bullet style throughout the resume.",
            )
        return _check(
            "content_bullets", G_CONTENT, "Bullet consistency",
            PASSED, "Bullet points use a consistent style.",
        )

    # ------------------------------------------------------------------
    # Content quality
    # ------------------------------------------------------------------
    def _content_quality(self, parsed: ParsedResume) -> list[dict]:
        return [self._date_check(parsed)]

    def _date_check(self, parsed: ParsedResume) -> dict:
        text = parsed.full_text
        styles_used = [name for name, pattern in DATE_PATTERNS.items() if pattern.search(text)]
        # "year_only" overlaps with the month/numeric styles; only treat it as a
        # distinct style when no richer date style is present.
        rich = [s for s in styles_used if s != "year_only"]
        effective = rich if rich else styles_used
        if len(effective) > 1:
            return _check(
                "content_dates", G_CONTENT, "Date formatting",
                WARNING, f"Inconsistent date formats detected ({', '.join(effective)}).",
                issue="Dates are written in more than one format.",
                reason="Mixed date formats look inconsistent and can confuse date parsing.",
                fix="Pick one format (e.g. 'Jan 2023') and use it for every date.",
            )
        if effective:
            return _check(
                "content_dates", G_CONTENT, "Date formatting",
                PASSED, "Dates use a consistent format.",
            )
        return _check(
            "content_dates", G_CONTENT, "Date formatting",
            INFO, "No dates were detected to evaluate.",
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


_DOMAIN_RE = re.compile(r"^[a-z0-9][a-z0-9-]*(\.[a-z0-9-]+)+(/\S*)?$")


def _looks_like_url(value: str) -> bool:
    v = value.strip().lower()
    if v.startswith(("http://", "https://", "www.")):
        return True
    # A bare but complete domain (e.g. "janesmith.dev/work") is acceptable too.
    return bool(_DOMAIN_RE.match(v))


def _human_size(num_bytes: int) -> str:
    size = float(num_bytes or 0)
    for unit in ("B", "KB", "MB"):
        if size < 1024 or unit == "MB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} MB"
