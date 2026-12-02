"""Persistence helpers for deduplicating seen job postings."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from config import SEEN_JOBS_FILE

logger = logging.getLogger(__name__)


def load_seen_jobs(path: Path = SEEN_JOBS_FILE) -> set[str]:
    """Load previously seen job identifiers/URLs from JSON."""
    if not path.exists():
        logger.info("No %s found; starting with empty seen jobs list.", path.name)
        return set()

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return {str(item) for item in data if item}
        if isinstance(data, dict) and isinstance(data.get("seen_ids"), list):
            return {str(item) for item in data["seen_ids"] if item}
        logger.warning("Unexpected format in %s; starting fresh.", path.name)
        return set()
    except (json.JSONDecodeError, OSError) as exc:
        logger.error("Failed to read %s: %s", path.name, exc)
        return set()


def save_seen_jobs(seen_ids: set[str], path: Path = SEEN_JOBS_FILE) -> None:
    """Persist seen job identifiers/URLs to JSON in deterministic sorted order."""
    try:
        payload = {"seen_ids": sorted(seen_ids)}
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        logger.info("Saved %d seen job ID(s) to %s.", len(seen_ids), path.name)
    except OSError as exc:
        logger.error("Failed to save %s: %s", path.name, exc)
        raise
