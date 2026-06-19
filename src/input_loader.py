"""CSV input loading and normalization."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from src.logger import setup_logger
from src.models import ContactInput


logger = setup_logger(__name__)
EXPECTED_COLUMNS = {"email", "phone"}


def normalize_email(email: Any) -> str | None:
    """Strip and lowercase email values, returning None for blanks."""

    if email is None:
        return None

    normalized = str(email).strip().lower()
    return normalized or None


def normalize_phone(phone: Any) -> str | None:
    """Strip phone values, returning None for blanks, ignoring scientific notation."""

    if phone is None:
        return None

    normalized = str(phone).strip()

    if "e+" in normalized.lower() or "e-" in normalized.lower():
        logger.warning("Scientific notation phone number ignored: %s", normalized)
        return None

    return normalized or None


def is_valid_contact(email: str | None, phone: str | None) -> bool:
    """A Phase 1 contact is usable when email or phone is present."""

    return bool(email or phone)


def _validate_columns(fieldnames: list[str] | None) -> dict[str, str]:
    if not fieldnames:
        raise ValueError("CSV is empty or missing a header row. Expected columns: email, phone.")

    normalized_to_original = {column.strip().lower(): column for column in fieldnames}
    missing_columns = EXPECTED_COLUMNS - set(normalized_to_original)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(
            f"CSV missing required column(s): {missing}. Expected columns: email, phone."
        )

    return normalized_to_original


def load_contacts_from_csv(path: str) -> list[ContactInput]:
    """Load normalized contacts from a CSV file with email and phone columns."""

    csv_path = Path(path)
    contacts: list[ContactInput] = []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        column_map = _validate_columns(reader.fieldnames)
        email_column = column_map["email"]
        phone_column = column_map["phone"]

        for row_index, row in enumerate(reader, start=2):
            email = normalize_email(row.get(email_column))
            phone = normalize_phone(row.get(phone_column))

            if not is_valid_contact(email, phone):
                logger.info("Skipping CSV row %s because email and phone are both blank.", row_index)
                continue

            contacts.append(ContactInput(email=email, phone=phone, row_index=row_index))

    return contacts
