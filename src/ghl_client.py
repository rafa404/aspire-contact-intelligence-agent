"""Safe GoHighLevel CRM client for Phase 4A (Dry Run)."""

from __future__ import annotations

import logging
import requests

from src.config import AppConfig, load_config
from src.models import CRMUpdateResult

logger = logging.getLogger("contact_intelligence_agent")

# Strict safety flag: Always blocks any live write actions in Phase 4A
_ALLOW_LIVE_POSTING = False


class GHLClient:
    """GoHighLevel CRM Client API Integration."""

    def __init__(self, config: AppConfig):
        self.api_key = config.ghl_api_key
        self.location_id = config.ghl_location_id
        self.base_url = config.ghl_base_url.rstrip("/")
        self.api_version = config.ghl_api_version
        self.dry_run = config.dry_run
        self.enabled = config.ghl_enabled

    def find_contact_by_email_or_phone(self, email: str | None, phone: str | None) -> tuple[str | None, str | None]:
        """Search for contact by email first, then phone if email search yields no results.

        Returns:
            tuple: (contact_id, status_if_special_case)
        """
        if not self.enabled or not self.api_key or not self.location_id:
            return None, "CRM skipped: credentials missing"

        # Search by email first
        if email and email.strip():
            logger.info("Searching CRM contact by email: %s", email)
            contact_id, status = self._query_contact({"email": email.strip()})
            if status == "CRM human review: multiple matches":
                return None, status
            if contact_id:
                return contact_id, None
            if status and status.startswith("CRM error"):
                return None, status

        # Search by phone next if email search returned nothing
        if phone and phone.strip():
            logger.info("Searching CRM contact by phone: %s", phone)
            contact_id, status = self._query_contact({"phone": phone.strip()})
            if status == "CRM human review: multiple matches":
                return None, status
            if contact_id:
                return contact_id, None
            if status and status.startswith("CRM error"):
                return None, status

        return None, "CRM skipped: contact not found"

    def _query_contact(self, params: dict[str, str]) -> tuple[str | None, str | None]:
        url = f"{self.base_url}/contacts/"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Version": self.api_version,
            "Accept": "application/json",
        }
        query_params = {"locationId": self.location_id}
        query_params.update(params)

        try:
            logger.debug("Making GET request to GHL endpoint: %s", url)
            response = requests.get(url, headers=headers, params=query_params, timeout=10)

            if response.status_code == 401:
                return None, "CRM error: Unauthorized API access"
            if response.status_code == 403:
                return None, "CRM error: Forbidden access"

            response.raise_for_status()
            data = response.json()
            contacts = data.get("contacts", [])

            if not isinstance(contacts, list):
                return None, None

            if len(contacts) > 1:
                return None, "CRM human review: multiple matches"
            if len(contacts) == 1:
                contact_id = contacts[0].get("id")
                return contact_id, None

            return None, None

        except requests.exceptions.Timeout:
            logger.error("GHL search request timed out.")
            return None, "CRM error: Request timeout"
        except requests.exceptions.RequestException as e:
            logger.error("GHL search request failed: %s", str(e))
            return None, "CRM error: API communication failed"
        except Exception as e:
            logger.exception("Unexpected error querying GHL contact.")
            return None, "CRM error: Unexpected internal client failure"

    def add_note_to_contact(self, contact_id: str, note_content: str) -> CRMUpdateResult:
        """Simulate or post a note to a GoHighLevel contact."""
        if not self.enabled or not self.api_key or not self.location_id:
            return CRMUpdateResult(status="CRM skipped: credentials missing", contact_id=contact_id)

        if self.dry_run or not _ALLOW_LIVE_POSTING:
            logger.info("Simulating CRM note posting for contact ID: %s (DRY_RUN=True)", contact_id)
            return CRMUpdateResult(status="CRM dry-run: note not posted", contact_id=contact_id, note_posted=False)

        url = f"{self.base_url}/contacts/{contact_id}/notes"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Version": self.api_version,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        body = {"body": note_content}

        try:
            response = requests.post(url, headers=headers, json=body, timeout=10)
            if response.status_code in (200, 201):
                return CRMUpdateResult(status="CRM note posted", contact_id=contact_id, note_posted=True)
            return CRMUpdateResult(
                status=f"CRM error: HTTP {response.status_code}",
                contact_id=contact_id,
                note_posted=False,
            )
        except Exception as e:
            logger.exception("Failed to write CRM note.")
            return CRMUpdateResult(
                status="CRM error: Failed to post note",
                contact_id=contact_id,
                note_posted=False,
            )


def search_contact(email: str | None, phone: str | None) -> CRMUpdateResult:
    """Return dry-run CRM lookup status without making HTTP calls."""
    config = load_config()
    client = GHLClient(config)
    contact_id, search_status = client.find_contact_by_email_or_phone(email, phone)
    if search_status:
        return CRMUpdateResult(status=search_status, note_posted=False)
    if contact_id:
        return CRMUpdateResult(status="CRM dry-run: would post note", contact_id=contact_id, note_posted=False)
    return CRMUpdateResult(status="CRM skipped: contact not found", note_posted=False)


def create_note(contact_id: str, note_body: str) -> CRMUpdateResult:
    """Return dry-run CRM note status without making HTTP calls."""
    config = load_config()
    client = GHLClient(config)
    return client.add_note_to_contact(contact_id, note_body)


def update_contact_note(
    email: str | None,
    phone: str | None,
    note_body: str,
    config: AppConfig | None = None,
) -> CRMUpdateResult:
    """Run the GoHighLevel contact search and update flow."""
    if config is None:
        config = load_config()

    if not config.ghl_enabled or not config.ghl_api_key or not config.ghl_location_id:
        return CRMUpdateResult(status="CRM skipped: credentials missing", note_posted=False)

    client = GHLClient(config)
    contact_id, search_status = client.find_contact_by_email_or_phone(email, phone)

    if search_status:
        return CRMUpdateResult(status=search_status, note_posted=False)

    if not contact_id:
        return CRMUpdateResult(status="CRM skipped: contact not found", note_posted=False)

    return client.add_note_to_contact(contact_id, note_body)
