"""Settings repository (Stage 15).

Row access for the per-user :class:`Setting` preferences row. Like every other
repository here, all queries are scoped by ``user_id``.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.setting import Setting


class SettingsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> Setting | None:
        return self.db.query(Setting).filter(Setting.user_id == user_id).first()

    def get_or_create(self, user_id: int) -> Setting:
        """Return the user's preferences row, creating it with model defaults.

        Preferences are created lazily on first read rather than at signup, so
        users created before Stage 15 get a row the first time they need one.
        """
        row = self.get(user_id)
        if row is None:
            row = Setting(user_id=user_id)
            self.db.add(row)
            self.db.flush()
        return row

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, row: Setting) -> None:
        self.db.refresh(row)
