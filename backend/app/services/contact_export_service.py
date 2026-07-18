"""Export Service (Stage 11).

Serialises contacts to CSV or XLSX bytes for download. Reusable and independent
of the HTTP layer.
"""

from __future__ import annotations

import csv
import io

from app.models.email_contact import EmailContact

EXPORT_COLUMNS = [
    ("name", "Name"),
    ("email", "Email"),
    ("job_title", "Job Title"),
    ("company", "Company"),
    ("phone", "Phone"),
    ("linkedin", "LinkedIn"),
    ("status", "Status"),
    ("notes", "Notes"),
    ("imported_date", "Imported Date"),
]


def _row_values(contact: EmailContact) -> list[str]:
    imported = contact.created_at.date().isoformat() if contact.created_at else ""
    values = {
        "name": contact.name or "",
        "email": contact.email or "",
        "job_title": contact.job_title or "",
        "company": contact.company or "",
        "phone": contact.phone or "",
        "linkedin": contact.linkedin or "",
        "status": contact.status or "",
        "notes": contact.notes or "",
        "imported_date": imported,
    }
    return [values[key] for key, _ in EXPORT_COLUMNS]


class ContactExportService:
    def to_csv(self, contacts: list[EmailContact]) -> bytes:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow([label for _, label in EXPORT_COLUMNS])
        for contact in contacts:
            writer.writerow(_row_values(contact))
        return buffer.getvalue().encode("utf-8-sig")

    def to_xlsx(self, contacts: list[EmailContact]) -> bytes:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Contacts"
        ws.append([label for _, label in EXPORT_COLUMNS])
        for contact in contacts:
            ws.append(_row_values(contact))
        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

    def export(self, contacts: list[EmailContact], fmt: str) -> tuple[bytes, str, str]:
        """Return (bytes, media_type, extension) for the requested format."""
        if fmt == "xlsx":
            return (
                self.to_xlsx(contacts),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "xlsx",
            )
        return self.to_csv(contacts), "text/csv", "csv"
