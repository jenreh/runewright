"""Start the app with an empty database, and sign in invented people."""

import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pytest
from cryptography.fernet import Fernet
from playwright.sync_api import BrowserContext, Page

_IMAGE = "pgvector/pgvector:1.0.0-pg19-trixie"
_PEOPLE = ("Jo", "Lena", "Aiko", "Ada")
_START_SECONDS = 180
_STEP_MS = 5000

type Settings = dict[str, str]


def _run(*command: str, settings: Settings, text: str = "") -> str:
    done = subprocess.run(  # noqa: S603
        command, env=settings, input=text, capture_output=True, text=True, check=False
    )
    assert not done.returncode, f"{command[:3]} failed:\n{done.stderr[-2000:]}"
    return done.stdout.strip()


def _wait(ready: Callable[[], bool], what: str, log: Path | None = None) -> None:
    end = time.monotonic() + _START_SECONDS
    while time.monotonic() < end:
        if ready():
            return
        time.sleep(0.5)
    pytest.fail(f"{what} did not start\n{log.read_text()[-2000:] if log else ''}")


@pytest.fixture(scope="session")
def password() -> str:
    """Return a password for all accounts that fits the rules of appkit."""
    return f"Aa1!{secrets.token_urlsafe(18)}"


@pytest.fixture(scope="session")
def settings(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Settings]:
    """Start an empty database, and return the settings of the app for it.

    They never contain ``os.environ``. The app loads ``.env`` into it, so a test
    could otherwise write to the database of a person.
    """
    with socket.create_server(("127.0.0.1", 0)) as free:
        port = free.getsockname()[1]
    url = f"http://localhost:{port}"
    settings = {
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
        "PYTHON_DOTENV_DISABLED": "1",
        "PROFILES": "local",
        "SECRET_PROVIDER": "local",
        "RUN_DB_USER": "postgres",
        "RUN_DB_PASSWORD": secrets.token_urlsafe(18),
        "RUN_DB_HOST": "127.0.0.1",
        "RUN_DB_NAME": "postgres",
        "RUN_DB_ENCRYPTION_KEY": Fernet.generate_key().decode(),
        "REFLEX__FRONTEND_PORT": str(port),
        "REFLEX__BACKEND_PORT": str(port),
        "REFLEX__DEPLOY_URL": url,
        "REFLEX__API_URL": url,
        "APP__AUTHENTICATION__SERVER_URL": url,
        "REFLEX_WEB_WORKDIR": str(tmp_path_factory.mktemp("web")),
        # Reflex empties this folder at the start, also when another app uses it.
        "REFLEX_STATES_WORKDIR": str(tmp_path_factory.mktemp("states")),
        "APP__DOCUMENTS__FOLDER": str(tmp_path_factory.mktemp("documents")),
        "APP__RUNS__FOLDER": str(tmp_path_factory.mktemp("runs")),
        # The tests start their own worker, which never asks a real model.
        "APP__RUNS__STARTS_WORKER": "false",
    }
    # Docker takes the password from its own environment, not from the command.
    settings["POSTGRES_PASSWORD"] = settings["RUN_DB_PASSWORD"]
    docker = shutil.which("docker")
    assert docker, "the browser tests need Docker for their database"
    start = ("run", "--rm", "--detach", "--env", "POSTGRES_PASSWORD")
    container = _run(
        docker, *start, "--publish", "127.0.0.1::5432", _IMAGE, settings=settings
    )
    try:
        address = _run(docker, "port", container, "5432/tcp", settings=settings)
        settings["APP__DATABASE__PORT"] = address.rpartition(":")[2]
        # While it sets itself up, the database answers only inside the container.
        ready = (docker, "exec", container, "pg_isready", "-h", "127.0.0.1")
        _wait(
            lambda: (
                subprocess.run(ready, capture_output=True, check=False).returncode == 0  # noqa: S603
            ),
            "The database",
        )
        yield settings
    finally:
        _run(docker, "stop", container, settings=settings)


@pytest.fixture(scope="session")
def base_url(
    settings: Settings, password: str, tmp_path_factory: pytest.TempPathFactory
) -> Iterator[str]:
    """Start the app as in production, with all accounts, and return its address."""
    python = (sys.executable, "-m")
    _run(*python, "appkit_auth.cli", "init-db", settings=settings)
    _run(*python, "alembic", "upgrade", "head", settings=settings)
    _run(*python, "tests.browser.accounts", *_PEOPLE, settings=settings, text=password)

    url = settings["REFLEX__DEPLOY_URL"]

    def ready() -> bool:
        try:
            with urlopen(f"{url}/login", timeout=2) as answer:  # noqa: S310
                return answer.status == 200
        except URLError, OSError:
            return False

    # Reflex notes the packages of the last build here, and /design is not in this one.
    locks = {path: path.read_bytes() for path in Path("reflex.lock").iterdir()}
    log = tmp_path_factory.mktemp("log") / "app.log"
    options = ("--env", "prod", "--single-port", "--backend-host", "127.0.0.1")
    programs = ((*python, "reflex", "run", *options), (*python, "tests.browser.worker"))
    with log.open("w") as output:
        started = [
            subprocess.Popen(  # noqa: S603
                program,
                env=settings,
                stdout=output,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            for program in programs
        ]
        try:
            _wait(ready, "The app", log)
            yield url
        finally:
            for each in started:
                os.killpg(each.pid, signal.SIGTERM)
            for each in started:
                each.wait(timeout=30)
            for path, content in locks.items():
                path.write_bytes(content)


@pytest.fixture
def sign_in(
    base_url: str, password: str, new_context: Callable[..., BrowserContext]
) -> Callable[[str], Page]:
    """Return a function that signs in one of the people in a new browser."""

    def _sign_in(name: str) -> Page:
        page = new_context().new_page()
        page.set_default_timeout(_STEP_MS)
        page.goto("/login")
        page.locator("input[type=email]").fill(f"{name.lower()}@example.test")
        page.locator("input[name=password]").fill(password)
        page.get_by_role("button", name="Anmelden", exact=True).click()
        page.wait_for_url("**/projects")
        # appkit offers a passkey after the first login.
        page.get_by_role("button", name="Nicht jetzt").click()
        return page

    return _sign_in
