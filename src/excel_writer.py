"""Excel output writer with email-first, phone-second upsert behavior."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.models import IntelligenceSummary


REQUIRED_COLUMNS = [
    "Contact Name",
    "Email",
    "Phone",
    "Social Profile Links",
    "Recent Interest Summary",
    "Company Name",
    "Company News Summary",
    "Budget / Funding Signal",
    "Recent Tender / RFP",
    "Source Links",
    "Last Updated",
    "Confidence Score",
    "Needs Human Review",
    "Identity Match Evidence",
    "Company Domain",
    "Industry",
    "Company Size",
    "CRM Status",
    "Run Status",
    "Limitations",
    "LLM Provider",
    "LLM Enabled",
]
MAX_CELL_LENGTH = 5000


def _clean_cell(value: Any) -> Any:
    if isinstance(value, str) and len(value) > MAX_CELL_LENGTH:
        return value[: MAX_CELL_LENGTH - 15].rstrip() + "\n[truncated]"
    return value


def _join_list(values: list[str]) -> str:
    deduplicated: list[str] = []
    for value in values:
        if value and value not in deduplicated:
            deduplicated.append(value)
    return str(_clean_cell("\n".join(deduplicated)))


def summary_to_excel_row(summary: IntelligenceSummary) -> dict[str, Any]:
    """Convert an intelligence summary to the required Excel column schema."""

    return {
        "Contact Name": _clean_cell(summary.contact_name),
        "Email": summary.email,
        "Phone": summary.phone,
        "Social Profile Links": _join_list(summary.social_profile_links),
        "Recent Interest Summary": _clean_cell(summary.recent_interest_summary),
        "Company Name": _clean_cell(summary.company_name),
        "Company News Summary": _clean_cell(summary.company_news_summary),
        "Budget / Funding Signal": _clean_cell(summary.budget_funding_signal),
        "Recent Tender / RFP": _clean_cell(summary.recent_tender_rfp),
        "Source Links": _join_list(summary.source_links),
        "Last Updated": summary.last_updated,
        "Confidence Score": summary.confidence_score,
        "Needs Human Review": summary.needs_human_review,
        "Identity Match Evidence": _join_list(summary.identity_match_evidence),
        "Company Domain": summary.company_domain,
        "Industry": _clean_cell(summary.industry),
        "Company Size": _clean_cell(summary.company_size),
        "CRM Status": _clean_cell(summary.crm_status),
        "Run Status": _clean_cell(summary.run_status),
        "Limitations": _clean_cell(summary.limitations),
        "LLM Provider": _clean_cell(summary.llm_provider),
        "LLM Enabled": summary.llm_enabled,
    }


def ensure_output_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure the DataFrame has all assessment columns in the expected order."""

    for column in REQUIRED_COLUMNS:
        if column not in df.columns:
            df[column] = ""

    return df[REQUIRED_COLUMNS].astype(object)


def _read_existing_excel(output_path: Path) -> pd.DataFrame:
    if not output_path.exists():
        return pd.DataFrame(columns=REQUIRED_COLUMNS)

    return pd.read_excel(output_path, dtype=object, keep_default_na=False)


def _normalized_series(df: pd.DataFrame, column: str) -> pd.Series:
    return df[column].fillna("").astype(str).str.strip().str.lower()


def _matching_index(df: pd.DataFrame, row: dict[str, Any]) -> int | None:
    email = str(row.get("Email", "")).strip().lower()
    phone = str(row.get("Phone", "")).strip()

    if email:
        email_matches = df.index[_normalized_series(df, "Email") == email].tolist()
        if email_matches:
            return int(email_matches[0])

    if phone:
        phone_matches = df.index[df["Phone"].fillna("").astype(str).str.strip() == phone].tolist()
        if phone_matches:
            return int(phone_matches[0])

    return None


def _upsert_row(df: pd.DataFrame, row: dict[str, Any]) -> pd.DataFrame:
    df = ensure_output_columns(df)
    row = {column: row.get(column, "") for column in REQUIRED_COLUMNS}
    match_index = _matching_index(df, row)

    if match_index is None:
        return pd.concat([df, pd.DataFrame([row], columns=REQUIRED_COLUMNS)], ignore_index=True)

    for column in REQUIRED_COLUMNS:
        df.at[match_index, column] = row[column]

    return df


def _write_df(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_to_write = ensure_output_columns(df)

    if "Phone" in df_to_write.columns:
        df_to_write["Phone"] = df_to_write["Phone"].fillna("").astype(str).str.strip()

    df_to_write.to_excel(output_path, index=False, engine="openpyxl")

    try:
        import openpyxl
        wb = openpyxl.load_workbook(output_path)
        ws = wb.active

        phone_col_idx = None
        for col in range(1, ws.max_column + 1):
            if ws.cell(row=1, column=col).value == "Phone":
                phone_col_idx = col
                break

        if phone_col_idx:
            for row in range(2, ws.max_row + 1):
                cell = ws.cell(row=row, column=phone_col_idx)
                cell.data_type = "s"
                cell.number_format = "@"

        wb.save(output_path)
        wb.close()
    except Exception as e:
        import logging
        logger = logging.getLogger("contact_intelligence_agent")
        logger.warning("Failed to apply Text cell formatting to Phone column: %s", e)


def upsert_summary_to_excel(summary: IntelligenceSummary, output_path: str) -> None:
    """Create or update a single summary row by email first, then phone."""

    path = Path(output_path)
    df = ensure_output_columns(_read_existing_excel(path))
    df = _upsert_row(df, summary_to_excel_row(summary))
    _write_df(df, path)


def write_summaries_to_excel(summaries: list[IntelligenceSummary], output_path: str) -> None:
    """Write all summaries to Excel, preserving upsert semantics."""

    path = Path(output_path)
    df = ensure_output_columns(_read_existing_excel(path))

    for summary in summaries:
        df = _upsert_row(df, summary_to_excel_row(summary))

    _write_df(df, path)


def write_intelligence_to_excel(summaries: list[IntelligenceSummary], output_path: str) -> bool:
    """Backward-compatible wrapper for the original scaffold function."""

    write_summaries_to_excel(summaries, output_path)
    return True


def upsert_row_by_key(file_path: str, row_dict: dict[str, Any], key_column: str = "Email") -> bool:
    """Backward-compatible generic row upsert helper."""

    path = Path(file_path)
    df = ensure_output_columns(_read_existing_excel(path))
    row = {column: row_dict.get(column, "") for column in REQUIRED_COLUMNS}

    if key_column not in REQUIRED_COLUMNS:
        raise ValueError(f"Unknown key column: {key_column}")

    key_value = str(row.get(key_column, "")).strip()
    match_index = None
    if key_value:
        matches = df.index[df[key_column].fillna("").astype(str).str.strip() == key_value].tolist()
        if matches:
            match_index = int(matches[0])

    if match_index is None:
        df = pd.concat([df, pd.DataFrame([row], columns=REQUIRED_COLUMNS)], ignore_index=True)
    else:
        for column in REQUIRED_COLUMNS:
            df.at[match_index, column] = row[column]

    _write_df(df, path)
    return True
