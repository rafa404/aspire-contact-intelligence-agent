"""Configuration loading for the Phase 1 backend pipeline."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class AppConfig:
    """Runtime configuration loaded from environment variables."""

    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    openai_temperature: float = 0.2
    llm_enabled: bool = False
    llm_provider: str = "openai"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    search_api_key: str = ""
    search_provider: str = "tavily"
    ghl_enabled: bool = False
    ghl_api_key: str = ""
    ghl_location_id: str = ""
    ghl_base_url: str = "https://services.leadconnectorhq.com"
    ghl_api_version: str = "2021-04-15"
    dry_run: bool = True
    output_excel_path: str = "output/contact_intelligence_output.xlsx"
    input_csv_path: str = "data/sample_contacts.csv"
    demo_mode: bool = False
    demo_evidence_path: str = "data/demo_cached_evidence.json"
    local_evidence_mode: bool = False
    local_evidence_path: str = "data/local_corpus"
    local_retrieval_top_k: int = 8
    local_retrieval_min_score: float = 0.15


def _parse_bool(value: str | None, default: bool = True) -> bool:
    if value is None:
        return default

    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes", "y"}:
        return True
    if normalized in {"false", "0", "no", "n"}:
        return False
    return default


def _parse_float(value: str | None, default: float = 0.2) -> float:
    if value is None:
        return default
    try:
        return float(value.strip())
    except ValueError:
        return default


def _is_empty_or_placeholder(key: str) -> bool:
    if not key:
        return True
    normalized = key.strip().lower()
    return "paste_your" in normalized or "placeholder" in normalized


def load_config() -> AppConfig:
    """Load configuration safely without requiring Phase 2+ API keys."""

    load_dotenv()

    openai_api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if _is_empty_or_placeholder(openai_api_key):
        openai_api_key = ""
    openai_model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip() or "gpt-4.1-mini"
    openai_temp_env = os.getenv("OPENAI_TEMPERATURE")
    openai_temperature = _parse_float(openai_temp_env, default=0.2)

    gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if _is_empty_or_placeholder(gemini_api_key):
        gemini_api_key = ""
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash").strip() or "gemini-1.5-flash"

    # Resolve LLM provider routing
    llm_provider_env = os.getenv("LLM_PROVIDER", "").strip().lower()
    if llm_provider_env:
        llm_provider = llm_provider_env
    else:
        if openai_api_key:
            llm_provider = "openai"
        elif gemini_api_key:
            llm_provider = "gemini"
        else:
            llm_provider = "fallback"

    # Apply fallback safety downgrades
    if llm_provider == "openai" and not openai_api_key:
        llm_provider = "fallback"
    elif llm_provider == "gemini" and not gemini_api_key:
        llm_provider = "fallback"
    elif llm_provider not in {"openai", "gemini"}:
        llm_provider = "fallback"

    # Resolve LLM Enabled default
    llm_enabled_env = os.getenv("LLM_ENABLED")
    if llm_enabled_env is not None:
        llm_enabled = _parse_bool(llm_enabled_env, default=True)
    else:
        llm_enabled = (llm_provider != "fallback")

    search_api_key = os.getenv("SEARCH_API_KEY", "").strip()
    if _is_empty_or_placeholder(search_api_key):
        search_api_key = ""

    ghl_enabled_env = os.getenv("GHL_ENABLED")
    ghl_enabled = _parse_bool(ghl_enabled_env, default=False)

    ghl_api_key = os.getenv("GHL_API_KEY", "").strip()
    if _is_empty_or_placeholder(ghl_api_key):
        ghl_api_key = ""

    ghl_location_id = os.getenv("GHL_LOCATION_ID", "").strip()
    if _is_empty_or_placeholder(ghl_location_id):
        ghl_location_id = ""

    ghl_base_url = os.getenv("GHL_BASE_URL", "").strip()
    if not ghl_base_url:
        ghl_base_url = "https://services.leadconnectorhq.com"

    ghl_api_version = os.getenv("GHL_API_VERSION", "").strip()
    if not ghl_api_version:
        ghl_api_version = "2021-04-15"

    demo_mode = _parse_bool(os.getenv("DEMO_MODE"), default=False)
    demo_evidence_path = os.getenv("DEMO_EVIDENCE_PATH", "data/demo_cached_evidence.json").strip() or "data/demo_cached_evidence.json"
    local_evidence_mode = _parse_bool(os.getenv("LOCAL_EVIDENCE_MODE"), default=False)
    local_evidence_path = os.getenv("LOCAL_EVIDENCE_PATH", "data/local_corpus").strip() or "data/local_corpus"
    
    local_retrieval_top_k_env = os.getenv("LOCAL_RETRIEVAL_TOP_K")
    try:
        local_retrieval_top_k = int(local_retrieval_top_k_env.strip()) if local_retrieval_top_k_env else 8
    except ValueError:
        local_retrieval_top_k = 8
        
    local_retrieval_min_score_env = os.getenv("LOCAL_RETRIEVAL_MIN_SCORE")
    local_retrieval_min_score = _parse_float(local_retrieval_min_score_env, default=0.15)

    if demo_mode or local_evidence_mode:
        llm_enabled = False
        llm_provider = "fallback"

    return AppConfig(
        openai_api_key=openai_api_key,
        openai_model=openai_model,
        openai_temperature=openai_temperature,
        llm_enabled=llm_enabled,
        llm_provider=llm_provider,
        gemini_api_key=gemini_api_key,
        gemini_model=gemini_model,
        search_api_key=search_api_key,
        search_provider=os.getenv("SEARCH_PROVIDER", "tavily").strip().lower() or "tavily",
        ghl_enabled=ghl_enabled,
        ghl_api_key=ghl_api_key,
        ghl_location_id=ghl_location_id,
        ghl_base_url=ghl_base_url,
        ghl_api_version=ghl_api_version,
        dry_run=_parse_bool(os.getenv("DRY_RUN"), default=True),
        output_excel_path=os.getenv(
            "OUTPUT_EXCEL_PATH",
            "output/contact_intelligence_output.xlsx",
        ).strip()
        or "output/contact_intelligence_output.xlsx",
        input_csv_path=os.getenv("INPUT_CSV_PATH", "data/sample_contacts.csv").strip()
        or "data/sample_contacts.csv",
        demo_mode=demo_mode,
        demo_evidence_path=demo_evidence_path,
        local_evidence_mode=local_evidence_mode,
        local_evidence_path=local_evidence_path,
        local_retrieval_top_k=local_retrieval_top_k,
        local_retrieval_min_score=local_retrieval_min_score,
    )
