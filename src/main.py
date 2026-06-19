"""Main orchestration for the Phase 3 backend pipeline."""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass

from src.company_intelligence import build_company_intelligence, build_placeholder_company_intelligence
from src.config import AppConfig, load_config
from src.evidence_collector import collect_evidence, group_evidence
from src.excel_writer import write_summaries_to_excel
from src.ghl_client import update_contact_note
from src.identity_matcher import match_identity
from src.input_loader import load_contacts_from_csv
from src.logger import setup_logger
from src.models import ContactInput, IdentityMatchResult, IntelligenceSummary
from src.note_formatter import format_crm_note
from src.query_builder import build_queries
from src.summarizer import create_fallback_summary, summarize_contact


logger = setup_logger()


@dataclass
class ProcessedContact:
    summary: IntelligenceSummary
    evidence_count: int = 0


def _failed_summary(contact: ContactInput, error: Exception) -> IntelligenceSummary:
    identity_result = IdentityMatchResult(
        confidence_score=0,
        needs_human_review=True,
        identity_match_evidence=[f"Contact processing failed: {error}"],
    )
    company_info = build_placeholder_company_intelligence(contact)
    summary = create_fallback_summary(contact, identity_result, company_info, grouped_evidence=None)
    summary.run_status = "Phase 3 fallback summary failed"
    summary.crm_status = "CRM not attempted"
    summary.limitations = f"{summary.limitations} Contact processing error: {error}"
    return summary


def process_contact(contact: ContactInput, config: AppConfig) -> ProcessedContact:
    """Process one contact through the Phase 3 search-evidence pipeline."""

    queries = build_queries(contact)
    logger.info(
        "Processing row %s with %s public-search queries.",
        contact.row_index or "unknown",
        len(queries),
    )

    evidence = collect_evidence(contact)
    grouped = group_evidence(evidence)
    profile_evidence = grouped.get("person_profile", [])
    identity_result = match_identity(contact, profile_evidence or evidence)
    company_info = build_company_intelligence(contact, grouped)
    summary = summarize_contact(contact, identity_result, company_info, grouped, config)
    note_body = format_crm_note(summary)
    crm_result = update_contact_note(contact.email, contact.phone, note_body, config)
    summary.crm_status = crm_result.status
    return ProcessedContact(summary=summary, evidence_count=len(evidence))


def _print_final_summary(
    contacts_loaded: int,
    processed_contacts: list[ProcessedContact],
    output_excel_path: str,
    config: AppConfig,
) -> None:
    summaries = [processed.summary for processed in processed_contacts]
    crm_counts = Counter(summary.crm_status for summary in summaries)
    human_review_count = sum(1 for summary in summaries if summary.needs_human_review)
    total_evidence_items = sum(processed.evidence_count for processed in processed_contacts)
    unique_source_links = {
        link for summary in summaries for link in summary.source_links if link
    }

    llm_count = sum(1 for summary in summaries if summary.run_status == "Phase 3 LLM summary completed")
    fallback_count = sum(
        1 for summary in summaries if summary.run_status == "Phase 3 fallback summary completed"
    )

    print("Phase 3 run summary")
    print(f"Total contacts loaded: {contacts_loaded}")
    print(f"Total summaries written: {len(summaries)}")
    print(f"Output Excel path: {output_excel_path}")
    print(f"Human review count: {human_review_count}")
    print(f"Total evidence items collected: {total_evidence_items}")
    print(f"Total unique source links: {len(unique_source_links)}")
    if config.local_evidence_mode:
        print("Evidence source: local_corpus")
    elif config.demo_mode:
        print("Evidence source: demo_cache")
    else:
        print(f"Search provider: {config.search_provider}")
    print(f"Dry run: {config.dry_run}")
    print(f"LLM enabled: {config.llm_enabled}")
    print(f"LLM provider: {config.llm_provider}")
    print(f"LLM summaries used count: {llm_count}")
    print(f"Fallback summaries used count: {fallback_count}")
    print("CRM status counts:")
    if not crm_counts:
        print("  None: 0")
        return

    for status, count in sorted(crm_counts.items()):
        print(f"  {status}: {count}")


def run_pipeline(input_csv_path: str | None = None, config: AppConfig | None = None) -> int:
    """Run the full Phase 3 batch pipeline."""

    config = config or load_config()
    csv_path = input_csv_path or config.input_csv_path
    logger.info("Starting Phase 3 Contact Intelligence Agent pipeline.")
    logger.info("Input CSV: %s", csv_path)
    logger.info("Output Excel: %s", config.output_excel_path)
    if config.local_evidence_mode:
        logger.info("Evidence source: local_corpus")
    elif config.demo_mode:
        logger.info("Evidence source: demo_cache")
    else:
        logger.info("Search provider: %s", config.search_provider)
    logger.info("Dry run: %s", config.dry_run)

    contacts = load_contacts_from_csv(csv_path)
    processed_contacts: list[ProcessedContact] = []

    for contact in contacts:
        try:
            processed_contacts.append(process_contact(contact, config))
        except Exception as error:
            logger.exception("Failed to process CSV row %s.", contact.row_index)
            processed_contacts.append(ProcessedContact(summary=_failed_summary(contact, error), evidence_count=0))

    summaries = [processed.summary for processed in processed_contacts]
    write_summaries_to_excel(summaries, config.output_excel_path)
    _print_final_summary(len(contacts), processed_contacts, config.output_excel_path, config)
    logger.info("Phase 3 pipeline completed.")
    return 0


def main() -> int:
    """CLI entrypoint."""

    config = load_config()
    input_csv_path = sys.argv[1] if len(sys.argv) > 1 else config.input_csv_path
    return run_pipeline(input_csv_path=input_csv_path, config=config)
