"""The language that a person chose, for the browser and for the server."""

from typing import Any, Final

import reflex as rx
from reflex.app import App
from reflex.event import Event, EventSpec
from reflex.middleware import Middleware
from reflex.state import BaseState, StateUpdate

from runewright_ui import texts
from runewright_ui.texts import Language

_STORED_AS: Final = "rw-language"


class LanguageState(rx.State):
    """The chosen language. The browser keeps it, also for a person who signs out."""

    language: str = rx.LocalStorage("en", name=_STORED_AS)


class SpeakLanguage(Middleware):
    """Lets the server write its sentences in the language of the person."""

    async def preprocess(
        self,
        app: App,  # noqa: ARG002 - part of the contract of a middleware
        state: BaseState,
        event: Event,  # noqa: ARG002
    ) -> StateUpdate | None:
        """Note the language before an event runs. It never stops the event."""
        chosen = (await state.get_state(LanguageState)).language
        texts.speak("de" if chosen == "de" else "en")
        return None


def switch_language() -> EventSpec:
    """Change to the other language.

    The page loads again, because the state also holds sentences of the server.
    """
    return rx.call_script(
        f"localStorage.setItem('{_STORED_AS}', "
        f"localStorage.getItem('{_STORED_AS}') === 'de' ? 'en' : 'de');"
        "window.location.reload()"
    )


def text(key: str, language: Language | None = None, **values: Any) -> rx.Var[str]:
    """Return a text for a component, in the language that the person chose.

    Args:
        key: The key in the language files.
        language: A fixed language, e.g., the one of the customer.
        **values: What fills the gaps. Reflex variables are allowed.
    """

    def _in(each: Language) -> rx.Var[str]:
        return rx.Var.create(texts.text(key, each, **values))

    if language:
        return _in(language)
    return rx.cond(LanguageState.language == "de", _in("de"), _in("en"))
