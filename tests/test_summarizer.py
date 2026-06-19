import pytest
import json
from src.models import ContactInput, IdentityMatchResult, SearchEvidence
from src.config import AppConfig, load_config
from src.summarizer import summarize_contact, validate_llm_output, build_llm_prompt, create_fallback_summary
from src.main import run_pipeline


@pytest.fixture
def mock_openai(monkeypatch):
    import openai

    class MockChatCompletions:
        def __init__(self, outer):
            self.outer = outer

        def create(self, **kwargs):
            class MockMessage:
                content = self.outer.response_content
            class MockChoice:
                message = MockMessage()
            class MockResponse:
                choices = [MockChoice()]
            return MockResponse()

    class MockClient:
        def __init__(self, api_key=None, **kwargs):
            self.chat = type("MockChat", (), {"completions": MockChatCompletions(self)})()

    MockClient.response_content = "{}"
    monkeypatch.setattr(openai, "OpenAI", MockClient)
    return MockClient


def test_summarizer_uses_fallback_when_openai_api_key_missing():
    """1. Summarizer uses fallback when OPENAI_API_KEY is missing."""
    config = AppConfig(openai_api_key="", llm_enabled=True)
    contact = ContactInput(email="john@example.com", phone="123456")
    identity_result = IdentityMatchResult(confidence_score=75, needs_human_review=False)
    company_info = {"company_name": "Example Corp", "company_domain": "example.com"}
    grouped_evidence = {"person_profile": []}

    summary = summarize_contact(contact, identity_result, company_info, grouped_evidence, config)
    assert summary.run_status == "Phase 3 fallback summary completed"
    assert "LLM disabled/missing key" in summary.limitations
    assert summary.company_name == "Example Corp"


def test_summarizer_uses_fallback_when_llm_enabled_false():
    """2. Summarizer uses fallback when LLM_ENABLED=false."""
    config = AppConfig(openai_api_key="sk-testkey", llm_enabled=False)
    contact = ContactInput(email="john@example.com", phone="123456")
    identity_result = IdentityMatchResult(confidence_score=75, needs_human_review=False)
    company_info = {"company_name": "Example Corp", "company_domain": "example.com"}
    grouped_evidence = {"person_profile": []}

    summary = summarize_contact(contact, identity_result, company_info, grouped_evidence, config)
    assert summary.run_status == "Phase 3 fallback summary completed"
    assert "LLM disabled/missing key" in summary.limitations
    assert summary.company_name == "Example Corp"


def test_invalid_llm_json_triggers_fallback(mock_openai):
    """3. Invalid LLM JSON triggers fallback."""
    mock_openai.response_content = "This is not valid JSON"
    config = AppConfig(openai_api_key="sk-testkey", llm_enabled=True)
    contact = ContactInput(email="john@example.com", phone="123456")
    identity_result = IdentityMatchResult(confidence_score=80, needs_human_review=False)
    company_info = {"company_name": "Example Corp", "company_domain": "example.com"}
    grouped_evidence = {"person_profile": []}

    summary = summarize_contact(contact, identity_result, company_info, grouped_evidence, config)
    assert summary.run_status == "Phase 3 fallback summary completed"
    assert "LLM summary failed (openai). Fallback used." in summary.limitations


def test_missing_llm_fields_are_filled_safely(mock_openai):
    """4. Missing LLM fields are filled safely."""
    # JSON missing fields like recent_interest_summary, budget_funding_signal, etc.
    llm_payload = {
        "contact_name": "John Doe",
        "company_name": "Example Corp",
        "industry": "Software",
        "source_links": ["https://example.com/source"]
    }
    mock_openai.response_content = json.dumps(llm_payload)
    
    config = AppConfig(openai_api_key="sk-testkey", llm_enabled=True)
    contact = ContactInput(email="john@example.com", phone="123456")
    identity_result = IdentityMatchResult(confidence_score=90, needs_human_review=False)
    company_info = {
        "company_name": "Example Corp",
        "company_domain": "example.com",
        "source_links": ["https://example.com/source"]
    }
    # Grouped evidence containing the source link
    grouped_evidence = {
        "person_profile": [
            SearchEvidence(query="john", title="John Profile", url="https://example.com/source", snippet="John profile snippet")
        ]
    }

    summary = summarize_contact(contact, identity_result, company_info, grouped_evidence, config)
    assert summary.run_status == "Phase 3 LLM summary completed"
    assert summary.contact_name == "John Doe"
    # Verify missing fields are filled with "Not found from public sources"
    assert summary.recent_interest_summary == "Not found from public sources"
    assert summary.budget_funding_signal == "Not found from public sources"
    assert summary.recent_tender_rfp == "Not found from public sources"
    # List fields should be filled with empty list
    assert summary.social_profile_links == []


