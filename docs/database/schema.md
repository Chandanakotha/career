# Database Schema

## 1. Overview

The Career SaaS backend persists everything in a single relational database of **13 tables**. In production this is Postgres, hosted on Supabase; the test suite runs the same models against an in-memory SQLite database. Every model inherits from the `Base` declared in `app/database/session.py`, and all of them are imported in `app/models/__init__.py` so that they are registered on the shared metadata.

The two environments get their schema by completely different routes, and the distinction matters:

| Environment | How the schema is built | Owner |
| --- | --- | --- |
| Production | `alembic upgrade head` | Alembic migrations |
| Development | `create_all` on startup (`init_db()`) | SQLAlchemy models |
| Tests | `create_all` in `tests/suite/conftest.py` | SQLAlchemy models |

**Alembic owns the production schema.** The application lifespan in `app/main.py` explicitly refuses to run `create_all` when `settings.is_production` is true, and logs that it is skipping it. The reason is written into the lifespan comment and is worth restating, because it is the single most common way to get a subtly wrong database: `create_all` issues `CREATE TABLE IF NOT EXISTS`-style DDL, so against a database that already has tables it **silently skips every table that exists**. It never adds a column, never adds an index, never alters a type. On an existing database it looks like schema management while doing nothing at all, and on a fresh database it leaves `alembic_version` unstamped, so the next `alembic upgrade head` tries to replay the initial migration against tables that already exist. Development and tests can use it safely only because they always start from an empty database.

The practical consequence is that **the models are the source of truth for tests, and the migrations are the source of truth for production**. When those two drift apart, nothing local notices. Section 6 documents the places where they currently have.

## 2. Entity relationship

```mermaid
erDiagram
    users ||--o{ resumes : owns
    users ||--o{ job_descriptions : owns
    users ||--o{ applications : owns
    users ||--o{ email_contacts : owns
    users ||--o| email_templates : owns
    users ||--o| settings : owns
    users ||--o| email_campaign_configs : configures
    users ||--o{ campaigns : runs
    users ||--o{ email_logs : owns
    users ||--o{ ats_reports : owns
    users ||--o{ ats_score_reports : owns

    resumes ||--o| ats_reports : "cached analysis"
    resumes ||--o{ ats_score_reports : "score history"
    resumes ||--o{ jd_matches : "matched in"
    job_descriptions ||--o{ jd_matches : "matched in"

    job_descriptions |o--o{ applications : "applied from (SET NULL)"
    campaigns ||--o{ email_logs : produces
    email_contacts |o--o{ email_logs : "emailed (SET NULL)"
```

Every table except `users` hangs off `users`, directly or transitively. The two dashed-in-spirit relationships — `job_descriptions → applications` and `email_contacts → email_logs` — are the only ones that survive the deletion of their parent; both are `ON DELETE SET NULL` and both are deliberate. See section 4.

## 3. Table reference

### users

The account root. Every other table cascades from this one. It carries authentication state, the recovery-code hash backing the email-free password reset, the Stage 15 profile fields, and session tracking. (The former OTP machinery — `otp_code`, `otp_expiry`, `otp_attempts`, `pending_email` — was removed once signup verification and email-based reset were dropped; see revision `e1f2a3b4c5d6` in section 5.)

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `full_name` | String | not null |
| `email` | String | not null, **unique**, indexed |
| `hashed_password` | String | not null |
| `is_verified` | Boolean | not null, default `False` |
| `is_active` | Boolean | not null, default `True` |
| `recovery_code_hash` | String | nullable — bcrypt hash of the email-free password-reset recovery code (revision `d1e2f3a4b5c6`); null for accounts that predate the feature until they regenerate one |
| `job_title` | String | nullable |
| `linkedin_url` | String | nullable |
| `github_url` | String | nullable |
| `portfolio_url` | String | nullable |
| `avatar_key` | String | nullable — storage key of the profile photo |
| `last_login_at` | DateTime(tz) | nullable |
| `sessions_valid_from` | DateTime(tz) | nullable — tokens issued before this instant are rejected ("log out everywhere"); null means nothing has been revoked |
| `created_at` | DateTime(tz) | not null, server default `now()` |
| `updated_at` | DateTime(tz) | not null, server default `now()`, `onupdate` |

