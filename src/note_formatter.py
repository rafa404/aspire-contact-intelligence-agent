"""Format intelligence summaries into concise CRM notes."""

from __future__ import annotations

from datetime import datetime, timezone

from src.models import IntelligenceSummary


def _safe(value: str | None, fallback: str = "Not found from public sources") -> str:
    return value.strip() if value and value.strip() else fallback


def _note_date(summary: IntelligenceSummary) -> str:
    if summary.last_updated:
        return summary.last_updated[:10]
    return datetime.now(timezone.utc).date().isoformat()


def format_crm_note(summary: IntelligenceSummary) -> str:
    """Return a readable plain-text note for dry-run or future CRM posting."""

    contact_bits = [summary.contact_name]
    if summary.email:
        contact_bits.append(summary.email)
    if summary.phone:
        contact_bits.append(summary.phone)

    contact_line = " | ".join(bit for bit in contact_bits if bit)
    source_links = "\n".join(summary.source_links) if summary.source_links else "None"

    company_line = summary.company_name
    if summary.company_domain and summary.company_domain.strip():
        company_line = f"{summary.company_name} ({summary.company_domain.strip()})"

    return "\n".join(
        [
            f"AI Contact Intelligence Update - {summary.last_updated or datetime.now(timezone.utc).isoformat()}",
            "",
            f"Contact: {_safe(contact_line)}",
            f"Company: {_safe(company_line)}",
            f"Recent Interests: {_safe(summary.recent_interest_summary)}",
            f"Company News: {_safe(summary.company_news_summary)}",
            f"Budget/Funding Signal: {_safe(summary.budget_funding_signal)}",
            f"Tender/RFP Signal: {_safe(summary.recent_tender_rfp)}",
            f"Confidence Score: {summary.confidence_score}",
            f"Needs Human Review: {summary.needs_human_review}",
            f"Source Links: {source_links}",
            f"Limitations: {_safe(summary.limitations, 'None')}",
        ]
    )
