from src.identity_matcher import match_identity, score_identity_match
from src.models import ContactInput, SearchEvidence


def test_score_is_zero_with_no_evidence():
    contact = ContactInput(email="test@example.com", phone="+15550000001")

    result = match_identity(contact, [])

    assert result.confidence_score == 0
    assert result.needs_human_review is True


def test_exact_email_increases_score():
    contact = ContactInput(email="test@example.com", phone=None)
    evidence = [
        SearchEvidence(
            query='"test@example.com"',
            title="Profile",
            url="https://example.com/profile",
            snippet="Contact test@example.com for details.",
        )
    ]

    assert score_identity_match(contact, evidence) >= 50


def test_linkedin_url_increases_score():
    contact = ContactInput(email=None, phone=None)
    evidence = [
        SearchEvidence(
            query="linkedin",
            title="LinkedIn",
            url="https://www.linkedin.com/in/example",
            snippet="Public profile",
        )
    ]

    result = match_identity(contact, evidence)

    assert result.confidence_score >= 20
    assert result.social_profile_links == ["https://www.linkedin.com/in/example"]


def test_needs_human_review_threshold():
    contact = ContactInput(email="test@example.com", phone="+15550000001")
    evidence = [
        SearchEvidence(
            query='"test@example.com"',
            title="LinkedIn profile",
            url="https://www.linkedin.com/in/example",
            snippet="test@example.com +15550000001",
        )
    ]

    result = match_identity(contact, evidence)

    assert result.confidence_score >= 60
    assert result.needs_human_review is False


def test_identity_matcher_confidence_increases_with_email_domain_and_profile_evidence():
    contact = ContactInput(email="person@example.com", phone=None)
    evidence = [
        SearchEvidence(
            query='"person@example.com" LinkedIn',
            title="Person profile",
            url="https://www.linkedin.com/in/person",
            snippet="Public profile for person@example.com at example.com",
        ),
        SearchEvidence(
            query="example.com company news",
            title="Example company news",
            url="https://example.com/news",
            snippet="Example.com announced a launch.",
        ),
    ]

    result = match_identity(contact, evidence)

    assert result.confidence_score >= 80
    assert "https://www.linkedin.com/in/person" in result.social_profile_links
    assert any("Email found" in note for note in result.identity_match_evidence)


def test_personal_gmail_without_exact_match_no_name():
    """Personal Gmail contact without exact email or phone in evidence must not match name or profiles."""
    contact = ContactInput(email="test_private_human_review_1@gmail.com", phone=None)
    evidence = [
        SearchEvidence(
            query="test_private_human_review_1@gmail.com",
            title="Some Person Profile",
            url="https://www.linkedin.com/in/some-person",
            snippet="A candidate profile found during search but no email/phone inside snippet.",
        )
    ]
    result = match_identity(contact, evidence)
    assert result.confidence_score <= 20
    assert result.social_profile_links == []
    assert result.needs_human_review is True


def test_generic_corporate_email_no_person_name():
    """Generic corporate email must not resolve an individual person name or profile."""
    contact = ContactInput(email="press@google.com", phone=None)
    evidence = [
        SearchEvidence(
            query="press@google.com",
            title="Google Press Contact",
            url="https://www.linkedin.com/in/some-google-press-guy",
            snippet="Google press representative contact details.",
        )
    ]
    result = match_identity(contact, evidence)
    # Generic emails should not resolve profiles
    assert result.social_profile_links == []


def test_weak_social_profile_links_rejected():
    """Verify directories, posts, help and login pages are rejected from profiles."""
    contact = ContactInput(email="john@example.com", phone=None)
    evidence = [
        SearchEvidence(
            query="john",
            title="Directory",
            url="https://www.linkedin.com/dir/john/doe",
            snippet="LinkedIn directory page.",
        ),
        SearchEvidence(
            query="john",
            title="Help Desk",
            url="https://help.linkedin.com/en-us/12345",
            snippet="LinkedIn help center.",
        ),
        SearchEvidence(
            query="john",
            title="Jobs page",
            url="https://www.linkedin.com/jobs/view/123",
            snippet="Job posting.",
        ),
    ]
    result = match_identity(contact, evidence)
    assert result.social_profile_links == []


def test_low_confidence_requires_human_review():
    """Verify needs_human_review behaves conservatively based on confidence scores."""
    # Personal email requires review below 80
    contact_personal = ContactInput(email="test@gmail.com", phone=None)
    res_p = match_identity(contact_personal, [])
    assert res_p.needs_human_review is True

    # Corporate email requires review below 60
    contact_corp = ContactInput(email="john@example.com", phone=None)
    # empty evidence gives score 25
    res_c = match_identity(contact_corp, [])
    assert res_c.confidence_score < 60
    assert res_c.needs_human_review is True


def test_phone_numbers_remain_strings():
    """Verify phone input normalization preserves text format and ignores scientific notation."""
    from src.input_loader import normalize_phone
    assert normalize_phone("+16502530000") == "+16502530000"
    assert normalize_phone("8.80E+12") is None
    assert normalize_phone("8.80e+12") is None
    assert normalize_phone(None) is None

