# Aspire Contact & Company Intelligence Agent

Python 3.10 backend automation for contact and company intelligence assessment.

This repository is backend-only. It has no frontend, browser automation, Docker setup, database, FastAPI service, or deployment layer.

## Current Status (Phase 4A)
- **Tavily Public Search**: Fully integrated and verified.
- **Gemini & OpenAI LLM structured summaries**: Fully integrated with safe extractive fallback logic.
- **GoHighLevel CRM Integration**: Fully integrated in **Dry-Run mode**.
- **Safety Lock**: Live posting remains disabled (`_ALLOW_LIVE_POSTING = False`). Live posting requires explicit Phase 4B approval.
- **Test Suite**: 49/49 unit tests passing.
- **Excel Output**: Outputs full intelligence summaries (including new `LLM Provider` and `LLM Enabled` columns) to `output/contact_intelligence_output.xlsx`.

## Recommended Python 3.10 Setup

Python 3.13 may work but Python 3.10 is the verified target environment for this project.

To set up the clean Python 3.10 virtual environment `.venv310`, run the following commands from the repository root:

```powershell
# Use your Python 3.10 path (adjust as needed)
python --version
python -m venv .venv310
.\.venv310\Scripts\Activate.ps1
python --version
pip install -r requirements.txt
python run.py
pytest
```

---

## Run Modes

The agent supports three execution modes to accommodate different assessment and evaluation scenarios:

### A. No-Cost Local Evidence Mode (LOCAL_EVIDENCE_MODE)
This mode retrieves public evidence from a local corpus without querying any external search or LLM APIs.
- **No API keys required** (Tavily, Gemini, OpenAI, and GoHighLevel are bypassed).
- Searches local public evidence files under `data/local_corpus/`.
- Uses deterministic fallback summarization.
- Populates source links and preserves phone text formatting in the Excel output.
- CRM remains strictly dry-run/skipped.
- *This is reproducible local retrieval, not live web research.*

To run in this mode, set the environment variables and run:
```powershell
$env:LOCAL_EVIDENCE_MODE="true"
$env:DEMO_MODE="false"
$env:DRY_RUN="true"
$env:LLM_ENABLED="false"
$env:GHL_ENABLED="false"
& ".venv310\Scripts\python.exe" run.py data/final_demo_contacts.csv
```

### B. Demo Cached Mode (DEMO_MODE)
This mode uses a pre-compiled JSON file containing cached search evidence.
- **No API keys required**.
- Uses cached evidence from `data/demo_cached_evidence.json`.
- Forces deterministic fallback summarization and writes results to Excel.

To run:
```powershell
$env:DEMO_MODE="true"
$env:LOCAL_EVIDENCE_MODE="false"
$env:DRY_RUN="true"
$env:LLM_ENABLED="false"
$env:GHL_ENABLED="false"
& ".venv310\Scripts\python.exe" run.py data/final_demo_contacts.csv
```

### C. Live API Mode
Uses real external APIs when keys are available in `.env`.
- Optional only.
- May consume API credits for Tavily, Gemini, or OpenAI.
- GoHighLevel CRM remains in dry-run only mode.

### D. CRM Mode
Phase 4A dry-run only. Phase 4B (live note posting) is not implemented.

---

## Phase 3 LLM Structured Summarization

Phase 3 introduces LLM structured summarization. By default, the application supports **OpenAI** (`gpt-4.1-mini`) and **Gemini** (`gemini-1.5-flash`) APIs for generating structured intelligence summaries.

### API Billing & Free Options
- **OpenAI API Key**: OpenAI API requires a developer account with credit balance. Note that **ChatGPT Plus subscriptions do not automatically provide OpenAI API credits**.
- **Gemini API Key**: If you do not wish to pay for OpenAI API credits, you can use the **Gemini API** as an optional low-cost or free LLM provider.

### LLM Constraints & Compliance
- **Grounded in Evidence**: The LLM summarizes *only* the provided public search evidence. It does not invent facts.
- **No Hallucinations**: It does not infer contact names, company details, funding, size, or tenders without evidence.
- **Traceability**: All source URLs are validated and preserved. Hallucinated links are automatically removed.
- **Safe Fallback**: Any missing fields or empty evidence default strictly to `"Not found from public sources"`.
- **CRM Integration**: GoHighLevel remains in dry-run only mode.

---

## Running with Environment Keys

A local `.env` file is used to manage credentials. **Never commit `.env` or expose active keys to source control.**

### A. Run Without Keys (Fallback Mode)
- Default behavior when no keys are configured.
- No live search evidence is collected.
- Extractive summaries are used instead of LLM calls.
- CRM remains strictly dry-run.

### B. Enable Tavily Public Search
To collect search evidence, set the following variables in your local `.env`:
```env
SEARCH_PROVIDER=tavily
SEARCH_API_KEY=your_tavily_key_here
DRY_RUN=true
```
Run the pipeline:
```powershell
python run.py
```
*Note: A search provider API key (like Tavily) is required to compile public evidence and source links. LLM providers summarize evidence but do not replace search evidence collection.*

### C. Enable OpenAI Summarization
To enable OpenAI-based structured summaries, set the following variables in your local `.env`:
```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_openai_key_here
OPENAI_MODEL=gpt-4.1-mini
LLM_ENABLED=true
DRY_RUN=true
```

### D. Enable Gemini Summarization
To enable Gemini-based structured summaries, set the following variables in your local `.env`:
```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_key_here
GEMINI_MODEL=gemini-1.5-flash
LLM_ENABLED=true
DRY_RUN=true
```
Run the pipeline:
```powershell
python run.py
```
**Expected Output**: The terminal will print `LLM enabled: True`, `LLM provider: gemini`, and the `LLM summaries used count` will increase.

---

---

## Phase 4A GoHighLevel CRM Integration (Dry Run Only)

Phase 4A introduces a GoHighLevel (GHL) CRM integration layer. It allows searching for sub-account contacts by email or phone and compiling source-grounded timeline notes, but **runs strictly in dry-run mode**.

### CRM Environment Variables
To configure the GHL client, add the following to your local `.env` file:
```env
GHL_ENABLED=true
GHL_API_KEY=your_ghl_api_key
GHL_LOCATION_ID=your_ghl_sub_account_location_id
GHL_BASE_URL=https://services.leadconnectorhq.com
GHL_API_VERSION=2021-04-15
DRY_RUN=true
```

### Safety and Security Boundaries
- **Keep DRY_RUN=true**: `DRY_RUN` must remain set to `true`. Live CRM writing (posting notes) is disabled at the code level (`_ALLOW_LIVE_POSTING = False`) and requires explicit approval in a subsequent Phase 4B stage before any write calls can be made.
- **Tolerate Missing Credentials**: If `GHL_ENABLED=false` or if GHL credentials are empty or placeholders, the pipeline will degrade gracefully to `CRM skipped: credentials missing` and write this status to the output Excel file instead of raising errors or crashing.
- **Keep `.env` Private**: Never commit `.env` or print active credentials in console logs.

---

## Sample Contacts Compliance Guidance
- **Do not use random private personal contacts** without explicit permission.
- **Prefer company-provided test contacts** from Aspire.
- **Public business contacts** from official company pages are acceptable for testing.
- Current `test@example.com` rows in the CSV are only placeholders and will not produce meaningful intelligence.

---

## Tests

To run the test suite (network-free):
```powershell
pytest
```
