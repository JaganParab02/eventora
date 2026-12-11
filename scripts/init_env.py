"""Create Compose credentials without replacing an existing local configuration."""

from pathlib import Path
from secrets import token_urlsafe

destination = Path(__file__).resolve().parents[1] / ".env"
with destination.open("x", encoding="utf-8") as output:
    for name in ("DEV_DB_PASSWORD", "TEST_DB_PASSWORD", "JWT_SECRET"):
        output.write(f"{name}={token_urlsafe(32)}\n")
