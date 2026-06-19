"""Phase 3 structured summarization with OpenAI LLM and safe fallbacks."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from src.config import AppConfig
from src.models import ContactInput, IdentityMatchResult, IntelligenceSummary, SearchEvidence
from src.query_builder import extract_domain_from_email

logger = logging.getLogger("contact_intelligence_agent")


NOT_FOUND = "Not found from public sources"
PHASE_3_LIMITATIONS_FALLBACK = "Phase 3 fallback summary completed (LLM disabled/missing key/error)."


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _unique(values: list[str]) -> list[str]:
    result: list[str] = []
    for value in values:
        if value and value not in result:
            result.append(value)
    return result


def _brief_line(evidence: SearchEvidence) -> str:
    title = evidence.title.strip()
    snippet = evidence.snippet.strip()
    if title and snippet:
        return f"{title}: {snippet[:220]}"
    return title or snippet[:220]


def _extractive_summary(evidence_list: list[SearchEvidence], max_items: int = 2) -> str:
    lines = [_brief_line(evidence) for evidence in evidence_list[:max_items]]
    clean_lines = [line for line in lines if line]
    if not clean_lines:
        return NOT_FOUND
    return "\n".join(clean_lines)


def _all_source_links(
    company_info: dict[str, object],
    grouped_evidence: dict[str, list[SearchEvidence]] | None,
) -> list[str]:
    links: list[str] = []

    company_links = company_info.get("source_links", [])
    if isinstance(company_links, list):
        links.extend(str(link) for link in company_links if link)

    if grouped_evidence:
        for evidence_list in grouped_evidence.values():
            links.extend(evidence.url for evidence in evidence_list if evidence.url)

    from src.identity_matcher import SOCIAL_DOMAINS
    filtered_links: list[str] = []
    for link in _unique(links):
        is_social = any(domain in link.lower() for domain in SOCIAL_DOMAINS)
        if is_social:
            if "/company/" in link.lower():
                filtered_links.append(link)
        else:
            filtered_links.append(link)
    return filtered_links


def create_fallback_summary(
    contact: ContactInput,
    identity_result: IdentityMatchResult,
    company_info: dict[str, object],
    grouped_evidence: dict[str, list[SearchEvidence]] | None = None,
) -> IntelligenceSummary:
    """Create a safe source-grounded fallback summary for the Excel MVP."""

    person_profile_evidence = grouped_evidence.get("person_profile", []) if grouped_evidence else []

    return IntelligenceSummary(
        contact_name=NOT_FOUND,
        email=contact.email or "",
        phone=contact.phone or "",
        social_profile_links=identity_result.social_profile_links,
        recent_interest_summary=_extractive_summary(person_profile_evidence),
        company_name=str(company_info.get("company_name", NOT_FOUND) or NOT_FOUND),
        company_news_summary=str(company_info.get("company_news_summary", NOT_FOUND) or NOT_FOUND),
        budget_funding_signal=str(company_info.get("budget_funding_signal", NOT_FOUND) or NOT_FOUND),
        recent_tender_rfp=str(company_info.get("recent_tender_rfp", NOT_FOUND) or NOT_FOUND),
        source_links=_all_source_links(company_info, grouped_evidence),
        last_updated=_utc_timestamp(),
        confidence_score=identity_result.confidence_score,
        needs_human_review=identity_result.needs_human_review,
        identity_match_evidence=identity_result.identity_match_evidence,
        company_domain=str(company_info.get("company_domain", "") or ""),
        industry=str(company_info.get("industry", NOT_FOUND) or NOT_FOUND),
        company_size=str(company_info.get("company_size", NOT_FOUND) or NOT_FOUND),
        crm_status="CRM dry-run only in Phase 3",
        run_status="Phase 3 fallback summary completed",
        limitations=PHASE_3_LIMITATIONS_FALLBACK,
        llm_provider="fallback",
        llm_enabled=False,
    )


def build_llm_prompt(
    contact: ContactInput,
    identity_result: IdentityMatchResult,
    company_info: dict[str, object],
    grouped_evidence: dict[str, list[SearchEvidence]],
) -> str:
    """Build the prompt for the OpenAI LLM request containing instructions and constraints."""

    from src.company_intelligence import evidence_to_compact_context

    evidence_context = evidence_to_compact_context(grouped_evidence)

    prompt = f"""You are a data extraction system. Your task is to analyze the provided search evidence and generate a structured JSON summary for the contact and company.

