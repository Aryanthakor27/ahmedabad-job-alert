"""Adzuna API job fetcher for India / Ahmedabad."""

from __future__ import annotations

import logging
from typing import Any

import requests

from config import ADZUNA_COUNTRY, ADZUNA_LOCATION, KEYWORDS, REQUEST_TIMEOUT

logger = logging.getLogger(__name__)

ADZUNA_SEARCH_URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/1"


def _format_salary(raw_job: dict[str, Any]) -> str:
    """Format Adzuna salary_min and salary_max into a readable string."""
    s_min = raw_job.get("salary_min")
    s_max = raw_job.get("salary_max")
    if s_min is not None and s_max is not None:
        return f"INR {int(s_min):,} - {int(s_max):,}"
    if s_min is not None:
        return f"From INR {int(s_min):,}"
    if s_max is not None:
        return f"Up to INR {int(s_max):,}"
    return ""


def fetch_adzuna_jobs(app_id: str, app_key: str) -> list[dict[str, Any]]:
    """Query Adzuna for each configured keyword in Ahmedabad, India."""
    if not app_id or not app_key:
        logger.warning("ADZUNA_APP_ID or ADZUNA_APP_KEY is not set; skipping Adzuna source.")
        return []

    endpoint = ADZUNA_SEARCH_URL.format(country=ADZUNA_COUNTRY)
    collected: dict[str, dict[str, Any]] = {}

    for keyword in KEYWORDS:
        params = {
            "app_id": app_id,
            "app_key": app_key,
            "what": keyword,
            "where": ADZUNA_LOCATION,
            "results_per_page": 20,
            "content-type": "application/json",
        }
        try:
            response = requests.get(endpoint, params=params, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            status = getattr(exc.response, "status_code", None)
            logger.error("Adzuna request failed for keyword '%s' (status=%s).", keyword, status)
            continue
        except ValueError:
            logger.error("Adzuna returned invalid JSON for keyword '%s'.", keyword)
            continue

        results = payload.get("results", [])
        logger.info("Adzuna returned %d result(s) for '%s'.", len(results), keyword)

        for item in results:
            raw_id = str(item.get("id") or item.get("redirect_url") or "").strip()
            url = str(item.get("redirect_url") or "").strip()
            if not raw_id or not url:
                continue

            job_id = f"adzuna:{raw_id}"
            if job_id in collected:
                continue

            company = (item.get("company") or {}).get("display_name") or "Unknown Company"
            location = (item.get("location") or {}).get("display_name") or ADZUNA_LOCATION
            collected[job_id] = {
                "id": job_id,
                "title": str(item.get("title") or "").strip(),
                "company": str(company).strip(),
                "location": str(location).strip(),
                "salary": _format_salary(item),
                "url": url,
                "description": str(item.get("description") or "").strip(),
                "source": "Adzuna",
            }

    return list(collected.values())
