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

# The states for signing in read the settings of the app when they are imported.
from app import configuration  # noqa: E402, F401
