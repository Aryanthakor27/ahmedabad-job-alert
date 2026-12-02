"""Telegram Bot API notification sender."""

from __future__ import annotations

import html
import logging
from typing import Any

import requests

from config import GROUP_THRESHOLD, REQUEST_TIMEOUT

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org"
MAX_MESSAGE_LENGTH = 3800


def _format_job_block(job: dict[str, Any], index: int | None = None) -> str:
    """Format a single job dict into an HTML-safe Telegram snippet."""
    title = html.escape(str(job.get("title") or "Untitled Role"))
    company = html.escape(str(job.get("company") or "Unknown Company"))
    location = html.escape(str(job.get("location") or "Ahmedabad"))
    salary = str(job.get("salary") or "").strip()
    url = html.escape(str(job.get("url") or ""))

    prefix = f"{index}. " if index is not None else ""
    lines = [
        f"<b>{prefix}{title}</b>",
        f"Company: {company}",
        f"Location: {location}",
    ]
    if salary:
        lines.append(f"Salary: {html.escape(salary)}")
    if url:
        lines.append(f'<a href="{url}">Apply Here</a>')
    return "\n".join(lines)


def _send_telegram_message(bot_token: str, chat_id: str, text: str) -> None:
    """Send a single HTML message via Telegram Bot API without leaking token in logs."""
    endpoint = f"{TELEGRAM_API_BASE}/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        response = requests.post(endpoint, json=payload, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        body = response.json()
        if not body.get("ok"):
            raise RuntimeError(f"Telegram API error: {body.get('description', 'unknown error')}")
    except requests.RequestException as exc:
        status = getattr(exc.response, "status_code", None)
        raise RuntimeError(f"Telegram request failed (status={status}).") from None


def send_job_notifications(
    bot_token: str,
    chat_id: str,
    jobs: list[dict[str, Any]],
) -> int:
    """Send new job alerts to Telegram. Groups into digest messages when > 10 jobs."""
    if not bot_token or not chat_id:
        raise ValueError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set.")

    if not jobs:
        logger.info("No new jobs to send.")
        return 0

    if len(jobs) <= GROUP_THRESHOLD:
        for job in jobs:
            message = f"New Job Alert\n\n{_format_job_block(job)}"
            _send_telegram_message(bot_token, chat_id, message)
        logger.info("Sent %d individual Telegram notification(s).", len(jobs))
        return len(jobs)

    header = f"<b>{len(jobs)} New Job Alerts (Ahmedabad / Remote)</b>\n\n"
    chunks: list[str] = []
    current = header

    for idx, job in enumerate(jobs, start=1):
        block = f"{_format_job_block(job, index=idx)}\n\n"
        if len(current) + len(block) > MAX_MESSAGE_LENGTH:
            chunks.append(current.rstrip())
            current = block
        else:
            current += block

    if current.strip():
        chunks.append(current.rstrip())

    for chunk in chunks:
        _send_telegram_message(bot_token, chat_id, chunk)

    logger.info("Sent %d jobs grouped into %d Telegram message(s).", len(jobs), len(chunks))
    return len(jobs)


def send_test_notification(bot_token: str, chat_id: str) -> None:
    """Send one sample Telegram message to verify bot configuration."""
    sample_job = {
        "title": "WordPress Developer (Sample Test Alert)",
        "company": "Ahmedabad Web Studio",
        "location": "Ahmedabad, Gujarat",
        "salary": "INR 5,00,000 - 8,00,000 / year",
        "url": "https://example.com/careers/wordpress-developer",
    }
    send_job_notifications(bot_token, chat_id, [sample_job])
