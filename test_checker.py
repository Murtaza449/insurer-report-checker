import pymupdf
import pytest

from ask import answer_question, check
from prepare import read_pages
from search import Search

PAGES = [
    {"page": 1, "text": "Chairman's statement\nWe served more customers than ever."},
    {"page": 2, "text": "Capital position\nShareholder capital ratio   221%   236%\nas at 31 December 2025 and 2024"},
    {"page": 3, "text": "Dividends\nTotal dividend of 193.08 Hong Kong cents per share\nup 10 per cent"},
]
SEARCH = Search(PAGES)


def reply(**fields):
    return lambda question, passages: {"found": True, "passage": 1, **fields}


def test_search_finds_the_right_page():
    assert SEARCH.find("What was the shareholder capital ratio?")[0]["page"] == 2
    assert SEARCH.find("total dividend per share")[0]["page"] == 3
    assert SEARCH.find("zebra") == []


def test_supported_answer_reports_its_page():
    result = answer_question("X", "shareholder capital ratio", SEARCH, reply(
        quote="Shareholder capital ratio 221% 236%", value="221%"))
    assert (result["status"], result["page"], result["value"]) == ("supported", 2, "221%")


@pytest.mark.parametrize("quote, value", [
    ("Shareholder capital ratio 250%", "250%"),               # invented quote
    ("Shareholder capital ratio 221% 236%", "219%"),          # figure not in the quote
    ("Shareholder capital ratio 221% 236%", "strong"),        # word not in the quote
    ("", "221%"),                                             # no evidence
])
def test_unsupported_answers_are_rejected(quote, value):
    result = answer_question("X", "shareholder capital ratio", SEARCH, reply(quote=quote, value=value))
    assert result["status"] == "rejected" and result["value"] == ""


def test_part_of_a_number_does_not_count():
    passages = [{"page": 1, "text": "Profit was 1,221 million"}]
    assert check({"found": True, "quote": "Profit was 1,221 million", "value": "221"}, passages)[0] == "rejected"


def test_not_found_is_reported_honestly():
    result = answer_question("X", "capital ratio", SEARCH, lambda q, p: {"found": False})
    assert result["status"] == "not found"


def test_pdf_pages_are_numbered_from_one(tmp_path):
    pdf = pymupdf.open()
    for text in ("first page", "second page"):
        pdf.new_page().insert_text((72, 72), text)
    pdf.save(tmp_path / "report.pdf")
    pages = read_pages(tmp_path / "report.pdf")
    assert [p["page"] for p in pages] == [1, 2] and "second" in pages[1]["text"]


def test_figures_are_saved_and_a_second_run_carries_on(tmp_path, monkeypatch):
    import figures
    monkeypatch.setattr(figures, "load_pages", lambda company: PAGES)
    asked = []

    def fake(company, question, search):
        asked.append(question)
        if len(asked) == 4:
            raise OSError("model stopped")
        return {"company": company, "status": "supported", "value": "1", "page": 2,
                "quote": "a, \"b\"\nc", "reason": "", "pages_searched": [2, 3]}

    path = tmp_path / "results.csv"
    with pytest.raises(OSError):
        figures.run(["AIA"], path, fake)
    assert len(figures.load_done(path)) == 3
    figures.run(["AIA"], path, fake)
    assert len(figures.load_done(path)) == 10 and len(asked) == 11
    assert len(set(asked)) == 10


def test_every_figure_has_a_term_for_every_company():
    import figures
    assert len(figures.TERMS) == 10
    assert all(len(terms) == len(figures.COMPANIES) for terms in figures.TERMS.values())