**Indexes:** `ix_users_id`, `ix_users_email` (unique). **Foreign keys:** none.

### resumes

One row per uploaded resume file. `file_path` holds the storage key rather than a filesystem path, and is what both `ResumeService.delete` and `AccountDeletionService._delete_files` hand to the storage backend. At most one resume per user may have `is_active` set; this is enforced in the service layer, not by a constraint.

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `user_id` | Integer | FK → `users.id`, not null, indexed *(model only — see §6)* |
| `resume_name` | String | not null |
| `file_name` | String | not null |
| `file_path` | String | not null — storage key |
| `file_size` | BigInteger | not null, default `0` — bytes; BigInteger is safe for large uploads |
| `file_type` | String | not null, default `""` — e.g. `pdf`, `docx` |
| `is_active` | Boolean | not null, default `False` |
| `created_at` | DateTime(tz) | not null — doubles as the API's `uploaded_at` |
| `updated_at` | DateTime(tz) | not null, `onupdate` |

**Indexes:** `ix_resumes_id`. **Foreign keys:** `user_id → users.id ON DELETE CASCADE`.

### job_descriptions

A job description the user pasted or uploaded. `requirements` caches the parsed requirements profile so a JD is parsed once and reused across every match against it.

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `user_id` | Integer | FK → `users.id`, not null, indexed |
| `company_name` | String | not null |
| `job_title` | String | not null |
| `jd_text` | Text | not null |
| `source` | String | not null, default `"paste"` — one of `paste`, `txt`, `pdf`, `docx` |
| `file_name` | String | nullable — null for pasted text |
| `requirements` | JSON | nullable — cached parsed requirements |
| `created_at` | DateTime(tz) | not null |

**Indexes:** `ix_job_descriptions_id`, `ix_job_descriptions_user_id`. **Foreign keys:** `user_id → users.id ON DELETE CASCADE`.

Note there is no `updated_at` on this table.

### jd_matches

The result of matching one resume against one job description. Re-matching the same pair upserts the existing row rather than appending, which is what the unique constraint enforces.

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `resume_id` | Integer | FK → `resumes.id`, not null, indexed |
| `jd_id` | Integer | FK → `job_descriptions.id`, not null, indexed |
| `match_score` | Integer | not null |
| `recommendation` | Text | nullable |
| `reason` | Text | nullable |
| `strengths` | JSON | nullable |
| `missing_skills` | JSON | nullable |
| `preparation` | JSON | nullable |
| `breakdown` | JSON | nullable — per-factor score evidence |
| `created_at` | DateTime(tz) | not null |
| `updated_at` | DateTime(tz) | not null, `onupdate` |

**Indexes:** `ix_jd_matches_id`, `ix_jd_matches_resume_id`, `ix_jd_matches_jd_id`. **Constraints:** `uq_jd_matches_resume_jd` unique on (`resume_id`, `jd_id`). **Foreign keys:** `resume_id → resumes.id ON DELETE CASCADE`, `jd_id → job_descriptions.id ON DELETE CASCADE`.

This table has no `user_id`. Ownership is reached through `resume_id`, which is why `AccountDeletionService` deletes matches via a subquery over the user's resumes rather than a direct filter.

### applications

The application tracker. `jd_id` is the optional link back to the job description the application came from; `match_score` and `recommendation` are a snapshot of the match evidence at apply time, so the tracker can show the original numbers without re-matching (and after the JD is gone).

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `user_id` | Integer | FK → `users.id`, not null, indexed |
| `jd_id` | Integer | FK → `job_descriptions.id`, **nullable**, indexed |
| `company_name` | String | not null |
| `job_title` | String | not null |
| `applied_date` | Date | not null |
| `status` | String | not null, default `"Applied"`, indexed |
| `job_link` | String | nullable |
| `notes` | Text | nullable |
| `match_score` | Integer | nullable — snapshot |
| `recommendation` | String | nullable — snapshot |
| `created_at` | DateTime(tz) | not null |
| `updated_at` | DateTime(tz) | not null, `onupdate` |

