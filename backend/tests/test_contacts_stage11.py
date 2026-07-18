"""Stage 11 verification — Contact Management.

Full API over a temporary SQLite DB: single create, CSV + XLSX import, duplicate
strategies (skip/replace/update), validation, search/filter/sort, bulk actions,
export (CSV + XLSX), edit, delete, pagination, security.

    ./venv/bin/python tests/test_contacts_stage11.py
"""

from __future__ import annotations

import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openpyxl import Workbook, load_workbook  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

_tmp = tempfile.mkdtemp(prefix="contacts_stage11_")
os.environ["UPLOAD_DIR"] = _tmp

import app.database.session as session_mod  # noqa: E402

_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
_TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
session_mod.engine = _engine
session_mod.SessionLocal = _TestingSession

import app.database.base  # noqa: E402,F401
from app.database.session import Base  # noqa: E402
from app.api import dependencies as deps  # noqa: E402

deps.SessionLocal = _TestingSession
Base.metadata.create_all(bind=_engine)

from starlette.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.api.dependencies import get_db, get_current_user  # noqa: E402
from app.models.user import User  # noqa: E402

_passed = 0
_failed = 0


def check(cond, label):
    global _passed, _failed
    if cond:
        _passed += 1
        print(f"  \033[32m✓\033[0m {label}")
    else:
        _failed += 1
        print(f"  \033[31m✗ {label}\033[0m")


def override_get_db():
    db = _TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def seed(email):
    db = _TestingSession()
    try:
        u = User(full_name="U", email=email, hashed_password="x", is_active=True, is_verified=True)
        db.add(u); db.commit(); db.refresh(u)
        return u.id
    finally:
        db.close()


def as_user(user_id):
    db = _TestingSession()
    try:
        u = db.get(User, user_id)
    finally:
        db.close()
    app.dependency_overrides[get_current_user] = lambda: u


def csv_bytes(rows, header="Name,Email,Company,Job Title,Phone"):
    return (header + "\n" + "\n".join(rows)).encode("utf-8")


def xlsx_bytes(header, rows):
    wb = Workbook(); ws = wb.active
    ws.append(header)
    for r in rows:
        ws.append(r)
    buf = io.BytesIO(); wb.save(buf)
    return buf.getvalue()


def upload_import(client, data, filename, strategy="skip"):
    ext = filename.rsplit(".", 1)[-1]
    ctype = "text/csv" if ext == "csv" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return client.post("/api/contacts/import", data={"strategy": strategy},
                       files={"file": (filename, data, ctype)})


