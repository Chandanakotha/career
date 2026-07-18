## What & why

<!-- What does this change and why. Link the issue it closes: Closes #123 -->

## How it was tested

<!-- Commands run and what you observed. -->
- [ ] `cd backend && ./venv/bin/python tests/run_all.py`
- [ ] `cd frontend && npm run lint && npm test && npm run build`
- [ ] Migrations checked against Postgres (`alembic upgrade head`) if this touches the schema

## Checklist

- [ ] No secrets, tokens, or `.env` values committed
- [ ] Docs updated if behaviour or configuration changed
- [ ] Follows the layering in `CONTRIBUTING.md` (routes → services → repositories)
