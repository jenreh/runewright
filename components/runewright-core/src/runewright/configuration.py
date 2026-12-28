"""Settings from the environment, read in one place."""

import os


def quiet_libraries() -> None:
    """Keep the banner of Pydantic AI out of the output of the command line."""
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")


def local_model_hosts() -> tuple[str, ...]:
    """Hosts besides this machine that the local profile may send text to."""
    hosts = os.environ.get("RUNEWRIGHT_LOCAL_MODEL_HOSTS", "")
    return tuple(h.strip() for h in hosts.split(",") if h.strip())
