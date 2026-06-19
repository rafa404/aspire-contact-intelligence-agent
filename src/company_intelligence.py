"""Safe extractive company intelligence from grouped public evidence."""

from __future__ import annotations

from src.models import ContactInput, SearchEvidence
from src.query_builder import extract_domain_from_email


NOT_FOUND = "Not found from public sources"


def _unique_links(evidence_list: list[SearchEvidence]) -> list[str]:
    links: list[str] = []
    for evidence in evidence_list:
        if evidence.url and evidence.url not in links:
            links.append(evidence.url)
    return links


def _brief_line(evidence: SearchEvidence) -> str:
    title = evidence.title.strip()
    snippet = evidence.snippet.strip()
    if title and snippet:
        return f"{title}: {snippet[:220]}"
    return title or snippet[:220]


def _extractive_summary(evidence_list: list[SearchEvidence], max_items: int = 2) -> str:
    lines = [_brief_line(evidence) for evidence in evidence_list[:max_items]]
    clean_lines = [line for line in lines if line]
    if not clean_lines:
        return NOT_FOUND
    return "\n".join(clean_lines)


def build_placeholder_company_intelligence(contact: ContactInput) -> dict[str, object]:
    """Return safe placeholder company fields without inventing facts."""

    return {
        "company_domain": extract_domain_from_email(contact.email) or "",
        "company_name": NOT_FOUND,
        "industry": NOT_FOUND,
        "company_size": NOT_FOUND,
        "company_news_summary": NOT_FOUND,
        "budget_funding_signal": NOT_FOUND,
        "recent_tender_rfp": NOT_FOUND,
        "source_links": [],
    }


def build_company_intelligence(
    contact: ContactInput,
    grouped_evidence: dict[str, list[SearchEvidence]],
) -> dict[str, object]:
    """Build short extractive company intelligence from grouped evidence."""

    company_news = grouped_evidence.get("company_news", [])
    budget_funding = grouped_evidence.get("budget_funding", [])
    tender_rfp = grouped_evidence.get("tender_rfp", [])
    relevant_evidence = company_news + budget_funding + tender_rfp

    return {
        "company_domain": extract_domain_from_email(contact.email) or "",
        "company_name": NOT_FOUND,
        "industry": NOT_FOUND,
        "company_size": NOT_FOUND,
        "company_news_summary": _extractive_summary(company_news),
        "budget_funding_signal": _extractive_summary(budget_funding),
        "recent_tender_rfp": _extractive_summary(tender_rfp),
        "source_links": _unique_links(relevant_evidence),
    }


def evidence_to_compact_context(grouped_evidence: dict[str, list[SearchEvidence]]) -> str:
    """Convert grouped evidence into compact context for the LLM. Limit to top 15 items."""

    if not grouped_evidence:
        return "No public evidence found."

    lines: list[str] = []
    total_count = 0
    max_items = 15

    for group_name, evidence_list in sorted(grouped_evidence.items()):
        if total_count >= max_items:
            break
        display_group = group_name.replace("_", " ").title()
        for item in evidence_list:
            if total_count >= max_items:
                break
            lines.append(f"--- Group: {display_group} ---")
            lines.append(f"Title: {item.title.strip()}")
            lines.append(f"URL: {item.url.strip()}")
            lines.append(f"Snippet: {item.snippet.strip()}")
            lines.append("")
            total_count += 1

    return "\n".join(lines).strip()
