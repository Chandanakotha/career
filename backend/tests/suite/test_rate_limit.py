"""Rate limiting on the unauthenticated auth surface."""

from __future__ import annotations

import pytest

from app.middleware.rate_limit import RateLimiter, _counter, reset_rate_limits
from tests.suite.constants import TEST_PASSWORD


@pytest.mark.security
class TestAuthRateLimits:
    def test_repeated_bad_logins_are_eventually_blocked(self, client, make_user):
        make_user(email="user@example.com")
        payload = {"email": "user@example.com", "password": "wrong-password"}

        statuses = [client.post("/api/auth/login", json=payload).status_code for _ in range(15)]

        assert 401 in statuses, "expected failed logins before the limit engaged"
        assert 429 in statuses, "login was not rate limited at all"
        # Once blocked, it must stay blocked within the window.
        assert statuses[-1] == 429

    def test_blocked_response_carries_retry_after(self, client, make_user):
        make_user(email="user@example.com")
        payload = {"email": "user@example.com", "password": "wrong-password"}

        response = None
        for _ in range(15):
            response = client.post("/api/auth/login", json=payload)
            if response.status_code == 429:
                break

        assert response.status_code == 429
        assert response.headers["Retry-After"].isdigit()

    def test_recovery_code_brute_force_is_bounded(self, client, make_user, db):
        """Recovery-code guessing must be finite.

        There is deliberately no per-user attempt lock (the code is ~80-bit, and a
        lock would let an attacker grief a victim), so the per-IP rate limiter is
        what bounds brute force over the code space.
        """
        from app.utils.security import hash_recovery_code

        user = make_user(email="victim@example.com")
        user.recovery_code_hash = hash_recovery_code("AAAA-BBBB-CCCC-DDDD")
        db.commit()

        guesses = [
            client.post(
                "/api/auth/recovery/verify",
                json={
                    "email": "victim@example.com",
                    "recovery_code": f"ZZZZ-ZZZZ-{n:04d}-ZZZZ",
                },
            ).status_code
            for n in range(20)
        ]

        assert 429 in guesses, "recovery-code guessing was not rate limited"

    def test_limits_are_per_endpoint(self, client, make_user):
        """Exhausting /login must not lock the user out of the recovery flow."""
        make_user(email="user@example.com")

        for _ in range(15):
            client.post(
                "/api/auth/login",
                json={"email": "user@example.com", "password": "wrong-password"},
            )

        response = client.post(
            "/api/auth/recovery/verify",
            json={"email": "user@example.com", "recovery_code": "AAAA-BBBB-CCCC-DDDD"},
        )
        assert response.status_code != 429

    def test_successful_login_still_works_under_the_limit(self, client, make_user):
        make_user(email="user@example.com")
        response = client.post(
            "/api/auth/login",
            json={"email": "user@example.com", "password": TEST_PASSWORD},
        )
        assert response.status_code == 200


class TestRateLimiterUnit:
    def test_counter_resets_after_the_window(self):
        reset_rate_limits()
        # window_seconds=0 makes every hit start a fresh window.
        assert _counter.hit("k", 0) == 1
        assert _counter.hit("k", 0) == 1

    def test_counter_accumulates_within_the_window(self):
        reset_rate_limits()
        counts = [_counter.hit("k", 300) for _ in range(3)]
        assert counts == [1, 2, 3]

    def test_distinct_keys_do_not_share_a_budget(self):
        reset_rate_limits()
        assert _counter.hit("a", 300) == 1
        assert _counter.hit("b", 300) == 1

    def test_sweep_bounds_memory(self):
        """The counter dict must not grow one entry per IP forever.

        Otherwise an attacker rotating X-Forwarded-For turns the limiter itself
        into a memory-exhaustion vector.
        """
        reset_rate_limits()
        for n in range(10_050):
            _counter.hit(f"key-{n}", 0)
        assert len(_counter._counts) < 10_050

    @pytest.mark.anyio
    async def test_disabled_limiter_is_a_no_op(self, monkeypatch):
        from app.core.config import settings

        monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", False)
        limiter = RateLimiter(times=1, seconds=300)

        class _Req:
            url = type("U", (), {"path": "/x"})()
            headers: dict = {}
            client = type("C", (), {"host": "1.2.3.4"})()

        # Far beyond the budget; must never raise while disabled.
        for _ in range(5):
            await limiter(_Req())
