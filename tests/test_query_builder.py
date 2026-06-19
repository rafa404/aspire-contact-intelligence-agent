from src.models import ContactInput
from src.query_builder import build_queries, extract_domain_from_email


def test_extract_domain_ignores_generic_domains():
    assert extract_domain_from_email("person@gmail.com") is None
    assert extract_domain_from_email("person@outlook.com") is None
    assert extract_domain_from_email("person@example.com") == "example.com"


def test_build_queries_avoids_generic_domain_company_queries():
    queries = build_queries(ContactInput(email="person@gmail.com", phone="+15550000001"))

    assert '"person@gmail.com"' in queries
    assert '"person@gmail.com" LinkedIn' in queries
    assert not any("gmail.com company news" in query for query in queries)
    assert not any("gmail.com funding" in query for query in queries)


def test_build_queries_adds_company_queries_for_non_generic_domain():
    queries = build_queries(ContactInput(email="person@example.com", phone=None))

    assert "example.com company news" in queries
    assert "example.com press release" in queries
    assert "example.com tender OR RFP OR procurement" in queries