def test_hallucinated_source_links_are_removed(mock_openai):
    """5. Hallucinated source links are removed."""
    llm_payload = {
        "contact_name": "John Doe",
        "company_name": "Example Corp",
        "source_links": ["https://hallucinated-url.com", "https://valid-url.com"],
        "social_profile_links": []
    }
    mock_openai.response_content = json.dumps(llm_payload)

    config = AppConfig(openai_api_key="sk-testkey", llm_enabled=True)
    contact = ContactInput(email="john@example.com", phone="123456")
    identity_result = IdentityMatchResult(confidence_score=90, needs_human_review=False)
    company_info = {
        "company_name": "Example Corp",
        "company_domain": "example.com",
        "source_links": ["https://valid-url.com"]
    }
    grouped_evidence = {
        "person_profile": [
            SearchEvidence(query="john", title="John Profile", url="https://valid-url.com", snippet="Valid snippet")
        ]
    }

    summary = summarize_contact(contact, identity_result, company_info, grouped_evidence, config)
    assert summary.run_status == "Phase 3 LLM summary completed"
    assert "https://valid-url.com" in summary.source_links
    assert "https://hallucinated-url.com" not in summary.source_links


def test_social_profile_links_not_present_in_evidence_are_removed(mock_openai):
    """6. Social profile links not present in evidence/profile links are removed."""
    llm_payload = {
        "contact_name": "John Doe",
        "company_name": "Example Corp",
        "source_links": ["https://valid-url.com"],
        "social_profile_links": ["https://social-hallucinated.com", "https://valid-url.com"]
    }
    mock_openai.response_content = json.dumps(llm_payload)

    config = AppConfig(openai_api_key="sk-testkey", llm_enabled=True)
    contact = ContactInput(email="john@example.com", phone="123456")
    identity_result = IdentityMatchResult(confidence_score=90, needs_human_review=False, social_profile_links=["https://valid-url.com"])
    company_info = {
        "company_name": "Example Corp",
        "company_domain": "example.com",
        "source_links": ["https://valid-url.com"]
    }
    grouped_evidence = {
        "person_profile": [
            SearchEvidence(query="john", title="John Profile", url="https://valid-url.com", snippet="Valid snippet")
        ]
    }

    summary = summarize_contact(contact, identity_result, company_info, grouped_evidence, config)
    assert summary.run_status == "Phase 3 LLM summary completed"
    assert "https://valid-url.com" in summary.social_profile_links
    assert "https://social-hallucinated.com" not in summary.social_profile_links


def test_summary_preserves_identity_confidence_score(mock_openai):
    """7. Summary preserves identity confidence_score and needs_human_review status."""
    # Fallback path
    fallback_summary = create_fallback_summary(
        ContactInput(email="john@example.com", phone="123456"),
        IdentityMatchResult(confidence_score=85, needs_human_review=False, identity_match_evidence=["Matches email"]),
        {"company_name": "Example Corp", "company_domain": "example.com"}
    )
    assert fallback_summary.confidence_score == 85
    assert fallback_summary.needs_human_review is False
    assert fallback_summary.identity_match_evidence == ["Matches email"]

    # LLM path
    llm_payload = {
        "contact_name": "John Doe",
        "company_name": "Example Corp",
        "source_links": [],
        "social_profile_links": []
    }
    mock_openai.response_content = json.dumps(llm_payload)
    config = AppConfig(openai_api_key="sk-testkey", llm_enabled=True)
    llm_summary = summarize_contact(
        ContactInput(email="john@example.com", phone="123456"),
        IdentityMatchResult(confidence_score=92, needs_human_review=True, identity_match_evidence=["Matches phone"]),
        {"company_name": "Example Corp", "company_domain": "example.com"},
        {},
        config
    )
    assert llm_summary.confidence_score == 92
    assert llm_summary.needs_human_review is True
    assert llm_summary.identity_match_evidence == ["Matches phone"]


