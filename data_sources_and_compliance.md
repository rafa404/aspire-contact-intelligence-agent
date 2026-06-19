# Data Sources & Compliance Guidelines

This document defines the data-source boundaries for the Aspire Contact & Company Intelligence Agent.

## LLM Synthesis & Multi-Provider Compliance

The pipeline supports both **OpenAI** and **Gemini** as structured LLM summarization providers. The compliance boundaries apply equally to both:

- **Source-Grounded Summarization**: Both OpenAI and Gemini must summarize *only* the provided search evidence context. They are strictly prohibited from inventing facts or extrapolating.
- **No-Hallucination Guardrails**:
  - Unsupported or missing evidence properties must default strictly to `"Not found from public sources"`.
  - The models must not infer names, company details, funding, size, or tenders without explicit evidence in the search context.
- **Source Link Traceability**: All source URLs are validated. Any links not present in public search evidence are filtered out to prevent link hallucinations.
- **Social Profile Alignment**: Social profiles returned by the LLM are matched against the candidate list. Unverified profiles are excluded.
- **Key Safety**: API keys for all providers must be loaded from environment variables or `.env`; they must never be hardcoded, logged, or exposed in commits.

## Public-Source Policy & API Terms of Service

- Use public search API results only.
- Do not log in to LinkedIn, Facebook, X, Instagram, CRM tools, or other private platforms to gather contact intelligence.
- Do not bypass platform restrictions or terms of service.
- Do not crawl private, protected, or login-only pages.
- Store source links in Excel for traceability when evidence exists.
- **API Terms of Service & Rate-Limiting**:
  - All integrated API clients (Tavily, Gemini, OpenAI, GoHighLevel) must operate in compliance with their respective developer terms of service.
  - Implement request timeouts (10s) and try-except error catching to handle rate-limiting (e.g., Gemini 503 UNAVAILABLE or GHL 401 Unauthorized API responses) safely without crashing the execution pipeline.

## Identity And Human Review

- Exact email, exact phone, company-domain, and social-profile evidence can increase confidence.
- Social profile URLs are treated as candidates unless exact email or phone evidence is present.
- Low-confidence identity matches remain `Needs Human Review = True`.
- Human review is required before using low-confidence details for outreach or CRM updates.

## API And CRM Safety

- API keys must be loaded from environment variables or `.env`; they must never be hardcoded.
- Logs must not contain API keys or secrets.
- Search API failures should log a clear warning and return empty evidence.
- **CRM Integration Boundaries (Phase 4A)**:
  - CRM data should be used only for matching and note posting. Do not enrich from private CRM data beyond the provided contact identity.
  - Do not post low-confidence intelligence without human review.
  - Always keep source links and limitations in CRM notes.
  - CRM behavior is dry-run only in Phase 4A. Live GoHighLevel note posting is strictly disabled and must be explicitly approved and tested with one safe contact in a later Phase 4B approval.

## Local Evidence Mode Compliance

- **Local Corpus Restrictions**: The local public evidence corpus (`data/local_corpus/`) must contain only publicly permitted, company-level data. No private contact data, personal email addresses, or unpermitted scraper content may be stored or loaded.
- **Evidence Decay Warning**: Local evidence is static and may become stale. It is intended solely for no-cost reproducibility, evaluation, and safe offline demo runs.
- **Search Boundaries**: Live search is completely optional. When `LOCAL_EVIDENCE_MODE` is enabled, the agent executes local lookups exclusively, avoiding all external API calls and their associated costs or platform risks.

