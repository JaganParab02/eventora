import warnings
from getpass import GetPassWarning

import click
from argon2 import PasswordHasher
from email_validator import EmailNotValidError, validate_email
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import development_engine
from app.models import User


@click.group()
def cli():
    """Local Eventora database administration."""


@cli.command()
@click.option("--name", required=True)
@click.option("--email", required=True)
def create_admin(name, email):
    """Create a new administrator in the configured development database."""
    name = name.strip()
    if not name:
        raise click.ClickException("Name is required.")
    try:
        email = validate_email(email.strip(), check_deliverability=False).normalized
    except EmailNotValidError:
        raise click.ClickException("Enter a valid email address.") from None

    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        try:
            password = click.prompt("Password", hide_input=True, confirmation_prompt=True)
        except GetPassWarning:
            raise click.ClickException("Use a terminal that supports hidden input.") from None
    if len(password) < 12:
        raise click.ClickException("Use at least 12 characters for the password.")

    admin = User(name=name, email=email, role="admin", password_hash=PasswordHasher().hash(password))
    try:
        with Session(development_engine()) as session, session.begin():
            session.add(admin)
    except IntegrityError as error:
        if getattr(error.orig, "sqlstate", None) == "23505":
            raise click.ClickException("An account with this email already exists.") from None
        raise click.ClickException("Database rejected the account.") from None
    except SQLAlchemyError:
        raise click.ClickException("Could not save the account.") from None
    click.echo("Administrator created.")


if __name__ == "__main__":
    cli()
