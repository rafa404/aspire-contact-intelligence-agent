from src.evidence_collector import deduplicate_evidence, group_evidence
from src.models import SearchEvidence


def _evidence(title: str, url: str, snippet: str = "") -> SearchEvidence:
    return SearchEvidence(query="query", title=title, url=url, snippet=snippet, source_type="web_search")


def test_evidence_deduplication_removes_duplicate_urls():
    evidence = [
        _evidence("First", "https://example.com/news"),
        _evidence("Duplicate", "https://example.com/news/"),
        _evidence("Second", "https://example.com/other"),
    ]

    deduplicated = deduplicate_evidence(evidence)

    assert [item.url for item in deduplicated] == [
        "https://example.com/news",
        "https://example.com/other",
    ]


def test_group_evidence_categorizes_linkedin_profile_urls():
    grouped = group_evidence([
        _evidence("Jane Doe", "https://www.linkedin.com/in/jane-doe", "Public profile"),
    ])

    assert len(grouped["person_profile"]) == 1


def test_group_evidence_categorizes_news_funding_and_tender():
    grouped = group_evidence(
        [
            _evidence("Company leadership announcement", "https://example.com/news"),
            _evidence("Company raises funding", "https://example.com/funding", "Investors backed expansion."),
            _evidence("Procurement RFP notice", "https://example.com/rfp", "Request for proposal open."),
        ]
    )

    assert len(grouped["company_news"]) == 1
    assert len(grouped["budget_funding"]) == 1
    assert len(grouped["tender_rfp"]) == 1
