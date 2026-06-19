import pandas as pd

from src.excel_writer import REQUIRED_COLUMNS, write_summaries_to_excel
from src.models import IntelligenceSummary


def _summary(email: str, phone: str, recent_interest_summary: str) -> IntelligenceSummary:
    return IntelligenceSummary(
        contact_name="Not found from public sources",
        email=email,
        phone=phone,
        social_profile_links=[],
        recent_interest_summary=recent_interest_summary,
        company_name="Not found from public sources",
        company_news_summary="Not found from public sources",
        budget_funding_signal="Not found from public sources",
        recent_tender_rfp="Not found from public sources",
        source_links=[],
        last_updated="2026-06-18T12:00:00+00:00",
        confidence_score=0,
        needs_human_review=True,
        identity_match_evidence=["No public evidence available in Phase 1 placeholder run."],
        company_domain="example.com",
        industry="Not found from public sources",
        company_size="Not found from public sources",
        crm_status="CRM dry-run: note not posted",
        run_status="Phase 1 placeholder completed",
        limitations="Live public web search is not implemented in Phase 1.",
        llm_provider="fallback",
        llm_enabled=False,
    )


def _read_output(path):
    return pd.read_excel(path, dtype=str, keep_default_na=False)


def test_excel_writer_creates_and_upserts_rows(tmp_path):
    output_path = tmp_path / "contact_intelligence_output.xlsx"

    write_summaries_to_excel([_summary("one@example.com", "+15550000001", "First")], str(output_path))

    assert output_path.exists()
    df = _read_output(output_path)
    assert list(df.columns) == REQUIRED_COLUMNS
    assert len(df) == 1

    write_summaries_to_excel([_summary("one@example.com", "+15550000001", "Changed")], str(output_path))

    df = _read_output(output_path)
    assert len(df) == 1
    assert df.loc[0, "Recent Interest Summary"] == "Changed"

    write_summaries_to_excel([_summary("two@example.com", "+15550000002", "Second")], str(output_path))

    df = _read_output(output_path)
    assert len(df) == 2
