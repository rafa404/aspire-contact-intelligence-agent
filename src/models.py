"""Typed data contracts passed between Phase 1 pipeline modules."""

from __future__ import annotations

from dataclasses import dataclass, field

@dataclass
class ContactInput:
    email: str | None
    phone: str | None
    row_index: int | None = None

@dataclass
class SearchEvidence:
    query: str
    title: str
    url: str
    snippet: str
    source_type: str = "placeholder"
    retrieved_at: str | None = None

@dataclass
class IdentityMatchResult:
    social_profile_links: list[str] = field(default_factory=list)
    confidence_score: int = 0
    needs_human_review: bool = True
    identity_match_evidence: list[str] = field(default_factory=list)

@dataclass
class IntelligenceSummary:
    contact_name: str
    email: str
    phone: str
    social_profile_links: list[str]
    recent_interest_summary: str
    company_name: str
    company_news_summary: str
    budget_funding_signal: str
    recent_tender_rfp: str
    source_links: list[str]
    last_updated: str
    confidence_score: int
    needs_human_review: bool
    identity_match_evidence: list[str]
    company_domain: str
    industry: str
    company_size: str
    crm_status: str
    run_status: str
    limitations: str
    llm_provider: str
    llm_enabled: bool

@dataclass
class CRMUpdateResult:
    status: str
    contact_id: str | None = None
    note_posted: bool = False
    error: str | None = None
