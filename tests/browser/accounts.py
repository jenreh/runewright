"""Create the accounts and a model for the browser tests in an empty database.

The tests start this in its own process, which has the settings of the test app.
"""

import asyncio
import sys

from appkit_auth.users import UserCreate
from appkit_auth.wiring import get_user_service
from runewright_models import ModelService

from tests.support.runs import OWN

from runewright_app.alone import configure

ADMINISTRATOR = "Ada"


async def create(password: str, *names: str) -> None:
    for name in names:
        await get_user_service().create(
            UserCreate(
                name=name,
                email=f"{name.lower()}@example.test",
                password=password,
                is_verified=True,
                is_admin=name == ADMINISTRATOR,
            )
        )
    await ModelService().save(OWN)


if __name__ == "__main__":
    configure()
    # The password comes from standard input, so no list of processes shows it.
    asyncio.run(create(sys.stdin.readline().strip(), *sys.argv[1:]))