Rules:
1. Use ONLY the provided evidence. Do NOT invent facts.
2. Do NOT infer the contact's name only from their email.
3. Do NOT infer the company name only from the domain.
4. Do NOT infer funding, budget signals, tenders, company size, industry, or interests without explicit evidence in the context.
5. If evidence is missing for a field, output exactly "Not found from public sources".
6. Keep "recent_interest_summary" concise (2-3 lines maximum).
7. Keep "company_news_summary", "budget_funding_signal", and "recent_tender_rfp" concise and grounded.
8. Under "source_links", preserve ONLY the exact source URLs that are present in the provided evidence.
9. Mark uncertainty clearly. Do not assume or extrapolate.
10. Return JSON only. Do not include any explanations, preambles, markdown code blocks, or characters outside the JSON structure.

Required JSON Schema:
{{
  "contact_name": "string (the person's full name, or 'Not found from public sources')",
  "social_profile_links": ["list of strings (found URLs of the person's social profiles in evidence)"],
  "recent_interest_summary": "string (2-3 lines of their recent interests, or 'Not found from public sources')",
  "company_name": "string (the company's name, or 'Not found from public sources')",
  "company_news_summary": "string (summary of recent company news, or 'Not found from public sources')",
  "budget_funding_signal": "string (summary of budget or funding signal, or 'Not found from public sources')",
  "recent_tender_rfp": "string (summary of recent tender/RFP, or 'Not found from public sources')",
  "source_links": ["list of strings (URLs from the evidence used to construct this summary)"],
  "industry": "string (the company's industry, or 'Not found from public sources')",
  "company_size": "string (the company's size, or 'Not found from public sources')",
  "limitations": "string (a summary of any missing information or key gaps in the evidence)"
}}

Contact Details:
- Input Email: {contact.email or "None"}
- Input Phone: {contact.phone or "None"}

