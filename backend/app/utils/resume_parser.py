"""Resume Parser Utility (Stage 6).

Pure, framework-agnostic extraction of structure and formatting signals from a
resume file. This layer knows *how* to read PDF and DOCX bytes; it does not know
anything about ATS rules — that lives in ``ats_validation_service``. Keeping the
two apart means the same parsed representation can feed scoring in Stage 7 without
touching this file.

The public entry point is :func:`parse_resume`, which returns a
:class:`ParsedResume`. On unrecoverable problems (corrupted / encrypted / empty
files) it raises :class:`ResumeParseError` so the service layer can surface a
clear message.

Images are intentionally ignored for text extraction — we only *count* them so the
validation layer can warn about image-only resumes.
"""

from __future__ import annotations

import io
import re
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import fitz  # PyMuPDF

# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class ResumeParseError(Exception):
    """Raised when a resume file cannot be parsed at all.

    ``kind`` is a stable machine code the validation/service layers can branch on:
    ``"encrypted" | "corrupted" | "empty" | "unsupported"``.
    """

    def __init__(self, kind: str, detail: str) -> None:
        self.kind = kind
        self.detail = detail
        super().__init__(detail)


# ---------------------------------------------------------------------------
# Parsed representation
# ---------------------------------------------------------------------------


@dataclass
class FontInfo:
    """Font size distribution across the document (points -> character count)."""

    size_counts: Counter = field(default_factory=Counter)

    def add(self, size: Optional[float], char_count: int) -> None:
        if size is None or char_count <= 0:
            return
        # Round to 0.5pt to collapse near-identical sizes.
        self.size_counts[round(size * 2) / 2] += char_count

    @property
    def body_size(self) -> Optional[float]:
        """The visually dominant size (most characters). Approximates body text."""
        if not self.size_counts:
            return None
        return self.size_counts.most_common(1)[0][0]

    def meaningful_sizes(self, min_chars: int = 15) -> list[float]:
        """Sizes that carry a non-trivial amount of text (ignores stray glyphs)."""
        return sorted(s for s, c in self.size_counts.items() if c >= min_chars)


@dataclass
class ParsedResume:
    """Structured extraction result shared by every ATS compatibility check."""

    file_type: str  # "pdf" | "docx"

    # Text
    full_text: str = ""
    lines: list[str] = field(default_factory=list)
    headings: list[str] = field(default_factory=list)
    paragraphs: list[str] = field(default_factory=list)
    bullets: list[str] = field(default_factory=list)

    # Contact / links
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None
    name: Optional[str] = None
    hyperlinks: list[str] = field(default_factory=list)

    # Sections: canonical name -> list of content lines under that heading.
    sections: dict[str, list[str]] = field(default_factory=dict)
    # Raw heading occurrences mapped to their canonical section (to spot duplicates).
    section_headings: list[str] = field(default_factory=list)
    unusual_headings: list[str] = field(default_factory=list)

    # Layout / formatting signals
    page_count: int = 0
    image_count: int = 0
    icon_glyph_count: int = 0
    small_image_count: int = 0
    table_count: int = 0
    max_columns: int = 1
    fonts: FontInfo = field(default_factory=FontInfo)

    # Header / footer text (where important info sometimes hides from ATS)
    header_footer_text: str = ""

    # Extraction health
    is_encrypted: bool = False
    is_image_only: bool = False
    extraction_ok: bool = False
    encoding_issue: bool = False
    replacement_char_count: int = 0
    special_chars: list[str] = field(default_factory=list)

    # Metadata
    last_modified: Optional[datetime] = None

    # Convenience
    @property
    def word_count(self) -> int:
        return len(self.full_text.split())

    @property
    def char_count(self) -> int:
        return len(self.full_text)


# ---------------------------------------------------------------------------
# Shared text patterns
# ---------------------------------------------------------------------------

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
# Phone: 7+ digits allowing spaces, dashes, dots, parens and an optional +.
PHONE_RE = re.compile(
    r"(?<!\w)(\+?\d[\d\s().\-]{7,}\d)(?!\w)"
)
LINKEDIN_RE = re.compile(r"(https?://)?(www\.)?linkedin\.com/[^\s)\]}>,]+", re.I)
GITHUB_RE = re.compile(r"(https?://)?(www\.)?github\.com/[^\s)\]}>,]+", re.I)
URL_RE = re.compile(r"(https?://[^\s)\]}>,]+|www\.[^\s)\]}>,]+)", re.I)
# A bare domain (no scheme), e.g. "janesmith.dev" or "myportfolio.io/work".
_PORTFOLIO_TLDS = (
    "dev|io|me|app|com|net|org|co|xyz|tech|info|page|site|portfolio|design|studio"
)
BARE_DOMAIN_RE = re.compile(
    rf"\b([a-z0-9][a-z0-9-]*\.)+(?:{_PORTFOLIO_TLDS})(/[^\s)\]}}>,]*)?\b", re.I
)

