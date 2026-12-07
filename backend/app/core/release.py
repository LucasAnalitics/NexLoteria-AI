"""Public capability metadata for the beta; no secrets or predictive claims."""
from app.core.config import settings

VERSION = "0.1.0-beta.1"


def release_info() -> dict:
    return {
        "product": "NexLoteria AI",
        "version": VERSION,
        "channel": "beta",
        "generator_enabled": settings.NEX_BETA_GENERATOR_ENABLED,
        "research_enabled": settings.NEX_BETA_RESEARCH_ENABLED,
        "public_signup_enabled": settings.NEX_PUBLIC_SIGNUP_ENABLED,
        "allowed_strategies": ["uniform", "diversity"] if settings.NEX_BETA_GENERATOR_ENABLED else [],
        "places_bets": False,
        "predictive_advantage_validated": False,
    }
