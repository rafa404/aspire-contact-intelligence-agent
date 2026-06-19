# Submission Note - Aspire AI Automation Engineer Assignment

## Project Title
**Source-Grounded Contact and Company Intelligence Agent with No-Cost Local Evidence Retrieval**

## What the Agent Does
The agent is a local retrieval and synthesis pipeline designed to aggregate public, company-level evidence for a contact list and produce structured intelligence reports in Excel format. It is designed to operate safely, protecting data privacy and preventing artificial intelligence hallucinations.

## Key Features
1. **Source Grounding**: Summarization is strictly grounded in search evidence. Missing properties default strictly to `"Not found from public sources"`.
2. **Conservative Identity Matching**: Restricts Gmail/personal and generic corporate contacts from receiving false-positive individual names or unverified social profile links.
3. **No-Cost Local Evidence Retrieval Mode**: Enables reviewers to run the entire pipeline without Tavily, Gemini, OpenAI, or GoHighLevel API keys.
4. **Excel Integrity Safeguards**: Preserves phone number formats using text types to prevent Excel scientific notation conversion.
5. **Dry-Run GoHighLevel Integration**: Fully integrates with GoHighLevel CRM looking up contacts, but operates strictly as a dry-run for safety.

---

## How to Run the No-Cost Local Demo Mode (Recommended)

To run the pipeline offline without any API keys or network requests:

1. Open a PowerShell terminal.
2. Set the environment variables:
   ```powershell
   $env:LOCAL_EVIDENCE_MODE="true"
   $env:DEMO_MODE="false"
   $env:DRY_RUN="true"
   $env:LLM_ENABLED="false"
   $env:GHL_ENABLED="false"
   ```
3. Run the pipeline against the safe business contact CSV:
   ```powershell
   & ".venv310/Scripts/python.exe" run.py data/final_demo_contacts.csv
   ```
4. Find the generated Excel report at:
   `output/contact_intelligence_output.xlsx`

No API keys are required for reviewer local mode.

---

## How to Run the Optional Live API Mode

If you wish to test live web research with Tavily and structured LLM summarization with Gemini or OpenAI:

1. Configure your API keys in the `.env` file (copied from `.env.example`).
2. Set the environment variables:
   ```powershell
   $env:LOCAL_EVIDENCE_MODE="false"
   $env:DEMO_MODE="false"
   $env:DRY_RUN="true"
   $env:LLM_ENABLED="true"
   $env:LLM_PROVIDER="gemini" # or "openai"
   ```
3. Run the pipeline:
   ```powershell
   & ".venv310/Scripts/python.exe" run.py data/final_demo_contacts.csv
   ```

---

## Running the Unit Tests

Execute the network-free test suite to verify the entire system behavior:
```powershell
& ".venv310/Scripts/python.exe" -m pytest
```

---

## CRM Safety & Phase 4B Notice

“GoHighLevel integration is implemented and tested in safe dry-run mode. Live note posting is intentionally disabled until an approved GoHighLevel test contact, API key, and location ID are provided. The repository includes a Phase 4B readiness note for one controlled live CRM note test if required.”

Phase 4B live CRM posting was intentionally not executed to preserve safety and respect submission boundaries. Live note writing is hard-locked in the codebase by:
`_ALLOW_LIVE_POSTING = False`
in [src/ghl_client.py](file:///D:/aspire/Aspire_Contact_Intelligence_Submission/src/ghl_client.py).
