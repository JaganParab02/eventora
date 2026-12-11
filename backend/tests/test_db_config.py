import pytest

from app.db import database_url


def test_test_database_rejects_shared_credentials(monkeypatch):
    monkeypatch.setenv("TEST_DB_PASSWORD", "same-test-value")
    monkeypatch.setenv("DEV_DB_PASSWORD", "same-test-value")
    with pytest.raises(ValueError, match="distinct"):
        database_url(testing=True)


def test_test_password_is_required(monkeypatch):
    monkeypatch.setenv("TEST_DB_PASSWORD", "")
    with pytest.raises(ValueError, match="TEST_DB_PASSWORD"):
        database_url(testing=True)
