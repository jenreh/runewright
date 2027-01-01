"""Settings that every test needs.

Importing Reflex components loads ``rxconfig.py``, and this file needs the secrets
of the app. The tests of pages and components do not use the database, so any value
is good enough. Values from the environment or from ``.env`` are used first.
"""

import os

from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()

for name in ("RUN_DB_USER", "RUN_DB_PASSWORD", "RUN_DB_HOST", "RUN_DB_NAME"):
    os.environ.setdefault(name, "test")
os.environ.setdefault("RUN_DB_ENCRYPTION_KEY", Fernet.generate_key().decode())
os.environ.setdefault("PROFILES", "local")
os.environ.setdefault("SECRET_PROVIDER", "local")

# These read the settings.
from appkit_apps.context import activate  # noqa: E402
from appkit_apps.standalone import standalone_context  # noqa: E402

from runewright_app.alone import DATA_FOLDER, configure  # noqa: E402
from runewright_app.plugin import plugin  # noqa: E402

# Modules of the app expect that a server has already done this.
configure()
activate(standalone_context(plugin, DATA_FOLDER))
