"""Build public-search query strings for Phase 2 evidence collection."""

from __future__ import annotations

from src.models import ContactInput


GENERIC_EMAIL_DOMAINS = {
    "gmail.com",
    "yahoo.com",
    "outlook.com",
    "hotmail.com",
    "icloud.com",
    "live.com",
    "proton.me",
    "protonmail.com",
}


def extract_domain_from_email(email: str | None) -> str | None:
    """Return a non-generic domain from an email address, if available."""

    if not email or "@" not in email:
        return None

    local_part, domain = email.rsplit("@", 1)
    normalized_domain = domain.strip().lower()
    if not local_part.strip() or not normalized_domain:
        return None

    if normalized_domain in GENERIC_EMAIL_DOMAINS:
        return None

    return normalized_domain


def _append_unique(queries: list[str], query: str) -> None:
    cleaned = " ".join(query.split())
    if cleaned and cleaned not in queries:
        queries.append(cleaned)


def build_queries(contact: ContactInput) -> list[str]:
    """Build clean, deduplicated query strings for the available contact data."""

    queries: list[str] = []
    domain = extract_domain_from_email(contact.email)

    if contact.email:
        _append_unique(queries, f'"{contact.email}"')
        _append_unique(queries, f'"{contact.email}" LinkedIn')
        _append_unique(queries, f'"{contact.email}" public profile')

    if contact.phone:
        _append_unique(queries, f'"{contact.phone}"')
        _append_unique(queries, f'"{contact.phone}" public profile')

    if domain:
        _append_unique(queries, f"{domain} company news")
        _append_unique(queries, f"{domain} press release")
        _append_unique(queries, f"{domain} funding")
        _append_unique(queries, f"{domain} budget")
        _append_unique(queries, f"{domain} tender OR RFP OR procurement")
        _append_unique(queries, f"{domain} leadership announcement")

    return queries


def build_identity_queries(contact: ContactInput) -> list[str]:
    """Backward-compatible wrapper for older scaffold callers."""

    return build_queries(contact)


def build_company_queries(company_name: str, domain: str) -> list[str]:
    """Backward-compatible company query helper."""

    company_or_domain = company_name.strip() or domain.strip()
    if not company_or_domain:
        return []

    return [
        f"{company_or_domain} company news",
        f"{company_or_domain} press release",
        f"{company_or_domain} funding",
        f"{company_or_domain} budget",
        f"{company_or_domain} tender OR RFP OR procurement",
        f"{company_or_domain} leadership announcement",
    ]