BULLET_GLYPHS = "•◦▪‣·●○–-*»›→"
# Common date shapes used to detect inconsistent formatting.
_MONTHS = (
    "jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec|"
    "january|february|march|april|june|july|august|september|october|november|december"
)
DATE_PATTERNS = {
    "month_year": re.compile(rf"\b(?:{_MONTHS})\.?\s+\d{{4}}\b", re.I),
    "numeric_slash": re.compile(r"\b\d{1,2}/\d{4}\b"),
    "numeric_full": re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    "year_only": re.compile(r"(?<![\d/])\b(?:19|20)\d{2}\b(?![\d/])"),
}

# Canonical sections and the heading keywords that map to them.
SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "Professional Summary": ("summary", "professional summary", "profile", "objective",
                             "about me", "about", "career objective", "career summary",
                             "summary of qualifications"),
    "Education": ("education", "academic background", "academics", "academic qualifications",
                  "qualifications", "educational qualifications"),
    "Experience": ("experience", "work experience", "professional experience",
                   "employment", "employment history", "work history", "career history",
                   "professional background"),
    "Projects": ("projects", "personal projects", "academic projects", "key projects",
                 "notable projects", "project"),
    "Skills": ("skills", "technical skills", "core competencies", "competencies",
               "technologies", "skill set", "technical proficiencies", "areas of expertise"),
    "Certifications": ("certifications", "certification", "licenses", "licences",
                       "certificates", "courses", "courses & certifications"),
    "Achievements": ("achievements", "accomplishments", "awards", "honors", "honours",
                     "awards & honors", "activities", "extracurricular"),
    "Languages": ("languages", "language", "languages known"),
}
# A flat lookup keyed by the lowercased alias.
_ALIAS_TO_SECTION: dict[str, str] = {
    alias: canon for canon, aliases in SECTION_ALIASES.items() for alias in aliases
}

# Characters that are perfectly safe in a resume even though they are non-ASCII.
_SAFE_UNICODE = set("’‘“”—–…•·°©®™€£₹→✓✔●◦▪‣")


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def parse_resume(data: bytes, file_type: str) -> ParsedResume:
    """Parse resume ``data`` of the given ``file_type`` ("pdf" | "docx").

    Raises :class:`ResumeParseError` for empty/corrupted/encrypted files or an
    unsupported type.
    """
    if not data:
        raise ResumeParseError("empty", "The resume file is empty.")

    ext = (file_type or "").lower().lstrip(".")
    if ext == "pdf":
        parsed = _parse_pdf(data)
    elif ext == "docx":
        parsed = _parse_docx(data)
    else:
        raise ResumeParseError(
            "unsupported", f"Unsupported file type for parsing: {file_type!r}."
        )

    _analyse_text(parsed)
    return parsed


# ---------------------------------------------------------------------------
# PDF parsing
# ---------------------------------------------------------------------------


def _parse_pdf(data: bytes) -> ParsedResume:
    parsed = ParsedResume(file_type="pdf")
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:  # noqa: BLE001 - any failure means the file is unreadable
        raise ResumeParseError("corrupted", "The PDF file appears to be corrupted or unreadable.") from exc

    try:
        # An encrypted PDF that needs a password cannot be read.
        if getattr(doc, "needs_pass", False):
            parsed.is_encrypted = True
            raise ResumeParseError("encrypted", "The PDF is password-protected and cannot be analysed.")

        parsed.page_count = doc.page_count
        parsed.last_modified = _pdf_modified_date(doc.metadata or {})

        text_parts: list[str] = []
        for page in doc:
            text_parts.append(page.get_text("text"))
            _collect_pdf_fonts(page, parsed)
            _collect_pdf_images(page, parsed)
            _collect_pdf_links(page, parsed)
            parsed.max_columns = max(parsed.max_columns, _detect_pdf_columns(page))
            parsed.table_count += _count_pdf_tables(page)
            parsed.header_footer_text += _pdf_header_footer_text(page)

        parsed.full_text = "\n".join(text_parts).strip()

        # Image-only detection: pages carry images but almost no extractable text.
        stripped = re.sub(r"\s+", "", parsed.full_text)
        if len(stripped) < 30 and parsed.image_count > 0:
            parsed.is_image_only = True
    finally:
        doc.close()

    return parsed


