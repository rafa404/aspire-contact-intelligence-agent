# GitHub Upload Steps & Checklist

This document contains the exact steps and commands required to upload the clean submission package to GitHub.

## Recommended GitHub Repository

**Repository name**: `aspire-contact-intelligence-agent`

**Repository description**: Python backend automation agent for source-grounded contact and company intelligence with Excel output, local evidence retrieval, and safe GoHighLevel CRM dry-run integration.

Create the repository on GitHub as **empty** (no README, no .gitignore, no license — all are already included here).

---

## Pre-Upload Checklist

Before running any git commands, confirm the following:

- [ ] **No `.env` file** exists in this directory.
- [ ] **No `.venv310` folder** exists in this directory.
- [ ] **No `__pycache__` or `.pytest_cache`** directories exist.
- [ ] **Screenshots** are in `screenshots/`.
- [ ] **Output Excel** exists at `output/contact_intelligence_output.xlsx`.
- [ ] **Local corpus** exists at `data/local_corpus/`.
- [ ] **`_ALLOW_LIVE_POSTING = False`** in `src/ghl_client.py`.
- [ ] **ZIP rebuilt** (`Aspire_Contact_Intelligence_Submission.zip`).

---

## Upload Commands

Run the following in PowerShell from the submission folder:

```powershell
cd "D:\aspire\Aspire_Contact_Intelligence_Submission"
dir -Force
```

Confirm there is no `.env` and no `.venv310`.

```powershell
git init
git add .
git commit -m "Final submission: contact and company intelligence agent"
git branch -M main
git remote add origin YOUR_GITHUB_REPO_URL
git push -u origin main
```

Replace `YOUR_GITHUB_REPO_URL` with your actual GitHub repository URL (e.g., `https://github.com/youruser/aspire-contact-intelligence-agent.git`).

---

## Safety Reminders

- **Do not upload `.env`** — it is excluded by `.gitignore`.
- **Do not upload `.venv310`** — it is excluded by `.gitignore`.
- **Do not upload API keys** — verify no keys exist before pushing.
- **Do not push** until the GitHub repository URL is created and confirmed.
