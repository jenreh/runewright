"""The sign-in of Google Cloud. A service there takes no fixed key."""

import asyncio
import json
from typing import Any, Final

import google.auth
from google.auth.transport.requests import Request
from google.oauth2.service_account import Credentials

from runewright.models.domain import ModelError

_SCOPES: Final = ["https://www.googleapis.com/auth/cloud-platform"]


def account_of(key: str) -> Credentials:
    """Return the service account from the JSON text of its key."""
    try:
        return Credentials.from_service_account_info(json.loads(key), scopes=_SCOPES)
    except ValueError, TypeError, AttributeError:
        # The error of the library could show a part of the key.
        raise ModelError(
            "Google Cloud needs the JSON key of a service account, and this is not one"
        ) from None


class GoogleLogin:
    """Returns a valid token, and signs in again when the last one has ended."""

    def __init__(self, key: str) -> None:
        """Use the service account, or else the sign-in of the server."""
        self._credentials: Any = account_of(key) if key else None

    async def __call__(self) -> str:
        """Return the token for the next request."""
        # Both calls can use the network and would stop everything else meanwhile.
        if self._credentials is None:
            self._credentials, _ = await asyncio.to_thread(
                google.auth.default, scopes=_SCOPES
            )
        if not self._credentials.valid:
            await asyncio.to_thread(self._credentials.refresh, Request())
        return self._credentials.token
