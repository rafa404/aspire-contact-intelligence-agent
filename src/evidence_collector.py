"""Evidence collection, deduplication, and grouping for Phase 2."""

from __future__ import annotations

from src.models import ContactInput, SearchEvidence
from src.query_builder import build_queries
from src.search_client import search_many


GROUP_KEYS = ["person_profile", "company_news", "budget_funding", "tender_rfp", "other"]


def collect_evidence(contact: ContactInput) -> list[SearchEvidence]:
    """Build queries for a contact and collect public search evidence."""

    from src.config import load_config
    config = load_config()

    if config.demo_mode:
        import json
        import os
        from src.models import SearchEvidence

        evidence_list: list[SearchEvidence] = []
        if os.path.exists(config.demo_evidence_path):
            try:
                with open(config.demo_evidence_path, "r", encoding="utf-8") as f:
                    cached_data = json.load(f)
                items = []
                if contact.email and contact.email in cached_data:
                    items = cached_data[contact.email]
                elif contact.phone and contact.phone in cached_data:
                    items = cached_data[contact.phone]

                for item in items:
                    evidence_list.append(
                        SearchEvidence(
                            query=item.get("query", "demo_cache"),
                            title=item.get("title", ""),
                            url=item.get("url", ""),
                            snippet=item.get("snippet", ""),
                            source_type=item.get("source_type", "demo_cached"),
                            retrieved_at=item.get("retrieved_at", None),
                        )
                    )
            except Exception:
                pass
        return evidence_list

    elif config.local_evidence_mode:
        from src.local_evidence_search import search_local_evidence
        from src.models import SearchEvidence

        local_results = search_local_evidence(
            contact_email=contact.email,
            phone=contact.phone,
            local_evidence_path=config.local_evidence_path,
            top_k=config.local_retrieval_top_k,
            min_score=config.local_retrieval_min_score,
        )

        evidence_list = []
        for item in local_results:
            query_str = f"local_search:{contact.email or contact.phone or ''}"
            evidence_list.append(
                SearchEvidence(
                    query=query_str,
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    snippet=item.get("snippet", ""),
                    source_type=item.get("source_type", "local_search"),
                    retrieved_at=None,
                )
            )
        return evidence_list

    queries = build_queries(contact)
    return deduplicate_evidence(search_many(queries))


def collect_placeholder_evidence(contact: ContactInput) -> list[SearchEvidence]:
    """Backward-compatible wrapper now backed by Phase 2 evidence collection."""

    return collect_evidence(contact)


def is_noisy_source(url: str, title: str, snippet: str) -> bool:
    """Return True if the search result comes from a noisy or unreliable source."""
    lower_url = url.lower()
    lower_title = title.lower()

    noisy_patterns = [
        "truecaller.com",
        "whitepages.com",
        "spokeo.com",
        "callerid",
        "who-called",
        "phonelookup",
        "yellowpages.com",
        "anywho.com",
        "radaris.com",
        "intelius.com",
        "zoominfo.com/p/",
        "rocketreach.co",
        "lusha.com",
        "apollo.io",
        "cognism.com",
        "signalhire.com",
        "contactout.com",
        "support.linkedin.com",
        "help.linkedin.com",
        "support.google.com",
        "support.facebook.com",
        "/hc/en-us",
        "/help/",
        "/support/",
    ]

    for pattern in noisy_patterns:
        if pattern in lower_url:
            return True

    if "/dir/" in lower_url and "directory" in lower_title:
        return True

    return False


def deduplicate_evidence(evidence_list: list[SearchEvidence]) -> list[SearchEvidence]:
    """Deduplicate and filter out noisy evidence while limiting total count."""

    seen_urls: set[str] = set()
    unique_evidence: list[SearchEvidence] = []

    for evidence in evidence_list:
        normalized_url = evidence.url.strip().rstrip("/").lower()
        if not normalized_url or normalized_url in seen_urls:
            continue

        if is_noisy_source(evidence.url, evidence.title, evidence.snippet):
            continue

        seen_urls.add(normalized_url)
        unique_evidence.append(evidence)

    return unique_evidence[:15]


def _evidence_text(evidence: SearchEvidence) -> str:
    return " ".join([evidence.title, evidence.url, evidence.snippet, evidence.query]).lower()


def _is_person_profile(text: str) -> bool:
    profile_terms = (
        "linkedin.com/in",
        "x.com/",
        "twitter.com/",
        "facebook.com/",
        "instagram.com/",
        "profile",
        "public profile",
        "about me",
        "bio",
        "personal website",
    )
    return any(term in text for term in profile_terms)


def _is_company_news(text: str) -> bool:
    terms = ("news", "press", "announcement", "leadership", "partnership", "launch")
    return any(term in text for term in terms)


def _is_budget_funding(text: str) -> bool:
    terms = (
        "funding",
        "funded",
        "investment",
        "investors",
        "budget",
        "financial",
        "annual report",
        "grant",
        "expansion",
    )
    return any(term in text for term in terms)


def _is_tender_rfp(text: str) -> bool:
    terms = ("tender", "rfp", "procurement", "bid", "contract notice", "request for proposal")
    return any(term in text for term in terms)


def group_evidence(evidence_list: list[SearchEvidence]) -> dict[str, list[SearchEvidence]]:
    """Group evidence into Phase 2 assessment categories."""

    grouped = {key: [] for key in GROUP_KEYS}

    for evidence in evidence_list:
        text = _evidence_text(evidence)
        if _is_person_profile(text):
            grouped["person_profile"].append(evidence)
        elif _is_tender_rfp(text):
            grouped["tender_rfp"].append(evidence)
        elif _is_budget_funding(text):
            grouped["budget_funding"].append(evidence)
        elif _is_company_news(text):
            grouped["company_news"].append(evidence)
        else:
            grouped["other"].append(evidence)

    return grouped


def group_evidence_by_topic(evidence: list[SearchEvidence]) -> dict[str, list[SearchEvidence]]:
    """Backward-compatible wrapper for the original scaffold name."""

    return group_evidence(evidence)
