"""Pull the same 10 figures from every insurer's 2025 annual report.

Usage:  python figures.py          all insurers
        python figures.py AIA      one insurer

Results are saved to results.csv after every question. If the run stops,
start it again and it carries on. To redo a figure, delete its row.
"""
import csv
import sys
import time
from pathlib import Path

from ask import answer_question
from measures import label_problem
from prepare import load_pages
from search import Search

RESULTS = Path(__file__).parent / "results.csv"
COLUMNS = ["company", "figure", "company_term", "status", "value", "page",
           "quote", "reason", "attempts", "pages_searched"]
COMPANIES = ["AIA", "Prudential", "FWD", "Manulife"]
UNSEEN = {"Manulife"}  # never used to improve the tool, so its score is the fair one

# Each insurer has its own name for a similar measure, so we ask in its own words.
# Similar is not identical: the term is saved next to every value for that reason.
TERMS = {
    "Net profit": (
        "net profit attributable to shareholders",
        "IFRS profit after tax",
        "net profit attributable to equity holders",
        "net income attributed to shareholders",
    ),
    "Operating profit after tax": (
        "operating profit after tax (OPAT)",
        "adjusted operating profit after tax",
        "operating profit after tax",
        "core earnings",
    ),
    "New business value": (
        "value of new business (VONB)",
        "new business profit",
        "value of new business (VNB)",
        "new business value (NBV)",
    ),
    "New business margin": (
        "VONB margin",
        "new business margin (% APE)",
        "new business margin",
        "NBV margin",
    ),
    "New sales": (
        "annualised new premiums (ANP)",
        "APE sales",
        "new business sales (APE)",
        "APE sales",
    ),
    "Solvency ratio": (
        "shareholder capital ratio",
        "shareholder GWS coverage ratio over GPCR",
        "Group LCSM cover ratio (PCR basis)",
        "LICAT ratio",
    ),
    "Embedded value": (
        "EV Equity",
        "Group TEV equity",
        "Group embedded value (EV)",
        "embedded value",
    ),
    "Total assets": (
        "total assets",
        "total assets",
        "total assets",
        "total assets",
    ),
    "Shareholders' equity": (
        "total equity attributable to shareholders of AIA Group Limited",
        "IFRS shareholders' equity",
        "total equity attributable to shareholders of the Company",
        "total shareholders and other equity holders' equity",
    ),
    "Dividend per share": (
        "total dividend per share",
        "total dividend per share",
        "total dividend per share",
        "dividends per common share",
    ),
}
# Statements give this profit twice. These two companies headline the shareholders' part.
NOTES = {(company, "Operating profit after tax"):
         " Give the amount attributable to shareholders or equity holders of the company, "
         "not the total that includes non-controlling interests."
         for company in ("AIA", "FWD")}
AT_YEAR_END = {"Solvency ratio", "Embedded value", "Total assets", "Shareholders' equity"}


def make_question(figure, term):
    when = "at 31 December 2025" if figure in AT_YEAR_END else "for the year 2025"
    return f"What was the Group's {term} {when}?"


def make_query(figure, term):
    """Search words only: no "what was the Group's", which matches every page."""
    statement = " consolidated statement of financial position"
    return term + (statement if figure in ("Total assets", "Shareholders' equity") else " 2025")


def load_done(path):
    if not path.exists():
        return set()
    with path.open(newline="", encoding="utf-8-sig") as file:
        return {(row["company"], row["figure"]) for row in csv.DictReader(file)}


def run(companies, path=RESULTS, ask=answer_question):
    done, new_file = load_done(path), not path.exists()
    todo = [(c, f) for c in companies for f in TERMS if (c, f) not in done]
    print(f"{len(todo)} figures to find, {len(done)} already saved", flush=True)
    searches = {}
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, COLUMNS, extrasaction="ignore")
        if new_file:
            writer.writeheader()
        for number, (company, figure) in enumerate(todo, 1):
            if company not in searches:
                searches[company] = Search(load_pages(company))
            term = TERMS[figure][COMPANIES.index(company)]
            print(f"[{number}/{len(todo)}] {company}, {figure}...", end=" ", flush=True)
            start = time.time()
            result = ask(company, make_question(figure, term) + NOTES.get((company, figure), ""),
                         searches[company],
                         query=make_query(figure, term),
                         extra_check=lambda value, quote: label_problem(figure, value, quote))
            writer.writerow({**result, "figure": figure, "company_term": term,
                             "pages_searched": " ".join(map(str, result["pages_searched"]))})
            file.flush()
            found = f"{result['value']} (page {result['page']})" if result["value"] else result["reason"]
            print(f"{result['status']}: {found}  [{time.time() - start:.0f}s]", flush=True)


if __name__ == "__main__":
    chosen = sys.argv[1:] or COMPANIES
    if not set(chosen) <= set(COMPANIES):
        sys.exit(__doc__)
    try:
        run(chosen)
    except FileNotFoundError as error:
        sys.exit(str(error))
    except KeyboardInterrupt:
        sys.exit("\nStopped. Finished figures are saved; run it again to carry on.")
    except OSError as error:
        sys.exit(f"\nLost contact with the model ({error}). Start it with: ollama serve\n"
                 "Finished figures are saved; run this again to carry on.")