def _pdf_modified_date(metadata: dict) -> Optional[datetime]:
    raw = metadata.get("modDate") or metadata.get("creationDate") or ""
    # PDF dates look like "D:20200131120000+00'00'".
    m = re.search(r"(\d{4})(\d{2})(\d{2})(\d{2})?(\d{2})?(\d{2})?", raw)
    if not m:
        return None
    try:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        hh = int(m.group(4) or 0)
        mm = int(m.group(5) or 0)
        ss = int(m.group(6) or 0)
        return datetime(y, mo, d, hh, mm, ss)
    except (ValueError, TypeError):
        return None


def _collect_pdf_fonts(page, parsed: ParsedResume) -> None:
    info = page.get_text("dict")
    for block in info.get("blocks", []):
        if block.get("type") != 0:  # 0 = text block, 1 = image
            continue
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                text = span.get("text", "")
                chars = len(text.strip())
                parsed.fonts.add(span.get("size"), chars)
                # Icon fonts render glyphs from the Unicode Private Use Area.
                parsed.icon_glyph_count += sum(1 for ch in text if 0xE000 <= ord(ch) <= 0xF8FF)


def _collect_pdf_images(page, parsed: ParsedResume) -> None:
    images = page.get_images(full=True)
    parsed.image_count += len(images)
    page_area = float(page.rect.width * page.rect.height) or 1.0
    for img in images:
        try:
            rects = page.get_image_rects(img[0])
        except Exception:  # noqa: BLE001
            rects = []
        for r in rects:
            if (r.width * r.height) / page_area < 0.01:  # tiny => likely an icon
                parsed.small_image_count += 1


def _collect_pdf_links(page, parsed: ParsedResume) -> None:
    for link in page.get_links():
        uri = link.get("uri")
        if uri:
            parsed.hyperlinks.append(uri)


def _detect_pdf_columns(page) -> int:
    """Heuristic multi-column detector using an x-axis projection.

    Every word's horizontal extent is projected onto the x-axis and merged across
    small inter-word gaps. A single-column resume fills the page width fairly
    continuously, whereas a genuine two-column layout leaves a wide, consistent
    vertical *gutter* near the centre with no text at any height — that shows up
    as a large gap in the merged projection.
    """
    width = float(page.rect.width) or 1.0
    words = [w for w in page.get_text("words") if str(w[4]).strip()]
    if len(words) < 12:  # too little text to judge layout
        return 1

    MERGE_GAP = 25.0   # inter-word spaces are small; merge across them
    GUTTER = 40.0      # a real column gutter is much wider than a word gap

    intervals = sorted((w[0], w[2]) for w in words)
    merged: list[list[float]] = []
    for x0, x1 in intervals:
        if merged and x0 <= merged[-1][1] + MERGE_GAP:
            merged[-1][1] = max(merged[-1][1], x1)
        else:
            merged.append([x0, x1])

    for i in range(len(merged) - 1):
        gap_start = merged[i][1]
        gap_end = merged[i + 1][0]
        center = (gap_start + gap_end) / 2
        if (gap_end - gap_start) >= GUTTER and 0.30 * width <= center <= 0.70 * width:
            return 2
    return 1


def _count_pdf_tables(page) -> int:
    try:
        finder = page.find_tables()
        return len(finder.tables)
    except Exception:  # noqa: BLE001 - table finding is best-effort
        return 0


def _pdf_header_footer_text(page) -> str:
    """Return text located in the top and bottom ~8% bands of the page."""
    height = float(page.rect.height) or 1.0
    top_band = 0.08 * height
    bottom_band = 0.92 * height
    out: list[str] = []
    for block in page.get_text("blocks"):
        y0, y1, text = block[1], block[3], block[4] if len(block) > 4 else ""
        if not str(text).strip():
            continue
        if y1 <= top_band or y0 >= bottom_band:
            out.append(str(text))
    return "\n".join(out)


# ---------------------------------------------------------------------------
# DOCX parsing
# ---------------------------------------------------------------------------