**Indexes:** `ix_applications_id`, `ix_applications_user_id`, `ix_applications_jd_id`, `ix_applications_status`. **Foreign keys:** `user_id → users.id ON DELETE CASCADE`, `jd_id → job_descriptions.id ON DELETE SET NULL`.

### email_contacts

Imported outreach contacts. `email` is indexed for fast duplicate detection during large imports rather than for lookup.

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `user_id` | Integer | FK → `users.id`, not null, indexed |
| `name` | String | not null |
| `email` | String | not null, indexed (not unique) |
| `company` | String | nullable |
| `job_title` | String | nullable |
| `phone` | String | nullable |
| `linkedin` | String | nullable |
| `notes` | Text | nullable |
| `status` | String | not null, default `"Not Mailed"`, indexed — one of `Not Mailed`, `Mailed`, `Failed`, `Invalid Email` |
| `created_at` | DateTime(tz) | not null — surfaced by the API as `imported_date` |
| `updated_at` | DateTime(tz) | not null, `onupdate` |

**Indexes:** `ix_email_contacts_id`, `ix_email_contacts_user_id`, `ix_email_contacts_email`, `ix_email_contacts_status`. **Foreign keys:** `user_id → users.id ON DELETE CASCADE`.

### email_templates

Exactly one outreach template per user, enforced both by the service layer and by a unique constraint on `user_id`. The `signature` rendered into every send lives here — deliberately, rather than in `settings`.

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `user_id` | Integer | FK → `users.id`, not null, **unique** (`uq_email_templates_user_id`), indexed *(index is model-only — see §6)* |
| `subject` | String | not null, default `""` |
| `body` | Text | not null, default `""` |
| `signature` | Text | nullable |
| `created_at` | DateTime(tz) | not null |
| `updated_at` | DateTime(tz) | not null, `onupdate` |

**Indexes:** `ix_email_templates_id`. **Foreign keys:** `user_id → users.id ON DELETE CASCADE`.

### settings

Per-user preferences, one row per user, created on first read. This table holds **only** the preferences with no other home. Deliberately absent, per the model docstring: daily email limit / send time / timezone (→ `email_campaign_configs`), email signature (→ `email_templates`), sender name (→ `email_campaign_configs`), and which resume is active (→ `resumes.is_active`).

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `user_id` | Integer | FK → `users.id`, not null, **unique** |
| `notify_email_verification` | Boolean | not null, default `True` |
| `notify_ats_complete` | Boolean | not null, default `True` |
| `notify_jd_match` | Boolean | not null, default `True` |
| `notify_campaign` | Boolean | not null, default `True` |
| `notify_application_reminders` | Boolean | not null, default `True` |
| `notify_product_updates` | Boolean | not null, default `True` |
| `auto_run_ats` | Boolean | not null, default `False` — score automatically after upload |
| `resume_sort_order` | String | not null, default `"newest"` — `newest`, `oldest`, `name_az`, `name_za` |
| `default_application_status` | String | not null, default `"Applied"` |
| `default_application_sort` | String | not null, default `"newest"` |
| `default_application_filter` | String | not null, default `"All"` |
| `created_at` | DateTime(tz) | not null |
| `updated_at` | DateTime(tz) | not null, `onupdate` |

**Indexes:** `ix_settings_id` (the unique constraint on `user_id` gives Postgres an implicit index). **Foreign keys:** `user_id → users.id ON DELETE CASCADE`.

### ats_reports

The **cached** ATS compatibility analysis — one row per resume, enforced by a unique constraint on `resume_id`. Analysing the same resume again overwrites its report, so no stale duplicates accumulate. There is no score column here; scoring lives in `ats_score_reports`. `resume_fingerprint` holds the storage key of the file the analysis came from, which changes whenever the file is replaced; that is the signal used to reuse the cache and skip re-parsing.

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `resume_id` | Integer | FK → `resumes.id`, not null, **unique** (`uq_ats_reports_resume_id`), indexed |
| `user_id` | Integer | FK → `users.id`, not null, indexed |
| `report` | JSON | not null — categorised checks + summary + extracted contact info |
| `resume_fingerprint` | String | nullable — storage key of the analysed file |
| `created_at` | DateTime(tz) | not null |
| `updated_at` | DateTime(tz) | not null, `onupdate` |