def test_main_pipeline_runs_with_llm_disabled(tmp_path):
    """8. Main pipeline can run with LLM disabled."""
    output_excel = tmp_path / "test_output.xlsx"
    config = AppConfig(
        openai_api_key="",
        llm_enabled=False,
        output_excel_path=str(output_excel),
        input_csv_path="data/sample_contacts.csv"
    )
    res = run_pipeline(config=config)
    assert res == 0
    assert output_excel.exists()


@pytest.fixture
def mock_gemini(monkeypatch):
    import sys
    from types import ModuleType

    class MockGenerateContentConfig:
        def __init__(self, **kwargs):
            pass

    class MockModels:
        def __init__(self, outer):
            self.outer = outer

        def generate_content(self, model, contents, config=None):
            class MockResponse:
                text = self.outer.response_text
            return MockResponse()

    class MockClient:
        def __init__(self, api_key=None, **kwargs):
            self.models = MockModels(self)

    # Register mock google.genai modules in sys.modules
    genai_module = ModuleType("genai")
    genai_module.Client = MockClient
    types_module = ModuleType("types")
    types_module.GenerateContentConfig = MockGenerateContentConfig
    genai_module.types = types_module

    if "google" not in sys.modules:
        sys.modules["google"] = ModuleType("google")
    sys.modules["google.genai"] = genai_module
    sys.modules["google.genai.types"] = types_module

    import google
    google.genai = genai_module
    monkeypatch.setattr(google, "genai", genai_module, raising=False)

    MockClient.response_text = "{}"
    return MockClient


def test_gemini_provider_falls_back_when_gemini_api_key_missing(monkeypatch):
    """Gemini provider falls back when GEMINI_API_KEY is missing."""
    for var in [
        "LOCAL_EVIDENCE_MODE",
        "DEMO_MODE",
        "LLM_ENABLED",
        "GHL_ENABLED",
        "SEARCH_API_KEY",
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "LLM_PROVIDER"
    ]:
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    config = load_config()
    assert config.llm_provider == "fallback"

    contact = ContactInput(email="john@example.com", phone="123456")
    identity_result = IdentityMatchResult(confidence_score=75, needs_human_review=False)
    company_info = {"company_name": "Example Corp", "company_domain": "example.com"}
    grouped_evidence = {}

    summary = summarize_contact(contact, identity_result, company_info, grouped_evidence, config)
    assert summary.run_status == "Phase 3 fallback summary completed"


def test_gemini_provider_uses_mocked_json_response_when_key_exists(mock_gemini):
    """Gemini provider uses mocked JSON response when key exists."""
    llm_payload = {
        "contact_name": "Jane Doe",
        "company_name": "Example Corp",
        "recent_interest_summary": "Testing Gemini",
        "social_profile_links": [],
        "source_links": ["https://valid-url.com"]
    }
    mock_gemini.response_text = json.dumps(llm_payload)

    config = AppConfig(
        gemini_api_key="real-gemini-key",
        llm_enabled=True,
        llm_provider="gemini"
    )
    contact = ContactInput(email="john@example.com", phone="123456")
    identity_result = IdentityMatchResult(confidence_score=90, needs_human_review=False)
    company_info = {
        "company_name": "Example Corp",
        "company_domain": "example.com",
        "source_links": ["https://valid-url.com"]
    }
    grouped_evidence = {
        "person_profile": [
            SearchEvidence(query="john", title="Profile", url="https://valid-url.com", snippet="Snippet")
        ]
    }

    summary = summarize_contact(contact, identity_result, company_info, grouped_evidence, config)
    assert summary.run_status == "Phase 3 LLM summary completed"
    assert summary.contact_name == "Jane Doe"
    assert summary.recent_interest_summary == "Testing Gemini"
    assert "https://valid-url.com" in summary.source_links