def _parse_docx(data: bytes) -> ParsedResume:
    import docx
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.oxml.ns import qn

    parsed = ParsedResume(file_type="docx")
    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001
        # An encrypted .docx is an OLE compound file, not a Zip — python-docx
        # raises here. Distinguish it from generic corruption when we can.
        if not data.startswith(b"PK\x03\x04"):
            raise ResumeParseError(
                "encrypted",
                "The Word file appears to be password-protected or is not a valid .docx.",
            ) from exc
        raise ResumeParseError("corrupted", "The Word file appears to be corrupted or unreadable.") from exc

    # Paragraph text, headings and bullets.
    text_parts: list[str] = []
    for para in document.paragraphs:
        text = para.text.strip()
        style = (para.style.name if para.style else "") or ""
        if text:
            text_parts.append(text)
        _collect_docx_fonts(para, parsed)

        is_bullet = "list" in style.lower() or _docx_is_list(para, qn) or (
            text[:1] in BULLET_GLYPHS if text else False
        )
        is_heading = style.lower().startswith(("heading", "title")) or _looks_like_heading(text)

        if not text:
            continue
        if is_bullet:
            parsed.bullets.append(text)
        elif is_heading:
            parsed.headings.append(text)
            parsed.paragraphs.append(text)
        else:
            parsed.paragraphs.append(text)

    # Include table cell text in the full text (ATS still reads it, just less reliably).
    parsed.table_count = len(document.tables)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    text_parts.append(cell_text)

    parsed.full_text = "\n".join(text_parts).strip()

    # Hyperlinks from relationships.
    for rel in document.part.rels.values():
        if rel.reltype == RT.HYPERLINK:
            target = getattr(rel, "target_ref", None) or getattr(rel, "_target", None)
            if isinstance(target, str) and target:
                parsed.hyperlinks.append(target)

    # Images: inline shapes + any image relationships (covers floating images).
    parsed.image_count = len(document.inline_shapes)
    parsed.image_count += sum(
        1 for rel in document.part.rels.values() if rel.reltype == RT.IMAGE
    )

    # Columns from section properties (<w:cols w:num="2"/>).
    parsed.max_columns = _detect_docx_columns(document, qn)

    # Header / footer text.
    hf: list[str] = []
    for section in document.sections:
        for container in (section.header, section.footer):
            if container is None:
                continue
            for para in container.paragraphs:
                if para.text.strip():
                    hf.append(para.text)
    parsed.header_footer_text = "\n".join(hf)

    # Metadata: last modified + page count (best-effort, read from the archive).
    try:
        props = document.core_properties
        parsed.last_modified = props.modified or props.created
    except Exception:  # noqa: BLE001
        parsed.last_modified = None
    parsed.page_count = _docx_page_count(data)

    # Icon glyphs (Private Use Area) in the extracted text.
    parsed.icon_glyph_count = sum(
        1 for ch in parsed.full_text if 0xE000 <= ord(ch) <= 0xF8FF
    )

    return parsed


def _docx_is_list(para, qn) -> bool:
    try:
        pPr = para._p.pPr
        return pPr is not None and pPr.find(qn("w:numPr")) is not None
    except Exception:  # noqa: BLE001
        return False


def _collect_docx_fonts(para, parsed: ParsedResume) -> None:
    for run in para.runs:
        text = run.text or ""
        chars = len(text.strip())
        if chars == 0:
            continue
        size = run.font.size
        pt = size.pt if size is not None else None
        parsed.fonts.add(pt, chars)


def _detect_docx_columns(document, qn) -> int:
    max_cols = 1
    for section in document.sections:
        try:
            cols = section._sectPr.find(qn("w:cols"))
            if cols is not None:
                num = cols.get(qn("w:num"))
                if num is not None:
                    max_cols = max(max_cols, int(num))
        except Exception:  # noqa: BLE001
            continue
    return max_cols


