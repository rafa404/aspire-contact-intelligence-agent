# Phase 4B Live CRM Posting Readiness Guidelines

> [!WARNING]
> **DO NOT ENABLE LIVE POSTING WITHOUT EXPLICIT PHASE 4B APPROVAL.**
> Under no circumstances should live writing to the GHL production sub-account be run during Phase 4A testing.

Before transitioning to Phase 4B, review and adhere strictly to the following checklist and safety constraints:

## 1. Safety Configuration
To initiate live testing, the following `.env` configuration values must be set:
```env
GHL_ENABLED=true
GHL_API_KEY=your_active_ghl_api_key
GHL_LOCATION_ID=your_active_ghl_location_id
DRY_RUN=false
```
*Note: Even with `DRY_RUN=false`, the client code safety lock `_ALLOW_LIVE_POSTING` must be explicitly set to `True` in `src/ghl_client.py` before live writes are attempted.*

## 2. Testing Constraints (One Test Contact Only)
- **Single Target**: Live posting must be tested with **exactly one** safe, company-provided test contact first.
- **Never Bulk Post**: Do not run the pipeline in bulk with `DRY_RUN=false` and `_ALLOW_LIVE_POSTING = True`. Run with a single-row CSV to verify first.

## 3. Verification & Backup Procedures
- **Backup CRM Contact**: Export or backup the test CRM contact details before posting to prevent data pollution or accidental overwrite.
- **Verify Formatted Note**: Always run the pipeline in `DRY_RUN=true` first, inspect the Excel output, and verify that the formatted CRM note content is accurate, grounded in public search, and free of hallucinations or placeholders before posting.
- **Screenshot / Recording**: Capture a screenshot or screen recording of the successfully posted timeline note inside the GoHighLevel portal as evidence of the successful integration.
