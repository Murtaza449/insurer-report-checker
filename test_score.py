import pytest

from score import outcome, same, weak_evidence


@pytest.mark.parametrize("tool, hand, expected", [
    ("6,234 US$m", "US$6,234 million", True),
    ("$37.8bn", "$37,812m", True),
    ("345,423 US$m", "US$345 billion", True),
    ("58.5%", "58.5 per cent", True),
    ("58.5%", "58.3%", False),
    ("6,234", "6,235", False),
    ("262%", "262", False),
    ("193.08 Hong Kong cents per share", "193.08 cents", True),
    ("26.60 per cents", "26.60 cents", True),
    ("none", "5", False),
])
def test_values_are_compared_by_amount(tool, hand, expected):
    assert same(tool, hand) is expected


def test_outcomes():
    yes, no = {"status": "supported", "value": "5%"}, {"status": "rejected", "value": ""}
    assert outcome(yes, "5%") == "correct"
    assert outcome(yes, "6%") == "wrong"
    assert outcome(yes, "Not reported") == "wrong"
    assert outcome(no, "6%") == "missed"
    assert outcome(no, "not reported") == "correct refusal"
    assert outcome(yes, "") == "unchecked"
    assert outcome({**yes, "value": "no dividend"}, "none") == "correct refusal"


def test_weak_evidence():
    row = {"status": "supported", "company_term": "annualised new premiums (ANP)", "quote": "Total 9,484"}
    assert "name the figure" in weak_evidence(row) and "year" in weak_evidence(row)
    assert weak_evidence({**row, "quote": "ANP was 9,484 in 2025"}) == ""