def _docx_page_count(data: bytes) -> int:
    """Read the <Pages> element from docProps/app.xml (written by Word)."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            with zf.open("docProps/app.xml") as fh:
                xml = fh.read().decode("utf-8", errors="ignore")
        m = re.search(r"<Pages>(\d+)</Pages>", xml)
        if m:
            return int(m.group(1))
    except Exception:  # noqa: BLE001 - page count is optional metadata
        pass
    return 0


# ---------------------------------------------------------------------------
# Shared text analysis (contact info, sections, encoding, specials)
# ---------------------------------------------------------------------------


def _looks_like_heading(text: str) -> bool:
    """Cheap heading heuristic for lines that lack an explicit heading style."""
    if not text or len(text) > 60:
        return False
    words = text.split()
    if len(words) > 6:
        return False
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    # ALL CAPS short lines, or a known section keyword, read as headings.
    if text.isupper():
        return True
    return text.strip().rstrip(":").lower() in _ALIAS_TO_SECTION


def _analyse_text(parsed: ParsedResume) -> None:
    text = parsed.full_text
    parsed.lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    parsed.extraction_ok = len(re.sub(r"\s+", "", text)) >= 40 and not parsed.is_image_only

    _extract_contact(parsed)
    _extract_sections(parsed)
    _analyse_encoding(parsed)


def _extract_contact(parsed: ParsedResume) -> None:
    text = parsed.full_text
    # Combine visible text with hyperlink targets so a clickable "LinkedIn" still counts.
    link_blob = "\n".join(parsed.hyperlinks)
    combined = f"{text}\n{link_blob}"

    email = EMAIL_RE.search(combined)
    if email:
        parsed.email = email.group(0)

    # Phone: prefer a match with >= 8 digits to avoid catching years/zip codes.
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 8 <= len(digits) <= 15:
            parsed.phone = m.group(0).strip()
            break

    li = LINKEDIN_RE.search(combined)
    if li:
        parsed.linkedin = li.group(0)
    gh = GITHUB_RE.search(combined)
    if gh:
        parsed.github = gh.group(0)

    parsed.portfolio = _find_portfolio(combined, parsed.email)

    parsed.name = _guess_name(parsed)


def _find_portfolio(combined: str, email: Optional[str]) -> Optional[str]:
    """First personal-site URL that isn't LinkedIn/GitHub or the email's domain."""
    email_domain = email.split("@")[-1].lower() if email else None

    def acceptable(candidate: str) -> bool:
        low = candidate.lower().rstrip(".,);]")
        if "linkedin.com" in low or "github.com" in low:
            return False
        if "@" in low:
            return False
        if email_domain and email_domain in low:
            return False
        return True

    # Prefer explicit http(s)/www URLs, then fall back to bare domains.
    for m in URL_RE.finditer(combined):
        if acceptable(m.group(0)):
            return m.group(0).rstrip(".,);]")
    for m in BARE_DOMAIN_RE.finditer(combined):
        if acceptable(m.group(0)):
            return m.group(0).rstrip(".,);]")
    return None


def _guess_name(parsed: ParsedResume) -> Optional[str]:
    """Best-effort name guess: the first line that looks like a person's name."""
    for line in parsed.lines[:8]:
        if "@" in line or any(ch.isdigit() for ch in line):
            continue
        if EMAIL_RE.search(line) or URL_RE.search(line):
            continue
        words = line.split()
        if not (2 <= len(words) <= 4):
            continue
        if line.strip().rstrip(":").lower() in _ALIAS_TO_SECTION:
            continue
        # Mostly alphabetic, title-ish case.
        alpha_words = [w for w in words if w[:1].isalpha()]
        if len(alpha_words) == len(words) and all(
            w[0].isupper() or w.isupper() for w in words
        ):
            return line.strip()
    return None


def _extract_sections(parsed: ParsedResume) -> None:
    """Walk the lines, mapping heading lines to canonical sections and collecting
    the content that follows each heading (until the next heading)."""
    current: Optional[str] = None
    for line in parsed.lines:
        canon = _canonical_section(line)
        if canon:
            parsed.section_headings.append(canon)
            parsed.sections.setdefault(canon, [])
            current = canon
            continue
        # A short ALL-CAPS / heading-styled line that isn't a known section.
        if _looks_like_heading(line) and line.strip().rstrip(":").lower() not in _ALIAS_TO_SECTION:
            if len(line.split()) <= 4 and line not in parsed.unusual_headings:
                parsed.unusual_headings.append(line.strip())
            current = None
            continue
        if current:
            parsed.sections[current].append(line)


def _canonical_section(line: str) -> Optional[str]:
    key = line.strip().rstrip(":").lower()
    if key in _ALIAS_TO_SECTION:
        return _ALIAS_TO_SECTION[key]
    # Allow a heading like "TECHNICAL SKILLS:" that is short and contains a keyword.
    if len(line) <= 40 and len(line.split()) <= 4:
        for alias, canon in _ALIAS_TO_SECTION.items():
            if re.search(rf"\b{re.escape(alias)}\b", key):
                return canon
    return None


def _analyse_encoding(parsed: ParsedResume) -> None:
    text = parsed.full_text
    parsed.replacement_char_count = text.count("�")
    specials: Counter = Counter()
    for ch in text:
        o = ord(ch)
        if ch in "\n\r\t":
            continue
        if o < 0x20:  # control characters
            specials[ch] += 1
        elif o > 0x7E and ch not in _SAFE_UNICODE:
            # Skip letters with accents (common in names) — only flag symbols/PUA.
            if not ch.isalpha():
                specials[ch] += 1
    parsed.special_chars = [ch for ch, _ in specials.most_common(12)]
    parsed.encoding_issue = parsed.replacement_char_count > 0 or any(
        ord(ch) < 0x20 for ch in parsed.special_chars
    )