**Indexes:** `ix_ats_reports_id`, `ix_ats_reports_resume_id`, `ix_ats_reports_user_id`. **Foreign keys:** `resume_id → resumes.id ON DELETE CASCADE`, `user_id → users.id ON DELETE CASCADE`.

### ats_score_reports

The **append-only history** of scored reports. Every scoring run inserts a new row and previous reports are never overwritten, so users can see how their compatibility evolved. `score` and `grade` are denormalised out of `report` so history lists render without deserialising every blob. Contrast with `ats_reports`, which is a one-per-resume cache.

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `resume_id` | Integer | FK → `resumes.id`, not null, indexed (not unique) |
| `user_id` | Integer | FK → `users.id`, not null, indexed |
| `score` | Integer | not null — 0–100 |
| `grade` | String | not null — e.g. `Excellent`, `Good`, `Poor` |
| `resume_fingerprint` | String | nullable |
| `report` | JSON | not null |
| `created_at` | DateTime(tz) | not null |
| `updated_at` | DateTime(tz) | not null, `onupdate` |

**Indexes:** `ix_ats_score_reports_id`, `ix_ats_score_reports_resume_id`, `ix_ats_score_reports_user_id`. **Foreign keys:** `resume_id → resumes.id ON DELETE CASCADE`, `user_id → users.id ON DELETE CASCADE`.

The ORM relationship on `Resume` orders this collection by `created_at DESC`.

### email_campaign_configs

The scheduler and campaign configuration, one row per user (unique `user_id`). This is what the Stage 12 scheduler actually reads for send time, timezone and daily limit — and it is why the duplicate columns were dropped from `settings`.

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `user_id` | Integer | FK → `users.id`, not null, **unique** (`uq_email_campaign_configs_user_id`), indexed |
| `scheduler_enabled` | Boolean | not null, default `False` |
| `send_time` | String | not null, default `"09:00"` — `HH:MM` |
| `timezone` | String | not null, default `"UTC"` |
| `daily_limit` | Integer | not null, default `30` |
| `last_run_date` | Date | nullable — enforces one scheduled run per day |
| `paused` | Boolean | not null, default `False` |
| `sender_name` | String | nullable — display name outreach is sent as; null falls back to the provider's `MAIL_FROM` |
| `created_at` | DateTime(tz) | not null |
| `updated_at` | DateTime(tz) | not null, `onupdate` |

**Indexes:** `ix_email_campaign_configs_user_id`. **Foreign keys:** `user_id → users.id ON DELETE CASCADE`.

### campaigns

One row per campaign run, whether triggered by send-now, the scheduler, or a retry.

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `user_id` | Integer | FK → `users.id`, not null, indexed |
| `trigger` | String | not null, default `"send_now"` — `send_now`, `scheduled`, `retry` |
| `status` | String | not null, default `"running"`, indexed — `running`, `paused`, `stopped`, `completed` |
| `attempted` | Integer | not null, default `0` |
| `sent` | Integer | not null, default `0` |
| `failed` | Integer | not null, default `0` |
| `duration_seconds` | Float | nullable |
| `started_at` | DateTime(tz) | not null, server default `now()` |
| `finished_at` | DateTime(tz) | nullable |

**Indexes:** `ix_campaigns_user_id`, `ix_campaigns_status`. **Foreign keys:** `user_id → users.id ON DELETE CASCADE`.

### email_logs

One row per send attempt. Note that `contact_id` is nullable and `SET NULL`: the log survives the contact.

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | Integer | PK, indexed |
| `user_id` | Integer | FK → `users.id`, not null, indexed |
| `campaign_id` | Integer | FK → `campaigns.id`, nullable, indexed |
| `contact_id` | Integer | FK → `email_contacts.id`, nullable, **not indexed** (see §8) |
| `recipient` | String | not null — the address as sent to |
| `status` | String | not null — `sent`, `failed` |
| `failure_reason` | Text | nullable |
| `provider_response` | Text | nullable |
| `sent_at` | DateTime(tz) | not null, server default `now()`, indexed |

