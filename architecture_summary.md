# Project Architecture Summary

This document summarizes the Phase 3 architecture for the Aspire Contact & Company Intelligence Agent.

## Pipeline Flow

```mermaid
graph TD
    A[data/sample_contacts.csv] --> B[src/input_loader.py]
    B --> C[src/query_builder.py]
    B --> H[src/summarizer.py]
    C --> D[src/search_client.py]
    D --> E[src/evidence_collector.py]
    E --> F[src/identity_matcher.py]
    E --> G[src/company_intelligence.py]
    F --> H
    G --> H
    H --> I[src/excel_writer.py]
    H --> J[src/note_formatter.py]
    J --> K[src/ghl_client.py]
    I --> L[output/contact_intelligence_output.xlsx]
```

## Phase 3 Status

### Implemented

- **LLM Structured Summarization**: Leverages OpenAI Chat Completions with JSON format enforcement when configured with `OPENAI_API_KEY` and `LLM_ENABLED=True`.
- **Validation of LLM Output**: Cleans, parses, and formats LLM JSON outputs. Ensures fields match types and schema boundaries.
- **Fail-Safe Fallback Summarization**: Deterministic extractive fallback is triggered when credentials are missing, LLM is disabled, or a failure occurs during execution.
- **Source-Link Preservation**: Filters out any links not present in public search evidence to prevent link hallucinations.
- **No-Hallucination Guardrails**: Prompts and validation strictness prevent model extrapolation, defaulting missing properties to `"Not found from public sources"`.
- **CSV and Excel Upsert**: Reads contacts from `data/sample_contacts.csv` and updates `output/contact_intelligence_output.xlsx` with intact headers.
- **CRM Dry-Run Mode**: HighLevel note formatting and dry-run updating is preserved.

### Deferred

- Live GoHighLevel contact lookup or note posting.
- Browser automation, private/login-wall scraping, screenshots, or screen recordings.
- Frontend/UI design or layout code.
- Database, Docker, FastAPI, deployment, or hosting code.
