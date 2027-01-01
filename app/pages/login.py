"""Runewright sign-in with a brand panel beside the form."""

import appkit_mantine as mn
import reflex as rx
from appkit_auth.configuration import OAuthProvider
from appkit_user.authentication.states import LOGIN_ROUTE, LoginState
from reflex.event import EventType
from runewright_ui import kit
from runewright_ui.language import LanguageState, switch_language, text

from app.components.templates import public_layout

_LOGO_WIDTH = "175px"
_LOGO_INSET = "5rem"
_FORM_WIDTH = "360px"
_PROVIDER_SIZE = "96px"
_PROVIDER_ICON_SIZE = "24px"
# On a short window the heading stops at the middle of the logo's lettering,
# which is at y=18.08 in a 130.61 wide view box.
_FORM_MIN_INSET = (
    f"calc({_LOGO_INSET} + {_LOGO_WIDTH} * 0.13843 - var(--rw-title-30-line) / 2)"
)


def _brand_panel() -> rx.Component:
    return mn.box(
        mn.affix(
            mn.image(
                src=rx.asset("img/appkit_logo_dark.svg"),
                w=_LOGO_WIDTH,
                h="auto",
                fit="contain",
                custom_attrs={"alt": "Runewright", "draggable": False},
                class_name="rw-login-logo",
            ),
            position={
                "top": _LOGO_INSET,
                "left": _LOGO_INSET,
            },
        ),
        flex="0 0 38.2%",  # golden ratio
        mih="180px",
        bg="var(--mantine-color-rune-7)",
        pos="relative",
        class_name="rw-login-brand",
    )


def _password_form() -> rx.Component:
    return rx.form(
        mn.stack(
            rx.cond(
                LoginState.error_message,
                mn.alert(
                    LoginState.error_message,
                    color="red",
                    variant="light",
                    radius="md",
                    custom_attrs={"role": "alert"},
                ),
            ),
            mn.text_input(
                name="username",
                label=text("login.email"),
                placeholder=text("login.email_placeholder"),
                required=True,
                # "webauthn" lets the browser suggest passkeys here.
                custom_attrs={
                    "autoComplete": "username webauthn",
                    "type": "email",
                    "autoFocus": True,
                },
            ),
            mn.password_input(
                name="password",
                label=text("login.password"),
                required=True,
                visibility_toggle_focusable=True,
                visibility_toggle_button_props={
                    "aria-label": text("login.password_visibility")
                },
                custom_attrs={"autoComplete": "current-password"},
            ),
            kit.main_button(
                text("login.submit"),
                type="submit",
                full_width=True,
                mt="xs",
                loading=LoginState.is_loading,
            ),
            mn.anchor(
                text("login.forgot_password"),
                href="/password-reset",
                size="sm",
                ta="center",
                class_name="rw-login-reset",
            ),
            gap="lg",
        ),
        on_submit=LoginState.login_with_password,
        on_mount=LoginState.offer_passkey_autofill,
        width="100%",
    )


def _sso_tile(name: str, on_click: EventType[()]) -> rx.Component:
    if name in ("Microsoft", "GitHub"):
        icon = mn.image(
            src=rx.asset(f"icons/{name.lower()}.svg"),
            w=_PROVIDER_ICON_SIZE,
            h=_PROVIDER_ICON_SIZE,
            fit="contain",
            custom_attrs={"alt": ""},
            class_name="rw-login-sso-icon",
        )
    else:
        icon = rx.icon(
            "fingerprint" if name == "Passkey" else "key_round",
            width=_PROVIDER_ICON_SIZE,
            height=_PROVIDER_ICON_SIZE,
            class_name="rw-login-sso-icon",
            custom_attrs={"aria-hidden": True},
        )
    return mn.button(
        mn.stack(
            icon,
            mn.text(name, size="md", fw=500),
            align="center",
            gap="sm",
        ),
        type="button",
        variant="default",
        w=_PROVIDER_SIZE,
        h=_PROVIDER_SIZE,
        flex="0 0 auto",
        p="sm",
        radius="sm",
        aria_label=text("login.provider", provider=name),
        class_name="rw-login-sso-tile",
        on_click=on_click,
        loading=LoginState.is_loading,
    )


def _passkey_tile() -> rx.Component:
    return rx.cond(
        LoginState.enable_passkeys,
        _sso_tile("Passkey", LoginState.login_with_passkey),
    )


def _sso_options(*tiles: rx.Component) -> rx.Component:
    return mn.stack(
        mn.divider(label=text("login.or"), label_position="center"),
        mn.group(
            *tiles,
            gap="sm",
            justify="center",
            wrap="wrap",
            prevent_grow_overflow=False,
            class_name="rw-login-sso-grid",
        ),
        gap="xl",
        class_name="rw-login-sso",
    )


def _single_sign_on() -> rx.Component:
    google, apple, microsoft, github = (
        rx.cond(
            enabled,
            _sso_tile(name, LoginState.login_with_provider(provider)),
        )
        for provider, name, enabled in (
            (OAuthProvider.GOOGLE, "Google", LoginState.enable_google_oauth),
            (OAuthProvider.APPLE, "Apple", LoginState.enable_apple_oauth),
            (OAuthProvider.AZURE, "Microsoft", LoginState.enable_azure_oauth),
            (OAuthProvider.GITHUB, "GitHub", LoginState.enable_github_oauth),
        )
    )
    return rx.cond(
        LoginState.enable_passkeys
        | LoginState.enable_azure_oauth
        | LoginState.enable_github_oauth
        | LoginState.enable_google_oauth
        | LoginState.enable_apple_oauth,
        _sso_options(google, apple, microsoft, _passkey_tile(), github),
    )


@public_layout(
    route=LOGIN_ROUTE,
    title=text("login.title"),
    on_load=LoginState.clear_session_storage_token,
)
def login_page() -> rx.Component:
    return mn.flex(
        _brand_panel(),
        mn.center(
            mn.stack(
                mn.stack(
                    mn.title(
                        text("login.heading"),
                        order=1,
                        class_name="rw-login-heading",
                    ),
                    mn.text(
                        text("login.introduction"),
                        size="md",
                        c="dimmed",
                        class_name="rw-login-introduction",
                    ),
                    gap="sm",
                    class_name="rw-login-form-header",
                ),
                _password_form(),
                _single_sign_on(),
                kit.quiet_button(
                    text("language.other"),
                    icon="languages",
                    type="button",
                    on_click=switch_language(),
                ),
                gap="var(--rw-space-32)",
                w=_FORM_WIDTH,
                maw="100%",
                class_name="rw-login-card",
            ),
            flex=1,
            miw=0,
            px="xl",
            custom_attrs={"py": {"base": "xl", "md": _FORM_MIN_INSET}},
            class_name="rw-login-panel",
        ),
        direction={"base": "column", "md": "row"},
        mih="100dvh",
        bg="var(--rw-surface)",
        custom_attrs={"role": "main", "lang": LanguageState.language},
        class_name="rw-login",
    )