def test_api():
    client = TestClient(app)
    user_id = seed("owner11@example.com")
    other_id = seed("intruder11@example.com")
    as_user(user_id)

    print("\n[POST /api/contacts — single create + validation]")
    r = client.post("/api/contacts", json={"name": "Alice Recruiter", "email": "alice@acme.com", "company": "Acme", "job_title": "Recruiter"})
    check(r.status_code == 201 and r.json()["status"] == "Not Mailed", "single create defaults status Not Mailed")
    dup = client.post("/api/contacts", json={"name": "Alice 2", "email": "alice@acme.com"})
    check(dup.status_code == 409, "duplicate email rejected on create")
    bad = client.post("/api/contacts", json={"name": "Bob", "email": "not-an-email"})
    check(bad.status_code == 422, "invalid email rejected")

    print("\n[CSV import — validation + duplicate + invalid]")
    csv_data = csv_bytes([
        "Bob Hire,bob@globex.com,Globex,Hiring Manager,555-1",
        "Carol HR,carol@initech.com,Initech,HR,555-2",
        "Dup Alice,alice@acme.com,Acme,Recruiter,555-3",   # duplicate (existing)
        "Bad Row,not-email,X,Y,555-4",                     # invalid email
        ",,,,",                                            # empty row -> skipped
        "Dave,dave@umbrella.com,Umbrella,Lead,555-5",
    ])
    imp = upload_import(client, csv_data, "contacts.csv", strategy="skip")
    check(imp.status_code == 200, "CSV import 200")
    s = imp.json()["summary"]
    check(s["total_records"] == 5, f"total records counts non-empty rows ({s['total_records']})")
    check(s["imported"] == 3, f"3 new imported (bob, carol, dave) (got {s['imported']})")
    check(s["duplicates_skipped"] == 1, f"1 duplicate skipped (got {s['duplicates_skipped']})")
    check(s["invalid_records"] == 1, f"1 invalid record (got {s['invalid_records']})")
    total_now = client.get("/api/contacts").json()["total"]
    check(total_now == 4, f"4 contacts total after import (got {total_now})")

    print("\n[Duplicate strategy — update]")
    upd = upload_import(client, csv_bytes(["Alice Updated,alice@acme.com,Acme Corp,Senior Recruiter,999"]), "u.csv", strategy="update")
    check(upd.json()["summary"]["updated"] == 1, "update strategy updates existing")
    alice = next(c for c in client.get("/api/contacts?search=alice").json()["contacts"] if c["email"] == "alice@acme.com")
    check(alice["job_title"] == "Senior Recruiter" and alice["company"] == "Acme Corp", "existing contact fields updated")

    print("\n[Duplicate strategy — replace]")
    rep = upload_import(client, csv_bytes(["Bob Replaced,bob@globex.com,NewCo,New Title,111"]), "r.csv", strategy="replace")
    check(rep.json()["summary"]["replaced"] == 1, "replace strategy replaces existing")

    print("\n[XLSX import]")
    xdata = xlsx_bytes(["Name", "Email", "Company", "Job Title"],
                       [["Eve", "eve@stark.com", "Stark", "Recruiter"], ["Frank", "frank@wayne.com", "Wayne", "HR"]])
    xi = upload_import(client, xdata, "contacts.xlsx")
    check(xi.status_code == 200 and xi.json()["summary"]["imported"] == 2, "XLSX import adds 2 contacts")

    print("\n[Import errors]")
    bad_type = upload_import(client, b"junk", "contacts.txt")
    check(bad_type.status_code == 400, "unsupported file type rejected")
    no_email = upload_import(client, b"Name,Company\nX,Y", "c.csv")
    check(no_email.status_code == 400, "missing Email column rejected")

    print("\n[Summary]")
    summ = client.get("/api/contacts").json()["summary"]
    check(summ["total"] == 6, f"summary total = 6 (got {summ['total']})")
    check(summ["not_mailed"] == 6, "all contacts Not Mailed initially")

    print("\n[Search]")
    check(client.get("/api/contacts?search=globex").json()["total"] == 1, "search by company")
    check(client.get("/api/contacts?search=recru").json()["total"] >= 2, "partial search by job title")
    check(client.get("/api/contacts?search=eve@stark").json()["total"] == 1, "search by email")

    print("\n[Filters + sorting]")
    contacts = client.get("/api/contacts").json()["contacts"]
    cid = next(c["id"] for c in contacts if c["email"] == "eve@stark.com")
    client.put(f"/api/contacts/{cid}", json={"status": "Mailed"})
    check(client.get("/api/contacts?status=Mailed").json()["total"] == 1, "status filter (Mailed)")
    check(client.get("/api/contacts?status=Not Mailed").json()["total"] == 5, "status filter (Not Mailed)")
    az = client.get("/api/contacts?sort=name_az").json()["contacts"]
    check([c["name"] for c in az] == sorted(c["name"] for c in az), "name A-Z sort")
    comp = client.get("/api/contacts?sort=company_az").json()["contacts"]
    names = [c["company"] or "" for c in comp]
    check(names == sorted(names, key=lambda x: x.lower()), "company A-Z sort")

    print("\n[Pagination]")
    pg = client.get("/api/contacts?page=1&page_size=2").json()
    check(len(pg["contacts"]) == 2 and pg["total"] == 6, "pagination limits page size")

    print("\n[Edit + delete]")
    ed = client.put(f"/api/contacts/{cid}", json={"notes": "Met at conference", "phone": "123"})
    check(ed.status_code == 200 and ed.json()["notes"] == "Met at conference", "edit saves notes/phone")
    dl = client.delete(f"/api/contacts/{cid}")
    check(dl.status_code == 200 and client.get("/api/contacts").json()["total"] == 5, "delete removes contact")

    print("\n[Bulk actions]")
    ids = [c["id"] for c in client.get("/api/contacts").json()["contacts"][:3]]
    bs = client.post("/api/contacts/bulk", json={"action": "status", "ids": ids, "status": "Failed"})
    check(bs.status_code == 200 and bs.json()["affected"] == 3, "bulk status update")
    check(client.get("/api/contacts?status=Failed").json()["total"] == 3, "bulk status reflected")
    bd = client.post("/api/contacts/bulk", json={"action": "delete", "ids": ids})
    check(bd.json()["affected"] == 3 and client.get("/api/contacts").json()["total"] == 2, "bulk delete")

    print("\n[Export CSV + XLSX]")
    ec = client.get("/api/contacts/export?format=csv")
    check(ec.status_code == 200 and ec.headers["content-type"].startswith("text/csv"), "CSV export content-type")
    check(b"Email" in ec.content and b"@" in ec.content, "CSV export contains data")
    ex = client.get("/api/contacts/export?format=xlsx")
    check(ex.status_code == 200 and ex.content[:2] == b"PK", "XLSX export is a valid xlsx (zip)")
    wb = load_workbook(io.BytesIO(ex.content)); ws = wb.active
    check(ws.max_row == 3, f"XLSX has header + 2 rows (got {ws.max_row})")
    # Export selected
    remaining = [c["id"] for c in client.get("/api/contacts").json()["contacts"]]
    esel = client.get(f"/api/contacts/export?format=csv&ids={remaining[0]}")
    check(esel.content.count(b"@") == 1, "export selected exports only chosen ids")

    print("\n[Security — ownership]")
    as_user(other_id)
    check(client.get("/api/contacts").json()["total"] == 0, "other user sees no contacts")
    check(client.get(f"/api/contacts/{remaining[0]}").status_code == 404, "other user cannot read contact")
    check(client.put(f"/api/contacts/{remaining[0]}", json={"name": "Hax"}).status_code == 404, "other user cannot edit contact")
    check(client.delete(f"/api/contacts/{remaining[0]}").status_code == 404, "other user cannot delete contact")
    check(client.post("/api/contacts/bulk", json={"action": "delete", "ids": remaining}).json()["affected"] == 0, "bulk delete affects nothing for other user")


if __name__ == "__main__":
    test_api()
    print(f"\n{'='*50}")
    print(f"  Passed: {_passed}   Failed: {_failed}")
    print(f"{'='*50}")
    sys.exit(1 if _failed else 0)
