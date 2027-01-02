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

    def fake(company, question, search, query, extra_check):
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


@pytest.mark.parametrize("measure, value, quote, fine", [
    # The four wrong answers from the first version, and look-alikes
    ("Net profit", "4,941 $m", "Profit (loss) before tax attributable to shareholders 4,941", False),
    ("New sales", "$2,782 million", "New business profit was up 12 per cent to $2,782 million, "
                                    "driven by increased APE sales", False),
    ("Net profit", "499", "Operating profit after tax 499", False),
    ("New sales", "9,484 US$m", "Total 9,484", False),
    ("Solvency ratio", "197%", "Total GWS coverage ratio 197%", False),
    ("Shareholders' equity", "47,493", "Shareholders' allocated equity 47,493", False),
    # Right answers must still pass
    ("New business value", "$2,782 million", "New business profit was up 12 per cent to $2,782 million", True),
    ("New business margin", "58.5%", "The Group VONB margin for 2025 was 58.5 per cent", True),
    ("Net profit", "166", "Net profit after tax attributable to equity holders 166", True),
    ("Embedded value", "US$79,678 million", "After shareholder capital returns, EV Equity was US$79,678 million", True),
    ("Shareholders' equity", "43,245", "shareholders' equity was US$43,245 million", True),
    ("Total assets", "212,195", "Total assets 212,195 181,876", True),
    ("Dividend per share", "26.60 cents", "total 2025 cash dividend is 26.60 cents per share", True),
    ("New sales", "2,446", "US$2,446 million of APE", True),
    ("New business margin", "42%", "New business margin (% APE) 42 40", True),
])
def test_number_must_belong_to_the_right_measure(measure, value, quote, fine):
    from measures import label_problem
    assert (label_problem(measure, value, quote) == "") is fine


def test_it_tries_again_with_new_passages_after_a_rejection():
    pages = [{"page": n, "text": f"profit profit before tax {n}"} for n in range(1, 8)]
    calls = []

    def model(question, passages):
        calls.append([p["page"] for p in passages])
        n = passages[0]["page"]
        return {"found": True, "quote": f"profit before tax {n}", "value": str(n)}

    result = answer_question("X", "profit", Search(pages), model,
                             extra_check=lambda value, quote: "wrong one" if len(calls) == 1 else "")
    assert result["status"] == "supported" and result["attempts"] == 2
    assert not set(calls[0]) & set(calls[1])


def test_quote_from_a_page_with_two_columns_is_accepted():
    page = {"page": 46, "text": "total dividend is 26.60 cents out in note I\nper share of the report",
            "plain": "total dividend is 26.60 cents\nper share\nout in note I\nof the report"}
    result = answer_question("X", "total dividend", Search([page]), reply(
        quote="total dividend is 26.60 cents per share", value="26.60 cents"))
    assert result["status"] == "supported"


def test_second_half_of_a_balance_sheet_is_found():
    filler = [{"page": n, "text": "Group total 31 December 2025 assets note " * 20} for n in range(1, 9)]
    sheet = {"page": 9, "text": "Consolidated statement of financial position\n"
             + "\n".join(f"Item {n} 5 6" for n in range(30)) + "\nTotal assets 212,195 181,876"}
    found = Search(filler + [sheet]).find("total assets consolidated statement of financial position", top=2)
    assert any("212,195" in p["text"] for p in found)


def test_gap_before_percent_sign_does_not_matter():
    passages = [{"page": 20, "text": "Total new business margin 38.6% 43.5%"}]
    answer = {"found": True, "quote": "Total new business margin 38.6 %", "value": "38.6 %"}
    assert check(answer, passages)[0] == "supported"


def test_redo_removes_only_the_chosen_figures(tmp_path):
    from redo import remove
    path = tmp_path / "results.csv"
    path.write_text('company,figure,quote\nAIA,Net profit,"a, b\nc"\nFWD,Net profit,d\n', encoding="utf-8")
    assert remove(path, {"FWD:Net profit"}) == 1
    assert path.read_text(encoding="utf-8").count("Net profit") == 1


@pytest.mark.parametrize("measure, value, quote, fine", [
    ("Net profit", "$5.6 billion", "Net income attributed to shareholders of $5.6 billion", True),
    ("Operating profit after tax", "$7.5 billion", "Core earnings of $7.5 billion in 2025", True),
    ("Solvency ratio", "136%", "LICAT ratio of 136%", True),
    ("New business value", "39.5%", "NBV margin improved to 39.5%", False),
    ("Net profit", "$7.5 billion", "Core earnings of $7.5 billion", False),
])
def test_labels_used_by_manulife(measure, value, quote, fine):
    from measures import label_problem
    assert (label_problem(measure, value, quote) == "") is fine
