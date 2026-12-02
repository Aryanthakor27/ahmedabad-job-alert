"""Telegram Bot API and SMTP Email notification sender."""

from __future__ import annotations

import html
import logging
import smtplib
import ssl
from email.message import EmailMessage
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
    sample_job = _sample_test_job()
    send_job_notifications(bot_token, chat_id, [sample_job])


def _sample_test_job() -> dict[str, Any]:
    """Return a sample job dictionary used for --test mode."""
    return {
        "title": "WordPress Developer (Sample Test Alert)",
        "company": "Ahmedabad Web Studio",
        "location": "Ahmedabad, Gujarat",
        "salary": "INR 5,00,000 - 8,00,000 / year",
        "url": "https://example.com/careers/wordpress-developer",
    }


def _build_email_bodies(jobs: list[dict[str, Any]]) -> tuple[str, str]:
    """Build plain-text and HTML email bodies for a list of jobs."""
    plain_lines = [f"{len(jobs)} New Job Alert(s) - Ahmedabad / Remote", ""]
    html_items: list[str] = []

    for idx, job in enumerate(jobs, start=1):
        title = str(job.get("title") or "Untitled Role")
        company = str(job.get("company") or "Unknown Company")
        location = str(job.get("location") or "Ahmedabad")
        salary = str(job.get("salary") or "").strip()
        url = str(job.get("url") or "").strip()

        plain_lines.append(f"{idx}. {title}")
        plain_lines.append(f"   Company: {company}")
        plain_lines.append(f"   Location: {location}")
        if salary:
            plain_lines.append(f"   Salary: {salary}")
        if url:
            plain_lines.append(f"   Apply: {url}")
        plain_lines.append("")

        salary_html = (
            f"<br><strong>Salary:</strong> {html.escape(salary)}" if salary else ""
        )
        link_html = (
            f'<br><a href="{html.escape(url)}">Apply Here</a>' if url else ""
        )
        html_items.append(
            f"<li style='margin-bottom:14px;'>"
            f"<strong>{html.escape(title)}</strong><br>"
            f"<strong>Company:</strong> {html.escape(company)}<br>"
            f"<strong>Location:</strong> {html.escape(location)}"
            f"{salary_html}{link_html}</li>"
        )

    html_body = (
        "<html><body>"
        f"<h2>{len(jobs)} New Job Alert(s) (Ahmedabad / Remote)</h2>"
        f"<ol>{''.join(html_items)}</ol>"
        "</body></html>"
    )
    return "\n".join(plain_lines), html_body


def send_email_notifications(
    sender: str,
    password: str,
    receiver: str,
    jobs: list[dict[str, Any]],
    smtp_host: str = "smtp.gmail.com",
    smtp_port: int = 465,
) -> int:
    """Send new job alerts via SMTP email (supports SSL 465 and STARTTLS 587)."""
    if not sender or not password or not receiver:
        raise ValueError("EMAIL_SENDER, EMAIL_PASSWORD, and EMAIL_RECEIVER must be set.")

    if not jobs:
        logger.info("No new jobs to email.")
        return 0

    plain_body, html_body = _build_email_bodies(jobs)
    msg = EmailMessage()
    msg["Subject"] = f"Ahmedabad Job Alert: {len(jobs)} New Opening(s)"
    msg["From"] = sender
    msg["To"] = receiver
    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")

    context = ssl.create_default_context()
    try:
        if smtp_port == 587:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=REQUEST_TIMEOUT) as server:
                server.starttls(context=context)
                server.login(sender, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP_SSL(
                smtp_host, smtp_port, timeout=REQUEST_TIMEOUT, context=context
            ) as server:
                server.login(sender, password)
                server.send_message(msg)
    except smtplib.SMTPException as exc:
        raise RuntimeError(f"SMTP email failed: {exc.__class__.__name__}") from None

    logger.info("Sent %d job(s) via email to %s.", len(jobs), receiver)
    return len(jobs)


def send_test_email(
    sender: str,
    password: str,
    receiver: str,
    smtp_host: str = "smtp.gmail.com",
    smtp_port: int = 465,
) -> None:
    """Send one sample email to verify SMTP configuration."""
    send_email_notifications(
        sender=sender,
        password=password,
        receiver=receiver,
        jobs=[_sample_test_job()],
        smtp_host=smtp_host,
        smtp_port=smtp_port,
    )