def test_invalid_gemini_json_triggers_fallback(mock_gemini):
    """Invalid Gemini JSON response triggers fallback."""
    mock_gemini.response_text = "not json"
    config = AppConfig(
        gemini_api_key="real-gemini-key",
        llm_enabled=True,
        llm_provider="gemini"
    )
    contact = ContactInput(email="john@example.com", phone="123456")
    identity_result = IdentityMatchResult(confidence_score=90, needs_human_review=False)
    company_info = {"company_name": "Example Corp", "company_domain": "example.com"}
    grouped_evidence = {}

    summary = summarize_contact(contact, identity_result, company_info, grouped_evidence, config)
    assert summary.run_status == "Phase 3 fallback summary completed"
    assert "LLM summary failed (gemini). Fallback used." in summary.limitations


def test_llm_provider_routing_works(monkeypatch):
    """LLM_PROVIDER routing works based on key presence and explicit config."""
    for var in [
        "LOCAL_EVIDENCE_MODE",
        "DEMO_MODE",
        "LLM_ENABLED",
        "GHL_ENABLED",
        "SEARCH_API_KEY",
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "LLM_PROVIDER"
    ]:
        monkeypatch.delenv(var, raising=False)
    # 1. Default routing when no keys (should resolve to fallback)
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("LLM_PROVIDER", "")
    config = load_config()
    assert config.llm_provider == "fallback"

    # 2. OpenAI key present -> resolves to openai
    monkeypatch.setenv("OPENAI_API_KEY", "sk-valid-key")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("LLM_PROVIDER", "")
    config = load_config()
    assert config.llm_provider == "openai"

    # 3. Gemini key present -> resolves to gemini
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("GEMINI_API_KEY", "real-gemini-key")
    monkeypatch.setenv("LLM_PROVIDER", "")
    config = load_config()
    assert config.llm_provider == "gemini"

    # 4. Explicit LLM_PROVIDER set to gemini but key missing -> resolves to fallback
    monkeypatch.setenv("OPENAI_API_KEY", "sk-valid-key")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    config = load_config()
    assert config.llm_provider == "fallback"


def test_validate_llm_output_overrides_untrusted_names():
    """Verify that validate_llm_output overrides contact name and social links when needs_human_review is True."""
    raw_data = {
        "contact_name": "Accidental Hallucinated Name",
        "social_profile_links": ["https://linkedin.com/in/accidental"],
        "company_name": "Example Corp",
        "source_links": ["https://example.com"]
    }
    contact = ContactInput(email="test@gmail.com", phone=None)
    identity_result = IdentityMatchResult(confidence_score=20, needs_human_review=True)
    evidence_list = [
        SearchEvidence(query="test", title="Some Title", url="https://example.com", snippet="Some snippet")
    ]
    
    validated = validate_llm_output(raw_data, ["https://example.com"], contact, identity_result, evidence_list)
    assert validated["contact_name"] == "Not found from public sources"
    assert validated["social_profile_links"] == []
    assert "Public evidence was insufficient for personal identity verification." in validated["limitations"]


def test_validate_llm_output_resets_ungrounded_company():
    """Verify that validate_llm_output resets company info when company name cannot be found in evidence."""
    raw_data = {
        "contact_name": "John Doe",
        "company_name": "Unrelated Hallucinated Inc",
        "source_links": ["https://example.com"]
    }
    contact = ContactInput(email="john@example.com", phone=None)
    identity_result = IdentityMatchResult(confidence_score=90, needs_human_review=False)
    # Evidence does NOT mention "Unrelated Hallucinated Inc" or "unrelated" or "hallucinated"
    evidence_list = [
        SearchEvidence(query="john", title="John Profile", url="https://example.com", snippet="Snippet mentioning different company")
    ]
    
    validated = validate_llm_output(raw_data, ["https://example.com"], contact, identity_result, evidence_list)
    assert validated["company_name"] == "Not found from public sources"

