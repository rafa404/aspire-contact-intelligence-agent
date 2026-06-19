"""No-cost local evidence retrieval from data/local_corpus/ for Phase 3."""

from __future__ import annotations

import os
import json
from src.models import SearchEvidence

def load_local_corpus(local_evidence_path: str) -> list[dict]:
    """Walk the local corpus directory and load all JSON files recursively."""
    corpus: list[dict] = []
    if not os.path.exists(local_evidence_path):
        return corpus

    for root, _, files in os.walk(local_evidence_path):
        for file in files:
            if file.endswith(".json"):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if isinstance(data, list):
                            corpus.extend(data)
                        elif isinstance(data, dict):
                            corpus.append(data)
                except Exception:
                    pass
    return corpus

def search_local_evidence(
    contact_email: str | None,
    phone: str | None,
    local_evidence_path: str,
    top_k: int = 8,
    min_score: float = 0.15,
) -> list[dict]:
    """Perform deterministic keyword-overlap and exact domain matching on the local corpus."""
    corpus = load_local_corpus(local_evidence_path)
    if not corpus:
        return []

    email_domain = ""
    if contact_email and "@" in contact_email:
        email_domain = contact_email.split("@")[-1].strip().lower()

    # Build search query keywords
    keywords: list[str] = []
    if contact_email:
        keywords.append(contact_email.lower())
        if email_domain:
            keywords.append(email_domain)
            parts = email_domain.split(".")
            for p in parts:
                if p not in {"com", "org", "net", "edu", "gov", "co", "io"}:
                    keywords.append(p)
    if phone:
        keywords.append(phone.strip())
        clean_phone = "".join(c for c in phone if c.isdigit())
        if clean_phone:
            keywords.append(clean_phone)

    from src.identity_matcher import PERSONAL_DOMAINS
    is_generic_domain = email_domain in PERSONAL_DOMAINS

    scored_results: list[tuple[float, dict]] = []
    for item in corpus:
        item_domain = str(item.get("domain", "")).strip().lower()
        item_company = str(item.get("company", "")).strip().lower()
        item_title = str(item.get("title", "")).strip().lower()
        item_snippet = str(item.get("snippet", "")).strip().lower()
        item_retrieval_text = str(item.get("retrieval_text", "")).strip().lower()

        # Domain exact match scoring
        exact_domain_match = False
        if email_domain and item_domain and not is_generic_domain:
            if email_domain == item_domain:
                exact_domain_match = True

        score = 0.5 if exact_domain_match else 0.0

        # Term frequency overlap scoring
        text_to_score = " ".join([item_company, item_domain, item_title, item_snippet, item_retrieval_text])
        matches = 0
        for kw in keywords:
            if kw in text_to_score:
                matches += 1

        if keywords:
            score += 0.5 * (matches / len(keywords))

        # Fuzzy matching using rapidfuzz
        try:
            from rapidfuzz import fuzz
            if email_domain and not is_generic_domain:
                email_domain_base = email_domain.split(".")[0]
                item_domain_base = item_domain.split(".")[0]
                ratio_co = fuzz.ratio(email_domain_base, item_company) / 100.0
                ratio_dom = fuzz.ratio(email_domain_base, item_domain_base) / 100.0
                fuzzy_score = max(ratio_co, ratio_dom)
                if fuzzy_score >= 0.70:
                    score = max(score, fuzzy_score)
        except Exception:
            pass

        if score >= min_score:
            scored_results.append((score, item))

    scored_results.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored_results[:top_k]]