Public Evidence Context:
{evidence_context}
"""
    return prompt


def validate_llm_output(
    raw_data: dict[str, Any],
    allowed_source_links: list[str],
    contact: ContactInput,
    identity_result: IdentityMatchResult,
    evidence_list: list[SearchEvidence],
) -> dict[str, Any]:
    """Validate and sanitize LLM JSON output.

    Ensures correct types, cleans links, and handles missing fields.
    """
    import re
    from src.identity_matcher import PERSONAL_DOMAINS, GENERIC_USERNAMES

    required_fields = {
        "contact_name": "Not found from public sources",
        "social_profile_links": [],
        "recent_interest_summary": "Not found from public sources",
        "company_name": "Not found from public sources",
        "company_news_summary": "Not found from public sources",
        "budget_funding_signal": "Not found from public sources",
        "recent_tender_rfp": "Not found from public sources",
        "source_links": [],
        "industry": "Not found from public sources",
        "company_size": "Not found from public sources",
        "limitations": "Not found from public sources",
    }

    sanitized: dict[str, Any] = {}

    for field_name, default_val in required_fields.items():
        if field_name not in raw_data:
            sanitized[field_name] = default_val
            continue

        raw_val = raw_data[field_name]

        if isinstance(default_val, list):
            if not isinstance(raw_val, list):
                sanitized[field_name] = []
            else:
                sanitized[field_name] = [str(x).strip() for x in raw_val if x]
        else:
            if raw_val is None:
                sanitized[field_name] = "Not found from public sources"
            else:
                sanitized[field_name] = str(raw_val).strip() or "Not found from public sources"

    # Remove source links that are not present in allowed_source_links
    raw_source_links: list[str] = sanitized["source_links"]
    sanitized["source_links"] = [link for link in raw_source_links if link in allowed_source_links]

    # Filter social profile links to ONLY contain those accepted by identity matcher
    sanitized["social_profile_links"] = [
        link for link in sanitized["social_profile_links"]
        if link in identity_result.social_profile_links
    ]

    # Enforce conservative rules
    raw_email_domain = contact.email.split("@")[-1].lower() if contact.email and "@" in contact.email else ""
    is_personal = raw_email_domain in PERSONAL_DOMAINS if raw_email_domain else False
    email_user = contact.email.split("@")[0].lower() if contact.email else ""
    is_generic = email_user in GENERIC_USERNAMES
    email_domain = extract_domain_from_email(contact.email)

    if identity_result.needs_human_review or is_personal:
        if identity_result.needs_human_review:
            sanitized["contact_name"] = "Not found from public sources"
            sanitized["social_profile_links"] = []

            lim_msg = "Public evidence was insufficient for personal identity verification."
            current_lim = sanitized["limitations"]
            if current_lim == "Not found from public sources":
                sanitized["limitations"] = lim_msg
            elif lim_msg not in current_lim:
                sanitized["limitations"] = f"{current_lim.rstrip('. ')}. {lim_msg}"

    if is_generic:
        sanitized["contact_name"] = "Not found from public sources"
        sanitized["social_profile_links"] = []

    # Verify company name is grounded
    company_name = sanitized["company_name"]
    if company_name != "Not found from public sources" and company_name.strip():
        co_name_lower = company_name.lower().strip()
        clean_name = re.sub(r"\b(inc|ltd|gmbh|llc|corp|corporation|co|company|pty)\b", "", co_name_lower).strip()

        found_company = False
        if not is_personal and email_domain and email_domain in co_name_lower:
            found_company = True
        elif clean_name and len(clean_name) > 2:
            for evidence in evidence_list:
                full_text = (evidence.title + " " + evidence.snippet + " " + evidence.url).lower()
                if clean_name in full_text:
                    found_company = True
                    break

        if not found_company:
            logger.info("Company name '%s' not found in public evidence. Resetting to fallback.", company_name)
            sanitized["company_name"] = "Not found from public sources"
            sanitized["company_news_summary"] = "Not found from public sources"
            sanitized["budget_funding_signal"] = "Not found from public sources"
            sanitized["recent_tender_rfp"] = "Not found from public sources"
            sanitized["industry"] = "Not found from public sources"
            sanitized["company_size"] = "Not found from public sources"

    # If evidence is missing (no source links), replace claims with 'Not found from public sources'
    if not allowed_source_links:
        for key in [
            "contact_name",
            "recent_interest_summary",
            "company_name",
            "company_news_summary",
            "budget_funding_signal",
            "recent_tender_rfp",
            "industry",
            "company_size",
        ]:
            if sanitized[key] != "Not found from public sources":
                sanitized[key] = "Not found from public sources"
        sanitized["limitations"] = "No public source links available. Fallback to default due to no evidence."

    return sanitized


def create_llm_summary(
    contact: ContactInput,
    identity_result: IdentityMatchResult,
    company_info: dict[str, object],
    grouped_evidence: dict[str, list[SearchEvidence]],
    config: AppConfig,
) -> IntelligenceSummary:
    """Query OpenAI API and return a validated IntelligenceSummary."""

    import json
    from openai import OpenAI

    prompt = build_llm_prompt(contact, identity_result, company_info, grouped_evidence)
    client = OpenAI(api_key=config.openai_api_key)

    allowed_source_links = _all_source_links(company_info, grouped_evidence)

    response = client.chat.completions.create(
        model=config.openai_model,
        messages=[
            {"role": "system", "content": "You are a data extraction system that returns JSON only."},
            {"role": "user", "content": prompt},
        ],
        temperature=config.openai_temperature,
        response_format={"type": "json_object"},
    )

    raw_content = response.choices[0].message.content
    if not raw_content:
        raise ValueError("OpenAI returned an empty response")

    parsed_json = json.loads(raw_content)
    all_evidence = []
    for ev_list in grouped_evidence.values():
        all_evidence.extend(ev_list)
    validated_data = validate_llm_output(parsed_json, allowed_source_links, contact, identity_result, all_evidence)

    # Combine validation, identity and details
    return IntelligenceSummary(
        contact_name=validated_data["contact_name"],
        email=contact.email or "",
        phone=contact.phone or "",
        social_profile_links=validated_data["social_profile_links"],
        recent_interest_summary=validated_data["recent_interest_summary"],
        company_name=validated_data["company_name"],
        company_news_summary=validated_data["company_news_summary"],
        budget_funding_signal=validated_data["budget_funding_signal"],
        recent_tender_rfp=validated_data["recent_tender_rfp"],
        source_links=validated_data["source_links"],
        last_updated=_utc_timestamp(),
        confidence_score=identity_result.confidence_score,
        needs_human_review=identity_result.needs_human_review,
        identity_match_evidence=identity_result.identity_match_evidence,
        company_domain=str(company_info.get("company_domain", "") or ""),
        industry=validated_data["industry"],
        company_size=validated_data["company_size"],
        crm_status="CRM dry-run only in Phase 3",
        run_status="Phase 3 LLM summary completed",
        limitations=validated_data["limitations"],
        llm_provider="openai",
        llm_enabled=True,
    )


def create_gemini_llm_summary(
    contact: ContactInput,
    identity_result: IdentityMatchResult,
    company_info: dict[str, object],
    grouped_evidence: dict[str, list[SearchEvidence]],
    config: AppConfig,
) -> IntelligenceSummary:
    """Query Gemini API via google-genai and return a validated IntelligenceSummary."""

    import json
    from google import genai
    from google.genai import types

    prompt = build_llm_prompt(contact, identity_result, company_info, grouped_evidence)
    client = genai.Client(api_key=config.gemini_api_key)

    allowed_source_links = _all_source_links(company_info, grouped_evidence)

    # Call Gemini model
    response = client.models.generate_content(
        model=config.gemini_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )

    raw_content = response.text
    if not raw_content:
        raise ValueError("Gemini returned an empty response")

    parsed_json = json.loads(raw_content)
    all_evidence = []
    for ev_list in grouped_evidence.values():
        all_evidence.extend(ev_list)
    validated_data = validate_llm_output(parsed_json, allowed_source_links, contact, identity_result, all_evidence)

    # Combine validation, identity and details
    return IntelligenceSummary(
        contact_name=validated_data["contact_name"],
        email=contact.email or "",
        phone=contact.phone or "",
        social_profile_links=validated_data["social_profile_links"],
        recent_interest_summary=validated_data["recent_interest_summary"],
        company_name=validated_data["company_name"],
        company_news_summary=validated_data["company_news_summary"],
        budget_funding_signal=validated_data["budget_funding_signal"],
        recent_tender_rfp=validated_data["recent_tender_rfp"],
        source_links=validated_data["source_links"],
        last_updated=_utc_timestamp(),
        confidence_score=identity_result.confidence_score,
        needs_human_review=identity_result.needs_human_review,
        identity_match_evidence=identity_result.identity_match_evidence,
        company_domain=str(company_info.get("company_domain", "") or ""),
        industry=validated_data["industry"],
        company_size=validated_data["company_size"],
        crm_status="CRM dry-run only in Phase 3",
        run_status="Phase 3 LLM summary completed",
        limitations=validated_data["limitations"],
        llm_provider="gemini",
        llm_enabled=True,
    )


def summarize_contact(
    contact: ContactInput,
    identity_result: IdentityMatchResult,
    company_info: dict[str, object],
    grouped_evidence: dict[str, list[SearchEvidence]] | None,
    config: AppConfig,
) -> IntelligenceSummary:
    """Orchestrate between LLM summary and extractive fallback summary based on provider config."""

    import logging

    logger = logging.getLogger("contact_intelligence_agent")

    if config.llm_enabled:
        if config.llm_provider == "openai" and config.openai_api_key:
            try:
                logger.info("Attempting Phase 3.7 OpenAI summary for contact: %s", contact.email or contact.phone)
                evidence_dict = grouped_evidence or {}
                summary = create_llm_summary(contact, identity_result, company_info, evidence_dict, config)
                return summary
            except Exception as err:
                logger.warning(
                    "OpenAI LLM summary failed for %s, falling back to extractive summary. Error: %s",
                    contact.email or contact.phone,
                    err,
                    exc_info=True,
                )
                summary = create_fallback_summary(contact, identity_result, company_info, grouped_evidence)
                summary.run_status = "Phase 3 fallback summary completed"
                summary.limitations = f"LLM summary failed (openai). Fallback used. Error: {err}"
                summary.llm_provider = "openai"
                summary.llm_enabled = True
                return summary

        elif config.llm_provider == "gemini" and config.gemini_api_key:
            try:
                logger.info("Attempting Phase 3.7 Gemini summary for contact: %s", contact.email or contact.phone)
                evidence_dict = grouped_evidence or {}
                summary = create_gemini_llm_summary(contact, identity_result, company_info, evidence_dict, config)
                return summary
            except Exception as err:
                logger.warning(
                    "Gemini LLM summary failed for %s, falling back to extractive summary. Error: %s",
                    contact.email or contact.phone,
                    err,
                    exc_info=True,
                )
                summary = create_fallback_summary(contact, identity_result, company_info, grouped_evidence)
                summary.run_status = "Phase 3 fallback summary completed"
                summary.limitations = f"LLM summary failed (gemini). Fallback used. Error: {err}"
                summary.llm_provider = "gemini"
                summary.llm_enabled = True
                return summary

    # Default fallback when disabled or unsupported/missing key
    logger.info("LLM disabled or missing keys/provider. Using Phase 3 fallback summary.")
    summary = create_fallback_summary(contact, identity_result, company_info, grouped_evidence)
    if getattr(config, "demo_mode", False) or getattr(config, "local_evidence_mode", False):
        summary.llm_provider = "local_fallback"
        summary.llm_enabled = False
        summary.run_status = "Local evidence mode: local corpus + deterministic fallback summary"
        summary.limitations = "Local public evidence corpus used for reproducible review; not live research."
    else:
        summary.run_status = "Phase 3 fallback summary completed"
        summary.limitations = f"Phase 3 fallback summary completed (LLM disabled/missing key/provider={config.llm_provider})"
        summary.llm_provider = config.llm_provider
        summary.llm_enabled = config.llm_enabled
    return summary

