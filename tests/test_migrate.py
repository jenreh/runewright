"""The command that upgrades the database of Runewright alone."""

import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from runewright_app.migrate import rename_role

POSTGRES_URL = "RUN_TEST_DATABASE_URL"


@pytest.mark.skipif(
    not os.environ.get(POSTGRES_URL), reason=f"{POSTGRES_URL} is not set"
)
def test_people_keep_their_role_under_its_new_name() -> None:
    engine = create_engine(os.environ[POSTGRES_URL], poolclass=StaticPool)
    with engine.begin() as connection:
        # A temporary table is found before one with the same name that is not.
        connection.execute(text("CREATE TEMP TABLE auth_users (roles varchar[])"))
        connection.execute(
            text("INSERT INTO auth_users VALUES ('{project_manager,other}'), ('{x}')")
        )

    rename_role(engine)

    with engine.connect() as connection:
        roles = connection.scalars(text("SELECT roles FROM auth_users")).all()
    assert sorted(roles) == [["runewright_project_manager", "other"], ["x"]]
