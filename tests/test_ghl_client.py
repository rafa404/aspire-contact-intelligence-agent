"""Unit tests for the GoHighLevel CRM integration client."""

from __future__ import annotations

import pytest
import requests

from src.config import AppConfig
from src.ghl_client import update_contact_note


class MockResponse:
    def __init__(self, json_data: dict, status_code: int = 200):
        self.json_data = json_data
        self.status_code = status_code

    def json(self) -> dict:
        return self.json_data

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"HTTP {self.status_code}")


def test_ghl_disabled_skips_safely():
    config = AppConfig(ghl_enabled=False, ghl_api_key="key", ghl_location_id="loc")
    res = update_contact_note("test@example.com", "123", "note body", config)
    assert res.status == "CRM skipped: credentials missing"
    assert not res.note_posted


def test_ghl_missing_credentials_skips_safely():
    config = AppConfig(ghl_enabled=True, ghl_api_key="", ghl_location_id="loc")
    res = update_contact_note("test@example.com", "123", "note body", config)
    assert res.status == "CRM skipped: credentials missing"

    config2 = AppConfig(ghl_enabled=True, ghl_api_key="key", ghl_location_id="")
    res2 = update_contact_note("test@example.com", "123", "note body", config2)
    assert res2.status == "CRM skipped: credentials missing"


def test_ghl_search_by_email_found(monkeypatch):
    config = AppConfig(ghl_enabled=True, ghl_api_key="key", ghl_location_id="loc", dry_run=True)

    def mock_get(url, headers, params, timeout):
        assert params.get("email") == "test@example.com"
        return MockResponse({"contacts": [{"id": "c123", "email": "test@example.com"}]})

    monkeypatch.setattr(requests, "get", mock_get)
    res = update_contact_note("test@example.com", "123", "note body", config)
    assert res.status == "CRM dry-run: note not posted"
    assert res.contact_id == "c123"


def test_ghl_search_by_phone_found(monkeypatch):
    config = AppConfig(ghl_enabled=True, ghl_api_key="key", ghl_location_id="loc", dry_run=True)

    calls = []

    def mock_get(url, headers, params, timeout):
        calls.append(params)
        if "email" in params:
            # Email search returns no contacts
            return MockResponse({"contacts": []})
        elif "phone" in params:
            # Phone search returns one contact
            return MockResponse({"contacts": [{"id": "c456", "phone": "123"}]})
        return MockResponse({"contacts": []})

    monkeypatch.setattr(requests, "get", mock_get)
    res = update_contact_note("test@example.com", "123", "note body", config)
    assert res.status == "CRM dry-run: note not posted"
    assert res.contact_id == "c456"
    assert len(calls) == 2
    assert "email" in calls[0]
    assert "phone" in calls[1]


def test_ghl_contact_not_found(monkeypatch):
    config = AppConfig(ghl_enabled=True, ghl_api_key="key", ghl_location_id="loc", dry_run=True)

    def mock_get(url, headers, params, timeout):
        return MockResponse({"contacts": []})

    monkeypatch.setattr(requests, "get", mock_get)
    res = update_contact_note("test@example.com", "123", "note body", config)
    assert res.status == "CRM skipped: contact not found"


def test_ghl_multiple_matches(monkeypatch):
    config = AppConfig(ghl_enabled=True, ghl_api_key="key", ghl_location_id="loc", dry_run=True)

    def mock_get(url, headers, params, timeout):
        return MockResponse({"contacts": [{"id": "c1"}, {"id": "c2"}]})

    monkeypatch.setattr(requests, "get", mock_get)
    res = update_contact_note("test@example.com", "123", "note body", config)
    assert res.status == "CRM human review: multiple matches"


def test_ghl_api_unauthorized_error(monkeypatch):
    config = AppConfig(ghl_enabled=True, ghl_api_key="key", ghl_location_id="loc", dry_run=True)

    def mock_get(url, headers, params, timeout):
        return MockResponse({}, status_code=401)

    monkeypatch.setattr(requests, "get", mock_get)
    res = update_contact_note("test@example.com", "123", "note body", config)
    assert res.status == "CRM error: Unauthorized API access"


def test_ghl_api_timeout_error(monkeypatch):
    config = AppConfig(ghl_enabled=True, ghl_api_key="key", ghl_location_id="loc", dry_run=True)

    def mock_get(url, headers, params, timeout):
        raise requests.exceptions.Timeout("Timeout")

    monkeypatch.setattr(requests, "get", mock_get)
    res = update_contact_note("test@example.com", "123", "note body", config)
    assert res.status == "CRM error: Request timeout"


def test_ghl_api_request_exception(monkeypatch):
    config = AppConfig(ghl_enabled=True, ghl_api_key="key", ghl_location_id="loc", dry_run=True)

    def mock_get(url, headers, params, timeout):
        raise requests.exceptions.RequestException("Conn error")

    monkeypatch.setattr(requests, "get", mock_get)
    res = update_contact_note("test@example.com", "123", "note body", config)
    assert res.status == "CRM error: API communication failed"
