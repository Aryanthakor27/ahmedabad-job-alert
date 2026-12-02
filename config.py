"""Configuration and filtering helpers for ahmedabad-job-alert."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

KEYWORDS: tuple[str, ...] = (
    "WordPress developer",
    "HubSpot developer",
    "front end developer",
    "web developer",
    "technical SEO",
)

ALLOWED_LOCATIONS: tuple[str, ...] = (
    "ahmedabad",
    "gujarat",
    "remote",
    "work from home",
    "wfh",
)

BLOCKED_DOMAINS: tuple[str, ...] = (
    "linkedin.com",
    "naukri.com",
    "indeed.com",
)

ADZUNA_COUNTRY = "in"
ADZUNA_LOCATION = "Ahmedabad"
COMPANIES_FILE = BASE_DIR / "companies.json"
SEEN_JOBS_FILE = BASE_DIR / "seen_jobs.json"
REQUEST_TIMEOUT = 15
GROUP_THRESHOLD = 10


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    telegram_bot_token: str
    telegram_chat_id: str
    adzuna_app_id: str
    adzuna_app_key: str


def load_settings() -> Settings:
    """Load credentials from environment variables without logging secret values."""
    return Settings(
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", "").strip(),
        adzuna_app_id=os.getenv("ADZUNA_APP_ID", "").strip(),
        adzuna_app_key=os.getenv("ADZUNA_APP_KEY", "").strip(),
    )


def configure_logging(verbose: bool = False) -> None:
    """Configure application-wide logging."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def matches_keywords(text: str) -> bool:
    """Return True if any configured keyword appears in text (case-insensitive)."""
    normalized = " ".join(text.lower().split())
    return any(kw.lower() in normalized for kw in KEYWORDS)


def matches_location(location: str, extra_text: str = "") -> bool:
    """Return True if the job is in Ahmedabad, Gujarat, or clearly remote."""
    combined = f"{location} {extra_text}".lower()
    return any(loc in combined for loc in ALLOWED_LOCATIONS)
