import click

from app.db import development_engine


@click.group()
def cli():
    """Local Eventora database administration."""


if __name__ == "__main__":
    cli()
