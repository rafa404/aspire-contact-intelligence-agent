# Aspire Contact & Company Intelligence Agent - One-Page Summary

## Project Title
**Aspire Contact & Company Intelligence Agent (Phase 4A)**

## What the Agent Does
The Contact & Company Intelligence Agent is a Python 3.10 backend automation tool designed to gather, match, and summarize public contact and company intelligence. It processes raw contact details (email/phone), builders search queries to fetch public web data, evaluates identity match confidence, utilizes LLMs (OpenAI or Gemini) to compile source-grounded intelligence notes, and integrates with a simulated GoHighLevel (GHL) CRM timeline note logger.

## Input / Output Flow
```mermaid
graph TD
    A[Input: sample_public_contacts.csv] --> B[Search Queries Builder]
    B --> C[Tavily Public Search API]
    C --> D[Identity Match & Entity Matching]
    D --> E[LLM Provider Selector: Gemini / OpenAI]
    E --> F[Intelligence Summary Generator]
    F --> G[Excel Output: contact_intelligence_output.xlsx]
    F --> H[GoHighLevel CRM Client]
    H --> I[CRM Status Excel Log]
```

## APIs / Providers Used
- **Search Evidence**: Tavily API (default search provider).
- **LLM Structured Summaries**: Google Gemini API (`google-genai` SDK) or OpenAI API (`openai` SDK).
- **CRM Integration**: GoHighLevel Sub-Account V2 API (`services.leadconnectorhq.com`).

## Responsible AI & Compliance Controls
- **Public-Source Only**: Gathering info is strictly limited to public search APIs. Browser session logins, LinkedIn scraping, and crawling behind login walls are completely blocked.
- **Source Grounding**: Summarization is strictly limited to the search context. Placeholders like `"Not found from public sources"` are used for any missing fields to prevent hallucinations.
- **Traceability**: Output Excel and CRM notes explicitly log source links and limitations of the gathered data.

## Human-Review Design
- Low-confidence identity matches automatically flag `Needs Human Review = True`.
- Contacts with multiple matches in the CRM are flagged as `CRM human review: multiple matches`.
- Pipeline summaries separate accounts requiring human review before any marketing or sales outreach is initiated.

## CRM Dry-Run / Live-Posting Safety Design
- **Dry-Run Default**: The environment default is `DRY_RUN=true`.
- **Compile-Time Safety**: An explicit `_ALLOW_LIVE_POSTING = False` code flag in `src/ghl_client.py` completely prevents live note posting in Phase 4A, bypassing any environment configuration changes.
- **Simulated Workflow**: Contact matching by email and phone fallback is performed live, but note generation and posting are simulated.

## Current Limitations
- Free tier Gemini API access is subject to demand-based throttling (503 Server Errors). The pipeline includes a safe fallback path to extractive summaries.
- Search evidence collection requires active internet connections and api credits. If keys are missing, the agent operates in safe mock/fallback mode.

## How to Run
Ensure Python 3.10 is active, then run:
```powershell
# Set up environment variables in .env first, then run the pipeline:
& .venv310\Scripts\python.exe run.py

# Run the complete test suite:
& .venv310\Scripts\python.exe -m pytest
```

## What is Ready and What Requires Approval
- **Ready**: Tavily search integration, OpenAI/Gemini structured summarizers, fallback summary recovery, Excel writers, note formatter, GHL search lookups, GHL posting simulation, and the complete 35-unit test suite.
- **Requires Approval**: Phase 4B approval is required before changing `_ALLOW_LIVE_POSTING = True` and setting `DRY_RUN=false` in production to write live notes to GoHighLevel contacts.