**Indexes:** `ix_email_logs_user_id`, `ix_email_logs_campaign_id`, `ix_email_logs_sent_at`. **Foreign keys:** `user_id → users.id ON DELETE CASCADE`, `campaign_id → campaigns.id ON DELETE CASCADE`, `contact_id → email_contacts.id ON DELETE SET NULL`.

`recipient` denormalises the address at send time, which is what makes the `SET NULL` on `contact_id` safe: the log still says who was emailed after the contact is deleted.

## 4. Cascade behaviour

This is the strongest part of the schema and the part most worth preserving. **Every foreign key in the database declares an explicit `ondelete`.** There are no defaults left implicit, which means the behaviour on delete is a property of the schema rather than of whichever code path happens to run.

### Deleting a user removes everything

All eleven direct `user_id` foreign keys are `ON DELETE CASCADE`, as are the resume- and JD-owned children (`ats_reports.resume_id`, `ats_score_reports.resume_id`, `jd_matches.resume_id`, `jd_matches.jd_id`, `email_logs.campaign_id`). Deleting a `users` row therefore removes every row that belongs to that user, transitively, in one statement — no orphans, no application-level sweep required.

### The two deliberate `SET NULL`s

Two foreign keys break the cascade on purpose. Both encode a product decision that would be silently lost if someone "tidied" them into `CASCADE`:

| Column | On parent delete | Why |
| --- | --- | --- |
| `applications.jd_id` | `SET NULL` | Deleting a job description must **not** delete the user's application history. The application keeps its `company_name`, `job_title`, `match_score` and `recommendation` snapshots, so the tracker still renders a complete row with the link back simply gone. |
| `email_logs.contact_id` | `SET NULL` | Deleting a contact must **not** erase the record that you emailed them. `recipient` is denormalised on the log, so the history stays readable and campaign counts stay correct. |

`AccountDeletionService._delete_job_descriptions` and `_delete_contacts` both rely on this, and both say so in their return messages ("Your applications were kept", "Campaign history was kept").

### ORM-level cascades

Separately from the database, the `User` relationships declare `cascade="all, delete-orphan"` — for `resumes`, `job_descriptions`, `applications`, `email_contacts`, `email_templates` and `settings`. `Resume` does the same for `jd_matches`, `ats_report` and `ats_score_reports`; `JobDescription` for `jd_matches`; `Campaign` for `logs`. These operate in the SQLAlchemy session, so they apply when objects are deleted through the ORM with the collection loaded. They overlap with, but do not replace, the database-level `ondelete` — the two are belt and braces.

### Why AccountDeletionService still deletes children explicitly

