"""Deterministic identity matching from public search evidence."""

from __future__ import annotations

import logging
import re

from src.models import ContactInput, IdentityMatchResult, SearchEvidence
from src.query_builder import extract_domain_from_email

logger = logging.getLogger("contact_intelligence_agent")

SOCIAL_DOMAINS = (
    "linkedin.com",
    "twitter.com",
    "x.com",
    "facebook.com",
    "instagram.com",
)

PERSONAL_DOMAINS = {
    "gmail.com",
    "yahoo.com",
    "outlook.com",
    "hotmail.com",
    "aol.com",
    "icloud.com",
    "mail.com",
    "zoho.com",
    "protonmail.com",
    "proton.me",
    "yandex.com",
    "live.com",
    "gmx.com",
}

GENERIC_USERNAMES = {
    "press",
    "contact",
    "info",
    "sales",
    "support",
    "admin",
    "jobs",
    "careers",
    "hello",
    "team",
    "marketing",
    "media",
    "billing",
    "office",
    "service",
    "help",
}


def _field_text(evidence: SearchEvidence) -> dict[str, str]:
    return {
        "title": evidence.title.lower(),
        "url": evidence.url.lower(),
        "snippet": evidence.snippet.lower(),
    }


def _combined_text(evidence: SearchEvidence) -> str:
    fields = _field_text(evidence)
    return " ".join(fields.values())


def _is_social_url(url: str) -> bool:
    lower_url = url.lower()
    return any(domain in lower_url for domain in SOCIAL_DOMAINS)


def _extract_social_links(evidence_list: list[SearchEvidence], contact: ContactInput) -> list[str]:
    links: list[str] = []
    url_pattern = re.compile(r"https?://[^\s)>\]]+", re.IGNORECASE)

    def is_invalid_social(url: str) -> bool:
        lower_url = url.lower()
        # Filter out directories, help centers, search pages, login flows, or post lists
        for word in (
            "/dir/",
            "/help/",
            "/company/",
            "/jobs/",
            "/posts/",
            "/share/",
            "/groups/",
            "/login",
            "/signup",
            "/status/",
            "/search?",
        ):
            if word in lower_url:
                return True
        return False

    email = contact.email.lower() if contact.email else None
    email_user = email.split("@")[0] if email else None
    phone = contact.phone if contact.phone else None

    email_domain = extract_domain_from_email(contact.email)
    raw_email_domain = email.split("@")[-1] if email else None
    is_personal = raw_email_domain in PERSONAL_DOMAINS if raw_email_domain else False
    is_generic = email_user in GENERIC_USERNAMES if email_user else False

    for evidence in evidence_list:
        candidates = [evidence.url]
        candidates.extend(url_pattern.findall(evidence.snippet))

        for candidate in candidates:
            normalized = candidate.rstrip(".,;")
            if _is_social_url(normalized) and not is_invalid_social(normalized):
                text = (evidence.title + " " + evidence.snippet + " " + evidence.url).lower()

                has_email = email in text if email else False
                has_phone = phone in text if phone else False

                has_username = False
                if email_user and len(email_user) > 4:
                    if email_user in text:
                        has_username = True

                accepted = False
                if is_personal:
                    # Personal email: accept only if exact email or phone is found in the search result
                    if has_email or has_phone:
                        accepted = True
                elif is_generic:
                    # Generic company email: do NOT accept individual person profiles!
                    accepted = False
                else:
                    # Custom corporate email: accept if email, phone, domain, or strong username matches
                    domain = email_domain
                    has_domain = domain in text if domain else False
                    if (not email and not phone) or has_email or has_phone or has_domain or has_username:
                        accepted = True

                if accepted and normalized not in links:
                    links.append(normalized)

    return links


def _matching_unique_urls(contact: ContactInput, domain: str | None, evidence_list: list[SearchEvidence]) -> set[str]:
    matching_urls: set[str] = set()
    email = contact.email.lower() if contact.email else None
    phone = contact.phone.lower() if contact.phone else None

    for evidence in evidence_list:
        text = _combined_text(evidence)
        if (email and email in text) or (phone and phone in text) or (domain and domain in text):
            matching_urls.add(evidence.url)
        elif _is_social_url(evidence.url):
            # Only match filtered social URLs
            lower_url = evidence.url.lower()
            is_valid = True
            for word in ("/dir/", "/help/", "/company/", "/jobs/", "/posts/", "/share/", "/groups/", "/login", "/signup"):
                if word in lower_url:
                    is_valid = False
                    break
            if is_valid:
                matching_urls.add(evidence.url)

    return matching_urls


