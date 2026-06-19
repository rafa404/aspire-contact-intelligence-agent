import pytest
import os
import json
from src.config import AppConfig
from src.models import ContactInput, IdentityMatchResult, SearchEvidence
from src.evidence_collector import collect_evidence
from src.identity_matcher import match_identity
from src.summarizer import summarize_contact
from src.ghl_client import _ALLOW_LIVE_POSTING

@pytest.fixture
def local_config():
    return AppConfig(
        demo_mode=False,
        local_evidence_mode=True,
        local_evidence_path="data/local_corpus",
        local_retrieval_top_k=8,
        local_retrieval_min_score=0.15,
        llm_enabled=False,
        llm_provider="fallback"
    )

def test_allow_live_posting_remains_false():
    """15. _ALLOW_LIVE_POSTING must remain False at all times."""
    assert _ALLOW_LIVE_POSTING is False

def test_local_evidence_google(local_config, monkeypatch):
    """1, 4, 9, 10, 11. Local mode loads Google local evidence and returns source links without keys."""
    # Force config mock
    monkeypatch.setattr("src.config.load_config", lambda: local_config)
    
    # Block network
    def block_network(*args, **kwargs):
        raise AssertionError("Network call was attempted!")
    monkeypatch.setattr("requests.post", block_network)

    contact = ContactInput(email="press@google.com", phone=None)
    evidence = collect_evidence(contact)
    
    assert len(evidence) > 0
    # Every item must have google.com or abc.xyz in url
    for item in evidence:
        assert "google" in item.url or "abc.xyz" in item.url
        assert item.source_type != "placeholder"

def test_local_evidence_microsoft(local_config, monkeypatch):
    """2. Local mode loads Microsoft local evidence."""
    monkeypatch.setattr("src.config.load_config", lambda: local_config)
    
    contact = ContactInput(email="contact@microsoft.com", phone=None)
    evidence = collect_evidence(contact)
    
    assert len(evidence) > 0
    for item in evidence:
        assert "microsoft" in item.url

def test_unknown_contact_returns_empty(local_config, monkeypatch):
    """3. Unknown contact returns empty evidence safely."""
    monkeypatch.setattr("src.config.load_config", lambda: local_config)
    
    contact = ContactInput(email="unknown@unrelated-domain-xyz.com", phone=None)
    evidence = collect_evidence(contact)
    assert len(evidence) == 0

def test_local_mode_no_api_calls(local_config, monkeypatch):
    """5, 6, 7, 8. Local mode does not call Tavily, Gemini, OpenAI or GHL live API."""
    monkeypatch.setattr("src.config.load_config", lambda: local_config)
    
    # Mock network block
    def fail_call(*args, **kwargs):
        raise AssertionError("API client call was made in local mode!")
    monkeypatch.setattr("requests.post", fail_call)
    monkeypatch.setattr("requests.get", fail_call)

    contact = ContactInput(email="press@google.com", phone="+16502530000")
    evidence = collect_evidence(contact)
    
    identity_result = match_identity(contact, evidence)
    company_info = {"company_name": "Google", "company_domain": "google.com"}
    
    # Verify no LLM call and correct fallback routing
    summary = summarize_contact(contact, identity_result, company_info, {"person_profile": []}, local_config)
    
    assert summary.llm_provider == "local_fallback"
    assert summary.llm_enabled is False
    assert "Local public evidence" in summary.limitations

def test_generic_corporate_email_no_person_name(local_config, monkeypatch):
    """12, 13. Generic corporate email remains company-level only (no name/person profiles)."""
    monkeypatch.setattr("src.config.load_config", lambda: local_config)
    
    contact = ContactInput(email="press@google.com", phone=None)
    evidence = collect_evidence(contact)
    identity_result = match_identity(contact, evidence)
    
    # Generic emails should not resolve profiles
    assert identity_result.social_profile_links == []
    
    company_info = {"company_name": "Google", "company_domain": "google.com"}
    summary = summarize_contact(contact, identity_result, company_info, {"person_profile": []}, local_config)
    
    assert summary.contact_name == "Not found from public sources"
    assert summary.social_profile_links == []

def test_phone_numbers_remain_text_with_plus(local_config, monkeypatch):
    """14. Phone numbers remain text with + prefix."""
    from src.input_loader import normalize_phone
    assert normalize_phone("+16502530000") == "+16502530000"
    
    # Test openpyxl writer formatting safely
    from src.excel_writer import _write_df
    import pandas as pd
    from pathlib import Path
    
    df = pd.DataFrame([{
        "Email": "press@google.com",
        "Phone": "+16502530000",
        "Contact Name": "Not found from public sources",
        "Company Name": "Google"
    }])
    
    test_excel = Path("output/test_cell_format.xlsx")
    _write_df(df, test_excel)
    
    try:
        import openpyxl
        wb = openpyxl.load_workbook(test_excel)
        ws = wb.active
        
        phone_col_idx = None
        for col in range(1, ws.max_column + 1):
            if ws.cell(row=1, column=col).value == "Phone":
                phone_col_idx = col
                break
        
        assert phone_col_idx is not None
        cell = ws.cell(row=2, column=phone_col_idx)
        assert cell.value == "+16502530000"
        assert cell.data_type == "s"
        assert cell.number_format == "@"
        wb.close()
    finally:
        if test_excel.exists():
            os.remove(test_excel)
