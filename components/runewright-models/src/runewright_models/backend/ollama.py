"""What an Ollama server on an own computer has installed."""

import logging
from typing import Final

import httpx

logger = logging.getLogger(__name__)

_TIMEOUT: Final = 3


async def installed_models(address: str) -> list[str]:
    """Return the models that can answer. Without a server, there are none.

    Models for a search and models in the cloud of Ollama are left out.
    """
    server = address.rstrip("/").removesuffix("/v1")
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            answer = await client.get(f"{server}/api/tags")
            found = answer.raise_for_status().json()["models"]
            return sorted(
                each["name"]
                for each in found
                if "completion" in each.get("capabilities", ["completion"])
                and not each.get("remote_host")
            )
    except httpx.HTTPError, httpx.InvalidURL, ValueError, KeyError, TypeError:
        logger.info("No list of models from %s", server)
        return []
