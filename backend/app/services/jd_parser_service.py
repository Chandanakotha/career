"""JD Parser Service (Stage 8).

Turns raw job-description input (pasted text or an uploaded TXT / PDF / DOCX file)
into a normalised record: cleaned text, a best-effort company + title, and a
structured **requirements profile** (required/preferred skills, experience,
education, certifications, soft skills, keywords).

Parsing is deterministic and evidence-based — it never invents requirements. When
a field genuinely cannot be determined it is left empty / null rather than guessed.
"""

from __future__ import annotations

import io
import re

import fitz  # PyMuPDF

from app.utils import skills as skl


class JDParseError(Exception):
    """Raised when a JD file cannot be parsed. ``kind`` is a stable code:
    ``empty | corrupted | unsupported``."""

    def __init__(self, kind: str, detail: str) -> None:
        self.kind = kind
        self.detail = detail
        super().__init__(detail)


ALLOWED_JD_EXTENSIONS = {"txt", "pdf", "docx"}

_TITLE_KEYWORDS = (
    "engineer", "developer", "manager", "analyst", "designer", "scientist",
    "architect", "administrator", "consultant", "specialist", "lead", "intern",
    "director", "programmer", "devops", "sre", "researcher", "coordinator",
)
_TITLE_LABEL = re.compile(r"^(?:job\s*title|position|role)\s*[:\-]\s*(.+)$", re.I)
_COMPANY_LABEL = re.compile(r"^(?:company|organization|organisation|employer)\s*[:\-]\s*(.+)$", re.I)
_ABOUT_COMPANY = re.compile(r"\babout\s+([A-Z][A-Za-z0-9&.\- ]{2,40})", )


class JDParserService:
    # ------------------------------------------------------------------
    # Text extraction
    # ------------------------------------------------------------------
    def extract_text(self, data: bytes, ext: str) -> str:
        ext = (ext or "").lower().lstrip(".")
        if not data:
            raise JDParseError("empty", "The job description file is empty.")
        if ext == "txt":
            text = self._decode_txt(data)
        elif ext == "pdf":
            text = self._extract_pdf(data)
        elif ext == "docx":
            text = self._extract_docx(data)
        else:
            raise JDParseError(
                "unsupported",
                "Unsupported file type. Upload a TXT, PDF or DOCX job description.",
            )
        text = text.strip()
        if len(re.sub(r"\s+", "", text)) < 20:
            raise JDParseError("empty", "The job description appears to be empty or unreadable.")
        return text

    def _decode_txt(self, data: bytes) -> str:
        for encoding in ("utf-8", "utf-16", "latin-1"):
            try:
                return data.decode(encoding)
            except (UnicodeDecodeError, LookupError):
                continue
        return data.decode("utf-8", errors="ignore")

    def _extract_pdf(self, data: bytes) -> str:
        try:
            doc = fitz.open(stream=data, filetype="pdf")
        except Exception as exc:  # noqa: BLE001
            raise JDParseError("corrupted", "The PDF file could not be read.") from exc
        try:
            if getattr(doc, "needs_pass", False):
                raise JDParseError("corrupted", "The PDF is password-protected.")
            return "\n".join(page.get_text("text") for page in doc)
        finally:
            doc.close()

    def _extract_docx(self, data: bytes) -> str:
        import docx
        try:
            document = docx.Document(io.BytesIO(data))
        except Exception as exc:  # noqa: BLE001
            raise JDParseError("corrupted", "The Word (.docx) file could not be read.") from exc
        parts = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        parts.append(cell.text)
        return "\n".join(parts)

    # ------------------------------------------------------------------
    # Field heuristics
    # ------------------------------------------------------------------
    def guess_title(self, text: str, fallback: str = "Untitled Role") -> str:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        for line in lines[:20]:
            m = _TITLE_LABEL.match(line)
            if m:
                return m.group(1).strip()[:120]
        for line in lines[:12]:
            low = line.lower()
            if len(line) <= 80 and any(k in low for k in _TITLE_KEYWORDS):
                return line[:120]
        return fallback

    def guess_company(self, text: str, fallback: str = "Unknown Company") -> str:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        for line in lines[:20]:
            m = _COMPANY_LABEL.match(line)
            if m:
                return m.group(1).strip()[:120]
        m = _ABOUT_COMPANY.search(text)
        if m:
            return m.group(1).strip()[:120]
        return fallback

    # ------------------------------------------------------------------
    # Requirements profile (evidence-based)
    # ------------------------------------------------------------------
    def build_requirements(self, text: str) -> dict:
        required_ctx, preferred_ctx = skl.split_required_preferred(text)

        required_skills = skl.extract_skills(required_ctx)
        preferred_skills = skl.extract_skills(preferred_ctx)
        # A skill in both contexts counts as required (stronger signal).
        req_flat = skl.flatten_skills(required_skills)
        pref_flat = skl.flatten_skills(preferred_skills) - req_flat

        return {
            "required_skills": sorted(req_flat),
            "preferred_skills": sorted(pref_flat),
            "skills_by_category": {
                cat: skills for cat, skills in skl.extract_skills(text).items()
            },
            "experience_years": skl.detect_experience_years(text),
            "education_level": skl.detect_education_level(text),
            "certifications": skl.extract_named(text, skl.CERTIFICATIONS),
            "soft_skills": skl.extract_named(text, skl.SOFT_SKILLS),
            "keywords": skl.extract_keywords(text),
        }

    def parse(self, jd_text: str, company_name: str | None = None,
              job_title: str | None = None) -> dict:
        """Return a normalised JD record from cleaned text.

        Provided company/title win; otherwise they are inferred (best effort).
        """
        text = jd_text.strip()
        return {
            "company_name": (company_name or "").strip() or self.guess_company(text),
            "job_title": (job_title or "").strip() or self.guess_title(text),
            "jd_text": text,
            "requirements": self.build_requirements(text),
        }