def score_identity_match(contact: ContactInput, evidence_list: list[SearchEvidence]) -> int:
    """Score deterministic identity signals from search evidence conservatively."""

    if not evidence_list:
        return 0

    email = contact.email.lower() if contact.email else ""
    phone = contact.phone.lower() if contact.phone else ""
    email_domain = extract_domain_from_email(contact.email)
    email_user = email.split("@")[0] if email else ""

    raw_email_domain = email.split("@")[-1] if email else ""
    is_personal = raw_email_domain in PERSONAL_DOMAINS if raw_email_domain else False
    is_generic = email_user in GENERIC_USERNAMES if email_user else False

    email_exact_found = False
    phone_exact_found = False
    domain_found = False
    profile_associated = False

    for evidence in evidence_list:
        text = _combined_text(evidence)
        url = evidence.url.lower()

        if email and email in text:
            email_exact_found = True
        if phone and phone in text:
            phone_exact_found = True
        if email_domain and not is_personal and email_domain in text:
            domain_found = True

        if _is_social_url(url):
            is_valid = True
            for word in (
                "/dir/",
                "/help/",
                "/company/",
                "/jobs/",
                "/posts/",
                "/share/",
                "/groups/",
                "/login",
                "/signup",
            ):
                if word in url:
                    is_valid = False
                    break

            if is_valid:
                if is_personal:
                    if (email and email in text) or (phone and phone in text):
                        profile_associated = True
                elif is_generic:
                    pass
                else:
                    if (
                        (email and email in text)
                        or (phone and phone in text)
                        or (email_domain and email_domain in text)
                    ):
                        profile_associated = True

    score = 0

    if is_generic:
        # Generic corporate: max 85 (highly confident company domain search, no person info)
        if domain_found or email_exact_found:
            score = 85
        else:
            score = 30
    elif is_personal:
        # Personal Gmail/Yahoo: max 20 without exact email/phone matched, max 85 with exact matched
        if email_exact_found or phone_exact_found:
            if profile_associated:
                score = 85
            else:
                score = 70
        else:
            score = 20
    else:
        # Custom corporate email
        if email_exact_found or phone_exact_found:
            if profile_associated or domain_found:
                score = 90
            else:
                score = 80
        elif domain_found:
            if profile_associated:
                score = 75
            else:
                score = 50
        else:
            score = 25

    return score


def _append_note(notes: list[str], note: str) -> None:
    if note not in notes:
        notes.append(note)


def _build_evidence_notes(
    contact: ContactInput,
    evidence_list: list[SearchEvidence],
    score: int,
) -> list[str]:
    if not evidence_list:
        return ["No public evidence available from configured public search in Phase 2."]

    notes: list[str] = []
    domain = extract_domain_from_email(contact.email)

    for evidence in evidence_list:
        fields = _field_text(evidence)
        if contact.email:
            email = contact.email.lower()
            for field_name, value in fields.items():
                if email in value:
                    _append_note(notes, f"Email found in result {field_name}: {evidence.url}")

        if contact.phone:
            phone = contact.phone.lower()
            for field_name, value in fields.items():
                if phone in value:
                    _append_note(notes, f"Phone found in result {field_name}: {evidence.url}")

        if domain:
            for field_name, value in fields.items():
                if domain in value:
                    _append_note(notes, f"Company domain found in {field_name}: {evidence.url}")

        if "linkedin.com/in" in evidence.url.lower():
            _append_note(notes, f"LinkedIn profile candidate: {evidence.url}")
        elif _is_social_url(evidence.url):
            _append_note(notes, f"Social profile candidate: {evidence.url}")

    if not notes:
        notes.append("Evidence collected but no deterministic identity signals matched.")

    notes.append(f"Identity confidence score: {score}.")
    return notes


def match_identity(contact: ContactInput, evidence_list: list[SearchEvidence]) -> IdentityMatchResult:
    """Return identity signals conservatively."""

    raw_email_domain = contact.email.split("@")[-1].lower() if contact.email and "@" in contact.email else ""
    is_personal = raw_email_domain in PERSONAL_DOMAINS if raw_email_domain else False

    score = score_identity_match(contact, evidence_list)
    social_links = _extract_social_links(evidence_list, contact)

    # Enforce conservative human review rules:
    # Personal contacts require human review unless score is >= 80 (exact match verified)
    # Corporate contacts require human review if score is < 60
    if is_personal:
        needs_review = score < 80
    else:
        needs_review = score < 60

    return IdentityMatchResult(
        social_profile_links=social_links,
        confidence_score=score,
        needs_human_review=needs_review,
        identity_match_evidence=_build_evidence_notes(contact, evidence_list, score),
    )


def calculate_confidence(email: str, resolved_name: str, found_profiles: list[str]) -> float:
    """Legacy helper retained for older scaffold callers."""

    if not resolved_name:
        return 0.0

    score = 20
    if email:
        score += 20
    if found_profiles:
        score += 20

    return min(score, 100) / 100