`AccountDeletionService.delete_account` does not simply delete the user and let the cascade do the work. It deletes every child table explicitly, in dependency order — `JDMatch` first (via a subquery over the user's resumes, since it has no `user_id`), then `EmailLog`, `Campaign`, `EmailCampaignConfig`, `EmailTemplate`, `EmailContact`, `Application`, `ATSScoreReport`, `ATSReport`, `JobDescription`, `Resume`, `Setting`, and finally the `User`.

The reason is documented in the method: **the foreign keys cascade, but not every database enforces them.** SQLite ignores foreign key constraints entirely unless `PRAGMA foreign_keys=ON` is set per connection, and the test suite's `conftest.py` builds its schema with `create_all` and never sets that pragma. So under test, relying on the cascade would leave every child row behind and the tests would pass anyway. Deleting explicitly makes the behaviour identical on both engines.

It also **deletes files before rows**, and this ordering is deliberate: `ON DELETE CASCADE` removes database rows, but nothing in the database knows about the resume and avatar blobs in object storage. Once the rows are gone, so is any record of which storage keys belonged to that user, and the blobs are orphaned forever. `_delete_files` therefore runs first, collecting `Resume.file_path` (the storage key) plus `user.avatar_key`, and swallows `StorageError` per key — a missing or unreadable file must not block a deletion the user explicitly asked for.

## 5. Migrations

Fourteen revisions, in chain order. The chain starts at `a114b1c3fb2d` and HEAD is `e1f2a3b4c5d6`.

| # | Revision | Summary |
| --- | --- | --- |
| 1 | `a114b1c3fb2d` — initial_migration | Creates the first eight tables: `users`, `applications`, `email_contacts`, `email_templates`, `job_descriptions`, `resumes`, `settings`, `jd_matches`. `users.email` is unique-indexed from the start; every FK already declares `ondelete='CASCADE'`. At this point `users` still has a plaintext `password` column and `settings` carries `daily_email_limit`, `send_time` and `timezone`. |
| 2 | `30c5cbe6d295` — add_authentication_columns_to_user | Replaces `users.password` with `hashed_password`, and adds `is_verified`, `is_active`, `otp_code`, `otp_expiry`, `otp_attempts`. |
| 3 | `c7d8e9f0a1b2` — add_file_metadata_to_resume | Adds `resumes.file_size` (BigInteger) and `file_type`, with `server_default`s so the columns can be `NOT NULL` on existing rows, then drops both defaults now that the rows are backfilled — the app always supplies these on insert. **This is the revision that cannot run on SQLite** (see §7). |
| 4 | `d8e9f0a1b2c3` — add_ats_reports_table | Creates `ats_reports`: the one-cached-report-per-resume analysis table, with `uq_ats_reports_resume_id` and indexes on `id`, `resume_id`, `user_id`. No score column — scoring arrives in the next stage. |
| 5 | `e9f0a1b2c3d4` — add_ats_score_reports_and_fingerprint | Adds `ats_reports.resume_fingerprint` (the cache-reuse signal), and creates the append-only `ats_score_reports` history table with denormalised `score`/`grade`. |
| 6 | `f0a1b2c3d4e5` — add_jd_matching_fields | Adds `job_descriptions.source` / `file_name` / `requirements` (dropping `source`'s temporary default after backfill) and `ix_job_descriptions_user_id`; adds `jd_matches.breakdown` and `updated_at`, indexes on `resume_id` and `jd_id`, and the **`uq_jd_matches_resume_jd`** unique constraint on (`resume_id`, `jd_id`). |
| 7 | `a1b2c3d4e5f6` — add_jd_id_to_applications | Adds the nullable `applications.jd_id` with `fk_applications_jd_id … ON DELETE SET NULL`, plus `ix_applications_user_id` and `ix_applications_jd_id`. |
| 8 | `b2c3d4e5f6a7` — add_application_tracker_fields | Adds `applications.notes`, `match_score`, `recommendation` (the match snapshot) and `ix_applications_status`. |
| 9 | `c3d4e5f6a7b8` — add_contact_management_fields | Adds `email_contacts.phone`, `linkedin`, `notes`, `updated_at`; backfills `status` with `UPDATE … WHERE status IS NULL` and then makes it `NOT NULL` with a `'Not Mailed'` default; adds indexes on `user_id`, `email`, `status`. |
| 10 | `d4e5f6a7b8c9` — add_cold_email_campaign | Adds `email_templates.signature` and `created_at` plus `uq_email_templates_user_id`; creates `email_campaign_configs`, `campaigns` and `email_logs` with their indexes and the `contact_id … ON DELETE SET NULL` foreign key. |
| 11 | `a2b3c4d5e6f7` — add_settings_and_user_preferences | Adds the profile and session columns to `users` (`pending_email`, `job_title`, `linkedin_url`, `github_url`, `portfolio_url`, `avatar_key`, `last_login_at`, `sessions_valid_from`), adds `email_campaign_configs.sender_name`, and rebuilds `settings` into a real preferences table. |
| 12 | `d1e2f3a4b5c6` — add_recovery_code_to_user | Adds the nullable `users.recovery_code_hash` (bcrypt hash of the recovery code) that backs the email-free password reset. Nullable so it applies to existing rows; accounts predating the feature regenerate a code from a logged-in session. |
| 13 | `d2e3f4a5b6c7` — add_gmail_accounts | Creates `gmail_accounts` (one per user, `uq_gmail_accounts_user_id`, `ix_gmail_accounts_user_id`, `user_id … ON DELETE CASCADE`) holding the encrypted OAuth tokens used to send cold email from the user's own Gmail. |
| 14 | `e1f2a3b4c5d6` — drop_unused_otp_columns_from_user (**HEAD**) | Drops the now-unused `users.otp_code`, `otp_expiry`, `otp_attempts` and `pending_email`. The OTP-based signup verification and email-based password reset were removed (reset is recovery-code based; email change is a single immediate step), leaving these columns with no reader or writer. `is_verified` is kept — it is still set and returned by the user API. `downgrade()` re-adds all four. |

### Why HEAD drops three `settings` columns

`a2b3c4d5e6f7` deliberately **drops `settings.daily_email_limit`, `settings.send_time` and `settings.timezone`**. This is not a cleanup oversight — it is the point of the revision, and both the migration docstring and the `Setting` model docstring explain it. Those three columns duplicated `email_campaign_configs`, which is what the Stage 12 scheduler actually reads. Nothing ever read the copies in `settings`. Two sources of truth for one setting is exactly how they drift apart and how a user ends up with a send time the scheduler ignores, so the duplicates were removed rather than kept "just in case". The `downgrade()` re-adds them with `server_default`s.

The new preference columns are added `NOT NULL` **with** a `server_default` so they can be applied to tables that already have rows; the model supplies the same defaults for new rows.

## 6. Known drift between models and migrations

Because tests and development build the schema with `create_all` **from the models**, anything present in a model but missing from the migration chain is invisible locally and correct in every test — and simply absent from production, where Alembic built the tables. This is the failure mode the `create_all` split creates, and it is worth checking deliberately rather than trusting.

The following exist in the models but in **no** migration:

| Model declaration | Status on a migrated database | Impact |
| --- | --- | --- |
| `Resume.user_id` — `index=True` | **Missing.** No migration ever creates `ix_resumes_user_id`. | Real. Every resume list query filters on `user_id` and does a sequential scan in production while being indexed in tests. |
| `EmailTemplate.user_id` — `index=True` | **Missing as an index.** `d4e5f6a7b8c9` creates the `uq_email_templates_user_id` *unique constraint*, so uniqueness is enforced and Postgres backs it with an implicit unique index. The separate `ix_email_templates_user_id` index the model asks for does not exist. | Negligible — the unique constraint's implicit index serves the same lookups. The correctness-critical half (uniqueness) is present. |
| `id = Column(..., index=True)` on `email_campaign_configs`, `campaigns`, `email_logs` | **Missing.** `d4e5f6a7b8c9` creates no `ix_*_id` for these three, unlike earlier tables. | Benign. The primary key is already indexed; the model's extra index would be redundant. |

Two items commonly listed as drift are **not** drift, and were verified against the migration files directly:

- **`uq_jd_matches_resume_jd`** — the `UniqueConstraint("resume_id", "jd_id")` on `JDMatch` **is** created, by revision `f0a1b2c3d4e5`. Production enforces one match per (resume, JD), and the upsert path is safe.
- **`email_contacts.status` nullability** — the initial migration does create it `nullable=True`, but revision `c3d4e5f6a7b8` backfills nulls and then alters the column to `nullable=False` with a `'Not Mailed'` server default, matching the model. There is no live nullability mismatch.

The one genuine correctness-affecting gap is therefore `resumes.user_id`, and it is a performance gap rather than a data-integrity one. It should be closed with a migration that adds `ix_resumes_user_id` — ideally as the composite index described in §8.

**Why this class of bug hides.** A missing index or a looser nullability never fails a test, because the test database was built from the models and has the index. It also never fails development, for the same reason. It only exists on a database that Alembic built, and it surfaces as a slow query under production data volume or as an integrity error on production data shapes — the two places with the least useful feedback. The only reliable check is to diff the models against the migration chain by hand, or to autogenerate a revision against a migrated database and inspect what Alembic thinks is missing.

## 7. Gotchas for anyone working here

**The migrations target Postgres and fail on SQLite.** Revision `c7d8e9f0a1b2` calls `op.alter_column('resumes', 'file_size', server_default=None)`, which Alembic renders as `ALTER TABLE … ALTER COLUMN … DROP DEFAULT`. SQLite's `ALTER TABLE` supports no such thing and the migration aborts. Several later revisions also use `sa.text('now()')`, which is Postgres syntax. The practical consequence is that **you cannot validate the chain end-to-end locally against SQLite** — `alembic upgrade head` on a SQLite file will not get past revision 3. To test a single revision, build the preceding schema by hand (or restore a Postgres dump) and run just that revision against it. Running the whole chain requires a real Postgres.

**Use `sa.true()` / `sa.false()` for boolean server defaults.** They render per-dialect: `true`/`false` on Postgres, `1`/`0` on SQLite. A literal `sa.text('1')` is **rejected by Postgres** for a boolean column — the type is not implicitly cast — so a default that works on SQLite will break the deploy. `a2b3c4d5e6f7` and `d4e5f6a7b8c9` both do this correctly and `a2b3c4d5e6f7` carries a comment saying why; follow that pattern.

**The tests never exercise the migrations at all.** `tests/suite/conftest.py` builds its schema with `Base.metadata.create_all(bind=_engine)`. No test runs `alembic upgrade head`, and given the previous point, none could without a Postgres instance. This means **a broken migration passes CI and fails on deploy** — the test suite tells you the models are consistent with themselves, and nothing more. Treat every migration as unverified code until it has been run against a real Postgres, and prefer deploying to a staging database before production.

**SQLite does not enforce foreign keys under test.** The pragma is never set, so no `ON DELETE CASCADE` or `SET NULL` in this schema actually fires in the test suite. A test asserting that children disappear when a parent is deleted is passing because `AccountDeletionService` deletes them explicitly, not because the cascade works. Cascade behaviour itself can only be verified against Postgres.

**`jd_matches` has no `user_id`.** Ownership is only reachable through `resume_id`. Any query, deletion, or authorisation check on matches must join or subquery through `resumes` — filtering by a nonexistent `user_id` will not fail loudly, it will simply be a column that is not there.

## 8. Missing indexes

The schema indexes foreign keys and filter columns well, but it indexes almost nothing that gets **sorted** on. Every list endpoint in the app filters by `user_id` and then orders by a timestamp — and in each case that timestamp column is unindexed:

| Table | Sorted on | Indexed? |
| --- | --- | --- |
| `applications` | `applied_date` | No |
| `resumes` | `created_at` | No |
| `job_descriptions` | `created_at` | No |
| `ats_score_reports` | `created_at` | No |
| `campaigns` | `started_at` | No |
| `email_contacts` | `created_at` | No |

Postgres can use the single-column `user_id` index to find a user's rows, but it must then sort the whole result set in memory on every request. At a few hundred rows per user this is invisible; it degrades steadily with volume, and it degrades on the endpoints users hit most.

**The right shape is a composite index on `(user_id, <sort column> DESC)`.** That lets a single index satisfy both the filter and the ordering, so the query becomes an index range scan with no sort step, and it makes `LIMIT`-ed first pages effectively constant-time. A composite index on `(user_id, created_at DESC)` also serves plain `user_id` lookups — the leading column is usable on its own — so it can replace the existing single-column index rather than being added alongside it. For `resumes` this would close the §6 drift and the missing sort index in one migration.

Two more worth noting:

- **`email_logs.contact_id` is an unindexed foreign key with `ON DELETE SET NULL`.** This is the costly combination: every delete of an `email_contacts` row makes Postgres scan the whole of `email_logs` to find the rows to null out, because there is no index to find them by. `email_logs` is the fastest-growing table in the schema and contact deletion is a bulk operation (`_delete_contacts` deletes every contact a user has in one statement), so this scan is proportional to total log volume and runs per delete. An index on `contact_id` would fix it. The other two FKs on this table (`user_id`, `campaign_id`) are already indexed.
- **`applications.status` and `email_contacts.status` are indexed** but are low-cardinality (four or five distinct values). They are only selective in combination with `user_id`, so `(user_id, status)` would serve the tracker's filtered views better than the standalone index does.
