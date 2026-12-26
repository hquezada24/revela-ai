# app/core/observability.py

import os

import sentry_sdk
from dotenv import load_dotenv

load_dotenv()

# Message shown to clients when something fails internally. The real error
# goes to Sentry and the server logs, never to the response body.
GENERIC_ERROR_MESSAGE = "An unexpected error occurred. Please try again later."
GENERIC_JOB_ERROR_MESSAGE = (
    "The generation could not be completed. Your tokens were refunded, please try again."
)

_initialized = False


def init_sentry() -> None:
    """Initialize Sentry once per process. No-op when SENTRY_DSN is unset."""
    global _initialized
    if _initialized:
        return
    _initialized = True

    dsn = os.getenv("SENTRY_DSN")
    if not dsn:
        return

    sentry_sdk.init(
        dsn=dsn,
        environment=os.getenv("SENTRY_ENVIRONMENT", "development"),
        traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0")),
        # sentry-sdk 3 replaced send_default_pii with data_collection, and its
        # defaults collect more than we want. Keep personal data out:
        data_collection={
            "user_info": False,  # no user IPs / identity
            "cookies": {"mode": "off"},  # never send the auth cookie
            "http_bodies": [],  # login/register bodies carry passwords
            "gen_ai": {"inputs": False, "outputs": False},  # user prompts and images
        },
    )
