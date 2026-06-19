"""Search client abstraction for Phase 2 public-source evidence collection."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

import requests

from src.config import load_config
from src.logger import setup_logger
from src.models import SearchEvidence


logger = setup_logger(__name__)
TAVILY_SEARCH_URL = "https://api.tavily.com/search"
DEFAULT_TIMEOUT_SECONDS = 15
DEFAULT_RETRIES = 2
RATE_LIMIT_SECONDS = 0.25


def _retrieved_at() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _result_to_evidence(query: str, result: dict[str, Any]) -> SearchEvidence | None:
    url = str(result.get("url") or "").strip()
    if not url:
        return None

    title = str(result.get("title") or "").strip()
    snippet = str(result.get("content") or result.get("snippet") or "").strip()

    return SearchEvidence(
        query=query,
        title=title,
        url=url,
        snippet=snippet,
        source_type="web_search",
        retrieved_at=_retrieved_at(),
    )


def _search_tavily(query: str, api_key: str, max_results: int) -> list[SearchEvidence]:
    payload = {
        "api_key": api_key,
        "query": query,
        "max_results": max_results,
        "search_depth": "basic",
    }

    for attempt in range(1, DEFAULT_RETRIES + 2):
        try:
            response = requests.post(
                TAVILY_SEARCH_URL,
                json=payload,
                timeout=DEFAULT_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            data = response.json()
            raw_results = data.get("results", [])
            if not isinstance(raw_results, list):
                logger.warning("Tavily response for query %r had invalid results shape.", query)
                return []

            evidence = [
                item
                for result in raw_results
                if isinstance(result, dict)
                for item in [_result_to_evidence(query, result)]
                if item is not None
            ]
            return evidence
        except requests.Timeout:
            logger.warning("Tavily search timed out for query %r on attempt %s.", query, attempt)
        except requests.HTTPError as error:
            logger.warning(
                "Tavily HTTP error for query %r on attempt %s: %s",
                query,
                attempt,
                error.response.status_code if error.response is not None else error,
            )
        except requests.RequestException as error:
            logger.warning("Tavily request failed for query %r on attempt %s: %s", query, attempt, error)
        except ValueError:
            logger.warning("Tavily returned invalid JSON for query %r.", query)
            return []

        if attempt <= DEFAULT_RETRIES:
            time.sleep(0.5 * attempt)

    return []


def search(query: str, max_results: int = 5) -> list[SearchEvidence]:
    """Run a public search query when configured, otherwise degrade safely."""

    cleaned_query = " ".join(query.split())
    if not cleaned_query:
        return []

    config = load_config()
    if not config.search_api_key:
        logger.warning("SEARCH_API_KEY is missing; returning no search evidence.")
        return []

    if config.search_provider != "tavily":
        logger.warning("Unsupported SEARCH_PROVIDER=%r; returning no search evidence.", config.search_provider)
        return []

    return _search_tavily(cleaned_query, config.search_api_key, max_results=max_results)


def search_many(queries: list[str], max_results_per_query: int = 5) -> list[SearchEvidence]:
    """Run multiple public search queries with simple client-side rate limiting."""

    config = load_config()
    if not config.search_api_key:
        logger.warning("SEARCH_API_KEY is missing; returning no search evidence.")
        return []

    if config.search_provider != "tavily":
        logger.warning("Unsupported SEARCH_PROVIDER=%r; returning no search evidence.", config.search_provider)
        return []

    results: list[SearchEvidence] = []
    for index, query in enumerate(queries):
        if index:
            time.sleep(RATE_LIMIT_SECONDS)
        cleaned_query = " ".join(query.split())
        if cleaned_query:
            results.extend(_search_tavily(cleaned_query, config.search_api_key, max_results=max_results_per_query))
    return results


class SearchClient:
    """Compatibility wrapper for the original scaffold class."""

    def __init__(self, api_key: str, provider: str = "tavily"):
        self.api_key = api_key
        self.provider = provider

    def execute_search(self, query: str, max_results: int = 5) -> list[SearchEvidence]:
        return search(query, max_results=max_results)
