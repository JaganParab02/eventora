from alembic import context
from sqlalchemy import text

from app.db import development_engine
from app.models import Base


def migrate(connection):
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


supplied_connection = context.config.attributes.get("connection")
if supplied_connection is not None:
    migrate(supplied_connection)
else:
    with development_engine().begin() as connection:
        identity = connection.execute(text("select current_database(), current_user")).one()
        if tuple(identity) != ("eventora", "eventora_dev"):
            raise RuntimeError("Unexpected development database identity")
        migrate(connection)
