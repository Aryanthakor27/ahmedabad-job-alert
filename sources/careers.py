"""Company career page scraper using requests and BeautifulSoup."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from config import BLOCKED_DOMAINS, COMPANIES_FILE, REQUEST_TIMEOUT, matches_keywords

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; AhmedabadJobAlert/1.0; +https://github.com)"
    )
}


def _is_blocked_url(url: str) -> bool:
    """Return True if URL belongs to a disallowed job board domain."""
    host = (urlparse(url).hostname or "").lower()
    return any(domain in host for domain in BLOCKED_DOMAINS)


def _load_companies(path: Path = COMPANIES_FILE) -> list[dict[str, str]]:
    """Load company career page entries from companies.json."""
    if not path.exists():
        logger.warning("%s not found; skipping company career scraper.", path.name)
        return []

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            logger.warning("%s must contain a JSON list; skipping.", path.name)
            return []
        return [entry for entry in data if isinstance(entry, dict) and entry.get("url")]
    except (json.JSONDecodeError, OSError) as exc:
        logger.error("Failed to read %s: %s", path.name, exc)
        return []


def _scrape_company_page(entry: dict[str, str]) -> list[dict[str, Any]]:
    """Scrape a single company career page for keyword-matching links or text."""
    company_name = str(entry.get("company") or "Unknown Company").strip()
    page_url = str(entry.get("url") or "").strip()
    default_location = str(entry.get("location") or "Ahmedabad, Gujarat").strip()

    if not page_url or _is_blocked_url(page_url):
        logger.warning("Skipping disallowed or empty URL for '%s'.", company_name)
        return []

    try:
        response = requests.get(page_url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Failed to fetch '%s' (%s): %s", company_name, page_url, exc.__class__.__name__)
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    found: dict[str, dict[str, Any]] = {}

    for link in soup.find_all("a", href=True):
        link_text = " ".join(link.get_text(" ", strip=True).split())
        aria_or_title = " ".join(
            f"{link.get('title', '')} {link.get('aria-label', '')}".split()
        )
        href = str(link["href"]).strip()
        searchable = f"{link_text} {aria_or_title} {href}"

        if not matches_keywords(searchable):
            continue

        apply_url = urljoin(page_url, href)
        if _is_blocked_url(apply_url):
            continue

        title = link_text or aria_or_title or "Web / Developer Opening"
        job_id = f"careers:{apply_url}"
        found[job_id] = {
            "id": job_id,
            "title": title[:140],
            "company": company_name,
            "location": default_location,
            "salary": "",
            "url": apply_url,
            "description": searchable,
            "source": "Company Career Page",
        }

    # Fallback: check non-link headings/list items if no matching links were found.
    if not found:
        for tag in soup.find_all(["h1", "h2", "h3", "h4", "li", "p"]):
            text = " ".join(tag.get_text(" ", strip=True).split())
            if 5 <= len(text) <= 200 and matches_keywords(text):
                job_id = f"careers:{page_url}#{text[:60].lower()}"
                found[job_id] = {
                    "id": job_id,
                    "title": text[:140],
                    "company": company_name,
                    "location": default_location,
                    "salary": "",
                    "url": page_url,
                    "description": text,
                    "source": "Company Career Page",
                }

    logger.info("Career page '%s': found %d matching opening(s).", company_name, len(found))
    return list(found.values())


def fetch_career_page_jobs(path: Path = COMPANIES_FILE) -> list[dict[str, Any]]:
    """Scrape all configured company career pages and return matching jobs."""
    companies = _load_companies(path)
    jobs: list[dict[str, Any]] = []
    for entry in companies:
        jobs.extend(_scrape_company_page(entry))
    return jobs
