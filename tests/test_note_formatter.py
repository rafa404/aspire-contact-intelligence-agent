from src.models import IntelligenceSummary
from src.note_formatter import format_crm_note


def test_note_contains_required_sections():
    summary = IntelligenceSummary(
        contact_name="Not found from public sources",
        email="john@example.com",
        phone="+15550000001",
        social_profile_links=[],
        recent_interest_summary="Not found from public sources",
        company_name="Not found from public sources",
        company_news_summary="Not found from public sources",
        budget_funding_signal="Not found from public sources",
        recent_tender_rfp="Not found from public sources",
        source_links=[],
        last_updated="2026-06-18T12:00:00+00:00",
        confidence_score=0,
        needs_human_review=True,
        identity_match_evidence=[],
        company_domain="example.com",
        industry="Not found from public sources",
        company_size="Not found from public sources",
        crm_status="CRM dry-run only in Phase 1",
        run_status="Phase 1 placeholder completed",
        limitations="Live public web search is not implemented in Phase 1.",
        llm_provider="fallback",
        llm_enabled=False,
    )

    note = format_crm_note(summary)

    assert "Contact:" in note
    assert "Company:" in note
    assert "Confidence Score:" in note
    assert "Needs Human Review:" in note
    assert "Source Links:" in note
    assert "Limitations:" in note
