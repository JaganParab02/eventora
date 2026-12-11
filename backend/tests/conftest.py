from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from app.db import ROOT, database_url


@pytest.fixture(scope="session")
def migrated_engine():
    # Each run owns one fresh schema, visible to independent pooled connections.
    schema = "test_" + uuid4().hex
    engine = create_engine(
        database_url(testing=True), hide_parameters=True,
        connect_args={"options": f"-c search_path={schema} -c timezone=UTC"},
    )
    created = False
    try:
        with engine.begin() as conn:
            identity = conn.execute(text("select current_database(), current_user")).one()
            if tuple(identity) != ("eventora_test", "eventora_test"):
                raise RuntimeError("Refusing to migrate an unexpected test target")
            conn.exec_driver_sql(f"CREATE SCHEMA {schema}")
        created = True
        cfg = Config(str(ROOT / "backend/alembic.ini"))
        with engine.begin() as conn:
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "head")
            command.upgrade(cfg, "head")
        yield engine
    finally:
        if created:
            with engine.begin() as conn:
                conn.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        engine.dispose()


@pytest.fixture
def db(migrated_engine):
    yield migrated_engine
    with migrated_engine.begin() as conn:
        tables = set(inspect(conn).get_table_names())
        owned = sorted(tables.intersection({"users", "events", "bookings"}))
        if owned:
            conn.exec_driver_sql("TRUNCATE " + ", ".join(owned))
