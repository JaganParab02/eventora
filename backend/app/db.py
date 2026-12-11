import os
from functools import lru_cache
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[2]


def database_url(*, testing=False):
    settings = {**dotenv_values(ROOT / ".env"), **os.environ}
    key = "TEST_DB_PASSWORD" if testing else "DEV_DB_PASSWORD"
    if not settings.get(key):
        raise ValueError(f"Missing {key}")
    if testing and settings[key] == settings.get("DEV_DB_PASSWORD"):
        raise ValueError("Development and test credentials must be distinct")
    return URL.create(
        "postgresql+psycopg",
        username="eventora_test" if testing else "eventora_dev",
        password=settings[key],
        host="127.0.0.1",
        port=5434 if testing else int(settings.get("DEV_DB_PORT", 15433)),
        database="eventora_test" if testing else "eventora",
    )


@lru_cache
def development_engine():
    return create_engine(database_url(), hide_parameters=True, pool_pre_ping=True,
                         connect_args={"options": "-c timezone=UTC"})


def get_session():
    with Session(development_engine()) as session:
        yield session
