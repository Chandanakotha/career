# Testing checklist

Two halves: what is **automated** (and therefore re-verified on every run), and
what still needs a **human** because it cannot be driven from this environment.

Stage 16 was explicit that browser, device, and screen-reader testing were in
scope. They were not performed — there were no browsers, devices, or assistive
tech available to drive, and marking them done would have been a false report.
They are listed below as genuinely outstanding.

---

## Automated

```bash
cd backend && ./venv/bin/python tests/run_all.py    # pytest suite + 11 stage scripts
cd frontend && npm test
```

### Backend — pytest (`tests/suite/`)

| Area | File | Covers |
| --- | --- | --- |
| Auth security | `test_auth_security.py` | verify-email bypass, reset-password session revocation, deactivated accounts, expired/wrong OTP, OTP generation, production config guard |
| Rate limiting | `test_rate_limit.py` | login throttling, OTP brute-force bounds, per-endpoint isolation, counter memory bound |
| Health | `test_health.py` | liveness, readiness 503, dependency report, no internal leakage, log exclusion |
| Logging | `test_logging.py` | JSON/text formatting, redaction, OTP not logged in production, request id + timing |
| Errors | `test_error_handling.py` | error shape, request id correlation, validation flattening, unhandled 500s, CORS allowlist |

Security regressions only: `./venv/bin/python -m pytest tests/suite -m security`

### Backend — Stage 1-15 verification scripts

`tests/test_*_stage<N>.py` — one per stage, covering resume management, ATS
compatibility and scoring, JD matching and analysis, the application tracker,
contacts, cold email, dashboard, analytics, and settings. Run one per process.

### Frontend — Vitest

| Area | File |
| --- | --- |
| Protected routes | `src/components/ProtectedRoute.test.jsx` |
| Auth API client | `src/services/authService.test.js` |
| Login form | `src/pages/Login.test.jsx` |
| Signup accessibility | `src/pages/Signup.a11y.test.jsx` |

Coverage is thin — there are no tests for the dashboard, analytics, contacts, or
email UIs. See [known-limitations.md](known-limitations.md#testing).

---

## Manual — still outstanding

### Browsers

Verify each flow in Chrome, Edge, Firefox, Safari, and at least one mobile
browser (iOS Safari, Chrome Android). The app uses no exotic APIs and Vite
targets baseline-modern browsers, so this is expected to pass — but it is
unverified.

- [ ] Signup → OTP verification → dashboard
- [ ] Login, logout, refresh-while-logged-in (the token check must not bounce you
      to `/login`)
- [ ] Resume upload (PDF and DOCX), preview, download
- [ ] ATS analysis and PDF report download
- [ ] JD upload, matching, analysis
- [ ] Application tracker: create, status change, search, filter, sort, paginate
- [ ] Contact import (CSV **and** XLSX) and export
- [ ] Cold email: template, schedule, send, retry, logs
- [ ] Dashboard and analytics render; export works

### Responsive

- [ ] Mobile (375px) — no horizontal scroll, tap targets reachable
- [ ] Tablet (768px)
- [ ] Desktop (1280px)
- [ ] Large (1920px+) — layout doesn't stretch unusably wide
- [ ] Charts (hand-rolled SVG) scale correctly at each width

### Accessibility

- [ ] Keyboard-only: every flow completable, focus order sensible, focus visible
- [ ] Screen reader (VoiceOver or NVDA) — **expect failures**: 22 form labels
      across 9 files are still unassociated, so their captions are not announced.
      See [known-limitations.md](known-limitations.md#accessibility).
- [ ] Colour contrast meets WCAG AA (unmeasured)
- [ ] Dialogs trap focus and restore it on close

### Error and edge cases

- [ ] Backend down → frontend degrades gracefully rather than hanging
- [ ] Expired token → redirected to login, not stuck
- [ ] Upload an oversized file → clear 413, not a crash
- [ ] Upload a `.pdf` that isn't a PDF → rejected by magic-byte check
- [ ] Rate limit hit → 429 surfaces a usable message with `Retry-After`
- [ ] Empty states render for every list (no resumes, no applications, no
      contacts)

### Pre-deploy

- [ ] `Settings.validate()` passes with the real production `.env`
- [ ] `alembic upgrade head` applies cleanly to a copy of the production database
- [ ] `/health/ready` returns 503 when the database is stopped
- [ ] A `pg_dump` has been restored into a scratch database and verified — a
      backup is not a backup until a restore has been rehearsed
- [ ] Uploads survive a redeploy (see the storage blocker in
      [known-limitations.md](known-limitations.md#stage-17-blockers))
