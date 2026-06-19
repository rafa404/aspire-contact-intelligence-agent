# Final Submission Checklist

- [x] **Repository Ready**: Project files structured cleanly, no unnecessary files or draft scripts committed.
- [x] **Python 3.10 Run Passed**: Executed successfully using `.venv310\Scripts\python.exe run.py`.
- [x] **pytest Passed**: Running `pytest` successfully completes with all 49 unit tests passing cleanly (network-free).
- [x] **Excel Sample Generated**: Verified that `output/contact_intelligence_output.xlsx` exists and contains correct columns (including `LLM Provider` and `LLM Enabled`).
- [x] **Tavily Evidence Verified**: Evidence items and source links collected.
- [x] **Gemini/OpenAI Summaries Verified**: Verified LLM provider runs and structured summaries or safe fallbacks are written. Safely recovers to extractive fallback summary on API errors/rate-limits.
- [x] **GHL Dry-Run Verified**: GHL Client lookup performs GET requests but enforces a safe dry-run note simulation.
- [x] **Live GHL Posting Requires Phase 4B Approval**: Live note writing is hard-blocked by `_ALLOW_LIVE_POSTING = False` in the code.
- [x] **Keys Private**: No keys were exposed during development, and active keys remain private in `.env`.
- [x] **`.env` Private**: Confirmed `.env` is listed in `.gitignore` and is not tracked or staged.
- [x] **Conservative Identity-Matching**: Personal Gmail contacts are restricted to a max score of 20 and blocked from names/social links unless exact email/phone matches are found in the evidence. Generic corporate emails are scoped to company-level intelligence only (no individual person names).
- [x] **Phone Formatting Safety**: Openpyxl writes phone columns with string cell data types (`cell.data_type = 's'`) and text formats (`cell.number_format = '@'`) to prevent scientific notation conversion.
- [x] **No-Cost Local Evidence Mode**: Evaluators can run the pipeline without keys using `LOCAL_EVIDENCE_MODE=true` to retrieve from a local corpus deterministically.
