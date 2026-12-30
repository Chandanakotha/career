"""JobService (Stage 8) — job-description CRUD, listing, search/sort/filter.

Handles storing pasted or uploaded JDs and assembling the results list (each JD
joined with its match against the user's **active** resume), plus the summary,
search, filtering, sorting and pagination the results page needs.

Matching itself lives in :class:`ResumeMatcherService`; this service only reads
match rows for display. Ownership is enforced everywhere by scoping on ``user_id``.
"""

from __future__ import annotations

import os
from typing import Optional

from sqlalchemy.orm import Session

from app.models.job_description import JobDescription
from app.repositories.jd_match_repository import JDMatchRepository
from app.repositories.job_repository import JobRepository
from app.services.jd_parser_service import JDParserService, JDParseError, ALLOWED_JD_EXTENSIONS
from app.services.resume_service import ResumeService, ResumeServiceError

# How matches map to the summary "recommended / not recommended" buckets.
RECOMMENDED_MIN = 80
NOT_RECOMMENDED_MAX = 60  # exclusive -> score < 60

_PARSE_STATUS = {"empty": 400, "corrupted": 422, "unsupported": 400}

_SORTS = {"score_desc", "score_asc", "newest", "oldest", "company", "title"}


class JobService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = JobRepository(db)
        self.matches = JDMatchRepository(db)
        self.resumes = ResumeService(db)
        self.parser = JDParserService()

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------
    def _handle_parse_error(self, exc: JDParseError) -> ResumeServiceError:
        return ResumeServiceError(_PARSE_STATUS.get(exc.kind, 422), exc.detail)

    def _create(self, user_id: int, parsed: dict, source: str,
                file_name: Optional[str] = None) -> JobDescription:
        # Reject duplicates (same company + title) to avoid re-uploads — but only
        # when we actually identified the company/title (skip guessed defaults so
        # multiple info-less file uploads don't false-collide).
        company, title = parsed["company_name"], parsed["job_title"]
        meaningful = company != "Unknown Company" and title != "Untitled Role"
        if meaningful:
            dup = self.repo.find_duplicate(user_id, company, title)
            if dup is not None:
                raise ResumeServiceError(
                    409,
                    f"A job description for '{title}' at '{company}' already exists.",
                )
        jd = self.repo.create(
            user_id=user_id,
            company_name=parsed["company_name"][:150],
            job_title=parsed["job_title"][:150],
            jd_text=parsed["jd_text"],
            source=source,
            file_name=file_name,
            requirements=parsed["requirements"],
        )
        self.repo.commit()
        self.repo.refresh(jd)
        return jd

    def upload_paste(self, user_id: int, jd_text: str,
                     company_name: Optional[str] = None,
                     job_title: Optional[str] = None) -> JobDescription:
        text = (jd_text or "").strip()
        if len(text.replace(" ", "")) < 20:
            raise ResumeServiceError(400, "The job description is empty or too short.")
        parsed = self.parser.parse(text, company_name, job_title)
        return self._create(user_id, parsed, source="paste")

    def upload_file(self, user_id: int, filename: str, data: bytes,
                    company_name: Optional[str] = None,
                    job_title: Optional[str] = None) -> JobDescription:
        ext = os.path.splitext(filename or "")[1].lower().lstrip(".")
        if ext not in ALLOWED_JD_EXTENSIONS:
            raise ResumeServiceError(
                400, "Unsupported file type. Upload a TXT, PDF or DOCX job description."
            )
        try:
            text = self.parser.extract_text(data, ext)
        except JDParseError as exc:
            raise self._handle_parse_error(exc)
        # Fall back to the file name (without extension) as a title hint.
        stem = os.path.splitext(os.path.basename(filename or ""))[0]
        parsed = self.parser.parse(text, company_name, job_title or None)
        if parsed["job_title"] == "Untitled Role" and stem:
            parsed["job_title"] = stem[:120]
        return self._create(user_id, parsed, source=ext, file_name=os.path.basename(filename or ""))

    # ------------------------------------------------------------------
    # Read / list
    # ------------------------------------------------------------------
    def get(self, user_id: int, jd_id: int) -> dict:
        jd = self.repo.get_by_id(jd_id, user_id)
        if jd is None:
            raise ResumeServiceError(404, "Job description not found.")
        active = self.resumes.repo.get_active(user_id)
        match = self.matches.get(active.id, jd.id) if active else None
        return self._serialize(jd, match)

    def delete(self, user_id: int, jd_id: int) -> None:
        jd = self.repo.get_by_id(jd_id, user_id)
        if jd is None:
            raise ResumeServiceError(404, "Job description not found.")
        self.repo.delete(jd)
        self.repo.commit()

    def list_jobs(
        self,
        user_id: int,
        search: Optional[str] = None,
        sort: str = "newest",
        score_filter: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        """Return the paginated, searched, filtered, sorted JD list + summary."""
        jobs = self.repo.list_for_user(user_id)
        active = self.resumes.repo.get_active(user_id)
        match_map = self.matches.map_for_resume(active.id, [j.id for j in jobs]) if active else {}

        items = [self._serialize(jd, match_map.get(jd.id)) for jd in jobs]

        # Summary is computed over ALL of the user's JDs (a stable overview).
        summary = self._summary(items, active)

        filtered = self._apply_search(items, search)
        filtered = self._apply_filter(filtered, score_filter)
        filtered = self._apply_sort(filtered, sort)

        total = len(filtered)
        page = max(1, page)
        page_size = max(1, min(100, page_size))
        start = (page - 1) * page_size
        page_items = filtered[start:start + page_size]

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "has_active_resume": active is not None,
            "active_resume_name": active.resume_name if active else None,
            "summary": summary,
            "jobs": page_items,
        }

    # ------------------------------------------------------------------
    # Serialization + query helpers
    # ------------------------------------------------------------------
    def _serialize(self, jd: JobDescription, match) -> dict:
        match_block = None
        if match is not None:
            match_block = {
                "match_score": match.match_score,
                "recommendation": match.recommendation,
                "reason": match.reason,
                "strengths": match.strengths or [],
                "missing_skills": match.missing_skills or [],
                "preparation": match.preparation or [],
                "breakdown": match.breakdown or [],
                "matched_at": match.updated_at.isoformat() if match.updated_at else None,
            }
        text = jd.jd_text or ""
        return {
            "id": jd.id,
            "company_name": jd.company_name,
            "job_title": jd.job_title,
            "source": jd.source,
            "file_name": jd.file_name,
            "jd_text": text,
            "jd_preview": text[:240] + ("…" if len(text) > 240 else ""),
            "created_at": jd.created_at.isoformat() if jd.created_at else None,
            "match": match_block,
        }

    def _apply_search(self, items: list[dict], search: Optional[str]) -> list[dict]:
        term = (search or "").strip().lower()
        if not term:
            return items
        out = []
        for it in items:
            haystack = " ".join([
                it["company_name"], it["job_title"], it.get("jd_text", "") or "",
            ]).lower()
            if term in haystack:
                out.append(it)
        return out

    def _apply_filter(self, items: list[dict], score_filter: Optional[str]) -> list[dict]:
        f = (score_filter or "all").lower()
        if f in ("all", "", None):
            return items

        def score(it):
            return it["match"]["match_score"] if it.get("match") else None

        if f == "recommended":
            return [it for it in items if (score(it) or -1) >= RECOMMENDED_MIN]
        if f == "not_recommended":
            return [it for it in items if score(it) is not None and score(it) < NOT_RECOMMENDED_MAX]
        if f == "below60":
            return [it for it in items if score(it) is not None and score(it) < 60]
        if f in ("90", "80", "70", "60"):
            threshold = int(f)
            return [it for it in items if (score(it) or -1) >= threshold]
        return items

    def _apply_sort(self, items: list[dict], sort: str) -> list[dict]:
        sort = sort if sort in _SORTS else "newest"

        def score(it):
            return it["match"]["match_score"] if it.get("match") else -1

        if sort == "score_desc":
            return sorted(items, key=score, reverse=True)
        if sort == "score_asc":
            # Unmatched (-1) sort last on ascending too.
            return sorted(items, key=lambda it: (it.get("match") is None, score(it)))
        # The id settles ties between jobs saved at the same moment.
        if sort == "newest":
            return sorted(items, key=lambda it: (it["created_at"] or "", it["id"]), reverse=True)
        if sort == "oldest":
            return sorted(items, key=lambda it: (it["created_at"] or "", it["id"]))
        if sort == "company":
            return sorted(items, key=lambda it: it["company_name"].lower())
        if sort == "title":
            return sorted(items, key=lambda it: it["job_title"].lower())
        return items

    def _summary(self, items: list[dict], active) -> dict:
        scores = [it["match"]["match_score"] for it in items if it.get("match")]
        return {
            "total_jds": len(items),
            "matched_count": len(scores),
            "highest": max(scores) if scores else None,
            "lowest": min(scores) if scores else None,
            "average": round(sum(scores) / len(scores)) if scores else None,
            "recommended_count": sum(1 for s in scores if s >= RECOMMENDED_MIN),
            "not_recommended_count": sum(1 for s in scores if s < NOT_RECOMMENDED_MAX),
        }
