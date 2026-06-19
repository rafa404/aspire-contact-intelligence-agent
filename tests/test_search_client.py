from src.config import AppConfig
from src import search_client


def test_search_client_returns_empty_without_api_key(monkeypatch):
    monkeypatch.setattr(
        search_client,
        "load_config",
        lambda: AppConfig(search_api_key="", search_provider="tavily"),
    )

    def fail_if_called(*args, **kwargs):
        raise AssertionError("Network call should not be made without SEARCH_API_KEY")

    monkeypatch.setattr(search_client.requests, "post", fail_if_called)

    assert search_client.search("example query") == []
