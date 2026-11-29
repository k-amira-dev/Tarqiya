"""Shared test setup. pytest loads this file automatically: the fixtures defined here (`auth_db`, `app_env`) can be
used by any test just by naming them as a parameter.
"""
import importlib

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from tarqiya.db.base import Base
from tarqiya.db.models import AUTH_TABLES, SQLITE_TABLES

# The development switch that ignores the submission window must never leak into a test: this runs before EVERY test
# and turns it off, even if a developer has it switched on in their own .env file.
@pytest.fixture(autouse=True)
def submission_window_rule_on(monkeypatch):
    import tarqiya.rules.eligibility as rules
    monkeypatch.setattr(rules, "DEV_IGNORE_SUBMISSION_WINDOW", False)


# Evidence files are always encrypted, so every test gets a throw-away key (never a real one).
@pytest.fixture(autouse=True)
def document_key(monkeypatch):
    import base64

    from tarqiya import config
    monkeypatch.setattr(config, "DOCUMENT_ENCRYPTION_KEY", base64.urlsafe_b64encode(b"k" * 32).decode())
    monkeypatch.setattr(config, "AUDIT_HMAC_KEY", "test-audit-key")


# The password given to every seeded test account in these tests.
TEST_PASSWORD = "test-pass"


# A tiny in-memory SQLite database holding only the login tables, for the fastest tests.
@pytest.fixture
def auth_db():
    """In-memory SQLite with only the login tables (portable types)."""
    engine = create_engine("sqlite://")
    # Create the tables on SQLite. Only SQLITE_TABLES can be created there (see db/models/__init__.py), which is why
    # the tests need no PostgreSQL.
    Base.metadata.create_all(engine, tables=AUTH_TABLES)
    with Session(engine) as s:
        yield s


# THE MAIN TEST FIXTURE. Each test that asks for `app_env` gets its own temporary database file, filled with the
# reference data and test accounts, and every module that holds the database connection is re-pointed at it.
@pytest.fixture
def app_env(tmp_path, monkeypatch):
    """A seeded SQLite database file, with every module that holds the engine re-bound to it."""
    # Point the app at a throw-away SQLite file inside pytest's temporary folder, and send uploaded files there too.
    # `monkeypatch` undoes this after the test.
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'app.db'}")
    monkeypatch.setenv("EVIDENCE_DIR", str(tmp_path / "evidence"))
    # These imports are done INSIDE the fixture, after the environment variables are set, so the modules read the
    # test settings.
    import tarqiya.config
    import tarqiya.db.seed
    import tarqiya.db.session
    import tarqiya.ui.auth
    import tarqiya.ui.cache
    import tarqiya.ui.shell
    import tarqiya.ui.views.dashboard
    import tarqiya.ui.views.reviews
    import tarqiya.ui.views.section0
    import tarqiya.ui.views.section1
    import tarqiya.ui.views.section2
    import tarqiya.ui.views.section3
    import tarqiya.ui.views.section4
    import tarqiya.ui.views.section5
    import tarqiya.ui.views.section6
    import tarqiya.ui.views.section7
    import tarqiya.ui.views.section8
    import tarqiya.ui.views.section9
    import tarqiya.ui.views.section10
    import tarqiya.ui.views.section11
    # Reload every module that created its database connection at import time, so they all use the test database
    # instead of the real one.
    for mod in (tarqiya.config, tarqiya.db.session, tarqiya.db.seed, tarqiya.ui.cache, tarqiya.ui.auth,
                tarqiya.ui.views.dashboard, tarqiya.ui.views.reviews, tarqiya.ui.views.section0,
                tarqiya.ui.views.section1,
                tarqiya.ui.views.section2, tarqiya.ui.views.section3, tarqiya.ui.views.section4,
                tarqiya.ui.views.section5, tarqiya.ui.views.section6, tarqiya.ui.views.section7,
                tarqiya.ui.views.section8, tarqiya.ui.views.section9, tarqiya.ui.views.section10,
                tarqiya.ui.views.section11, tarqiya.ui.shell):
        importlib.reload(mod)
    Base.metadata.create_all(tarqiya.db.session.engine, tables=SQLITE_TABLES)
    # Load the starting data: test colleges, departments and accounts, then the policy thresholds, rubrics and
    # dropdown lists.
    with tarqiya.db.session.session_scope() as s:
        tarqiya.db.seed.seed_org_and_users(s, TEST_PASSWORD)
        tarqiya.db.seed.seed_reference(s)
    return tarqiya.db.session
