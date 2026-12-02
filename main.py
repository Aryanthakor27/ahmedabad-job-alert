"""Main entry point for ahmedabad-job-alert."""

from __future__ import annotations

import argparse
import logging
import sys
from typing import Any

from config import (
    configure_logging,
    load_settings,
    matches_keywords,
    matches_location,
)
from notifier import send_job_notifications, send_test_notification
from sources.adzuna import fetch_adzuna_jobs
from sources.careers import fetch_career_page_jobs
from storage import load_seen_jobs, save_seen_jobs

logger = logging.getLogger(__name__)


def filter_jobs(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only jobs matching target keywords and Ahmedabad/Gujarat/remote location."""
    filtered: list[dict[str, Any]] = []
    for job in jobs:
        title = str(job.get("title") or "")
        description = str(job.get("description") or "")
        location = str(job.get("location") or "")

        if not matches_keywords(f"{title} {description}"):
            continue
        if not matches_location(location, f"{title} {description}"):
            continue
        filtered.append(job)
    return filtered


def deduplicate_new_jobs(
    jobs: list[dict[str, Any]],
    seen_ids: set[str],
) -> list[dict[str, Any]]:
    """Return only jobs whose id and url have not been seen before."""
    new_jobs: list[dict[str, Any]] = []
    batch_keys: set[str] = set()

    for job in jobs:
        job_id = str(job.get("id") or "").strip()
        job_url = str(job.get("url") or "").strip()
        keys = {k for k in (job_id, job_url) if k}
        if not keys:
            continue
        if keys & seen_ids or keys & batch_keys:
            continue
        batch_keys.update(keys)
        new_jobs.append(job)

    return new_jobs


def run(test_mode: bool = False) -> int:
    """Execute either --test notification or full job alert pipeline."""
    settings = load_settings()

    if test_mode:
        if not settings.telegram_bot_token or not settings.telegram_chat_id:
            logger.error(
                "Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID. "
                "Copy .env.example to .env and add your Telegram credentials first."
            )
            return 1
        try:
            send_test_notification(settings.telegram_bot_token, settings.telegram_chat_id)
            logger.info("Sample Telegram test message sent successfully.")
            return 0
        except Exception as exc:
            logger.error("Failed to send test Telegram message: %s", exc)
            return 1

    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        logger.error(
            "TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required to send job alerts."
        )
        return 1

    all_jobs: list[dict[str, Any]] = []
    all_jobs.extend(fetch_adzuna_jobs(settings.adzuna_app_id, settings.adzuna_app_key))
    all_jobs.extend(fetch_career_page_jobs())

    matched_jobs = filter_jobs(all_jobs)
    seen_ids = load_seen_jobs()
    new_jobs = deduplicate_new_jobs(matched_jobs, seen_ids)

    logger.info(
        "Fetched %d total, %d matched filters, %d new.",
        len(all_jobs),
        len(matched_jobs),
        len(new_jobs),
    )

    if not new_jobs:
        logger.info("No new matching jobs found.")
        return 0

    try:
        send_job_notifications(
            settings.telegram_bot_token,
            settings.telegram_chat_id,
            new_jobs,
        )
    except Exception as exc:
        logger.error("Notification failed; seen_jobs.json was not updated: %s", exc)
        return 1

    for job in new_jobs:
        if job.get("id"):
            seen_ids.add(str(job["id"]))
        if job.get("url"):
            seen_ids.add(str(job["url"]))

    save_seen_jobs(seen_ids)
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        prog="ahmedabad-job-alert",
        description="Find WordPress & web developer jobs in Ahmedabad and send Telegram alerts.",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Send one sample job alert to Telegram to verify configuration.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    configure_logging(verbose=args.verbose)
    sys.exit(run(test_mode=args.test))
