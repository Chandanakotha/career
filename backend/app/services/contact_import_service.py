"""Import Service (Stage 11).

Parses a CSV or XLSX file, validates each row, detects duplicates (by email) and
applies the chosen duplicate strategy (skip / replace / update). Returns a
detailed import summary. Designed for large files — new rows are inserted in bulk.

Parsing, validation and duplicate detection are delegated to their own services;
this class only orchestrates them.
"""

from __future__ import annotations

import csv
import io

from sqlalchemy.orm import Session

from app.repositories.contact_repository import ContactRepository
from app.services.contact_validation_service import ContactValidationService
from app.services.duplicate_detection_service import DuplicateDetectionService

ALLOWED_IMPORT_EXTENSIONS = {"csv", "xlsx"}
DUPLICATE_STRATEGIES = {"skip", "replace", "update"}
_MAX_ERRORS = 25


class ContactImportError(Exception):
    """kind: unsupported | empty | corrupted | invalid_columns"""

    def __init__(self, kind: str, detail: str) -> None:
        self.kind = kind
        self.detail = detail
        super().__init__(detail)


class ContactImportService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ContactRepository(db)
        self.validator = ContactValidationService()
        self.duplicates = DuplicateDetectionService(self.repo)

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------
    def _rows(self, data: bytes, ext: str) -> list[dict]:
        ext = (ext or "").lower().lstrip(".")
        if ext not in ALLOWED_IMPORT_EXTENSIONS:
            raise ContactImportError("unsupported", "Only CSV and Excel (.xlsx) files are supported.")
        if not data:
            raise ContactImportError("empty", "The uploaded file is empty.")
        raw = self._parse_csv(data) if ext == "csv" else self._parse_xlsx(data)
        if not raw:
            raise ContactImportError("empty", "The file has no data rows.")
        headers, records = raw
        mapping = {i: self.validator.map_header(h) for i, h in enumerate(headers)}
        if "email" not in mapping.values():
            raise ContactImportError(
                "invalid_columns",
                "No 'Email' column found. Include a column named Email (Name is also required).",
            )
        rows: list[dict] = []
        for record in records:
            row: dict = {}
            for idx, value in enumerate(record):
                field = mapping.get(idx)
                if field:
                    row[field] = value
            rows.append(self.validator.normalise(row))
        return rows

    def _parse_csv(self, data: bytes):
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("latin-1", errors="ignore")
        reader = csv.reader(io.StringIO(text))
        all_rows = [r for r in reader]
        if not all_rows:
            return None
        return all_rows[0], all_rows[1:]

    def _parse_xlsx(self, data: bytes):
        try:
            from openpyxl import load_workbook
            wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        except Exception as exc:  # noqa: BLE001
            raise ContactImportError("corrupted", "The Excel file could not be read (corrupted or invalid).") from exc
        ws = wb.active
        if ws is None:
            raise ContactImportError("empty", "The Excel file has no sheets.")
        rows_iter = ws.iter_rows(values_only=True)
        try:
            headers = next(rows_iter)
        except StopIteration:
            return None
        headers = ["" if h is None else str(h) for h in headers]
        records = [tuple("" if v is None else v for v in row) for row in rows_iter]
        wb.close()
        return headers, records

    # ------------------------------------------------------------------
    # Import
    # ------------------------------------------------------------------
    def run(self, user_id: int, data: bytes, ext: str, strategy: str = "skip") -> dict:
        strategy = strategy if strategy in DUPLICATE_STRATEGIES else "skip"
        rows = self._rows(data, ext)

        existing = self.duplicates.existing_map(user_id)  # email -> Contact
        seen_in_file: set[str] = set()

        to_insert: list[dict] = []
        summary = {
            "total_records": 0, "imported": 0, "updated": 0, "replaced": 0,
            "duplicates_skipped": 0, "invalid_records": 0, "errors": [],
        }

        for row in rows:
            cleaned, reason = self.validator.validate_import_row(row)
            if reason == "empty":
                continue  # blank row — not counted
            summary["total_records"] += 1
            if cleaned is None:
                summary["invalid_records"] += 1
                if len(summary["errors"]) < _MAX_ERRORS:
                    summary["errors"].append(reason)
                continue

            key = cleaned["email"]
            # Within-file duplicate: only the first wins.
            if key in seen_in_file:
                summary["duplicates_skipped"] += 1
                continue
            seen_in_file.add(key)

            existing_contact = existing.get(key)
            if existing_contact is not None:
                if strategy == "skip":
                    summary["duplicates_skipped"] += 1
                elif strategy == "replace":
                    self._replace(existing_contact, cleaned)
                    summary["replaced"] += 1
                elif strategy == "update":
                    self._update(existing_contact, cleaned)
                    summary["updated"] += 1
                continue

            to_insert.append({**cleaned, "user_id": user_id})
            summary["imported"] += 1

        try:
            self.repo.bulk_create(to_insert)
            self.repo.commit()
        except Exception:
            self.db.rollback()
            raise ContactImportError("corrupted", "The import failed while saving records.")
        return summary

    def _replace(self, contact, cleaned: dict) -> None:
        """Overwrite every field with the imported row."""
        for field in ("name", "email", "company", "job_title", "phone", "linkedin", "notes", "status"):
            setattr(contact, field, cleaned.get(field))

    def _update(self, contact, cleaned: dict) -> None:
        """Fill only fields the import provides (keep existing values otherwise)."""
        for field in ("name", "company", "job_title", "phone", "linkedin", "notes"):
            value = cleaned.get(field)
            if value:
                setattr(contact, field, value)
