from secrets import token_urlsafe

import pytest
from argon2 import PasswordHasher
from click.testing import CliRunner
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import cli as module
from app.models import User


@pytest.fixture
def run_cli(db, monkeypatch):
    monkeypatch.setattr(module, "development_engine", lambda: db)
    return CliRunner().invoke


def test_explicit_admin_command_stores_only_argon2(run_cli, db):
    secret = token_urlsafe(24)
    args = ["create-admin", "--name", " Operator ", "--email", " OP@example.org "]
    result = run_cli(module.cli, args, input=f"{secret}\n{secret}\n")
    assert result.exit_code == 0, result.output
    with Session(db) as session:
        admin = session.scalars(select(User)).one()
        assert (admin.name, admin.email, admin.role) == ("Operator", "op@example.org", "admin")
        assert admin.password_hash.startswith("$argon2id$")
        assert PasswordHasher().verify(admin.password_hash, secret)
        assert admin.password_hash not in result.output and secret not in result.output
    duplicate = run_cli(module.cli, args, input=f"{secret}\n{secret}\n")
    assert duplicate.exit_code != 0 and "already exists" in duplicate.output
    assert secret not in duplicate.output and "$argon2" not in duplicate.output


@pytest.mark.parametrize("name,email,password", [
    (" ", "op@example.org", "long-enough-fixture"),
    ("Operator", "invalid-address", "long-enough-fixture"),
    ("Operator", "op@example.org", "short"),
])
def test_invalid_admin_is_never_created(run_cli, db, name, email, password):
    result = run_cli(module.cli, ["create-admin", "--name", name, "--email", email],
                     input=f"{password}\n{password}\n")
    assert result.exit_code != 0
    with Session(db) as session:
        assert session.scalars(select(User)).all() == []
    assert password not in result.output
