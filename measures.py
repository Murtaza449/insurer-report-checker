"""Check that a number in a quote belongs to the measure we asked for.

"New business profit was up to $2,782 million, driven by APE sales" mentions
APE sales, but the number is new business profit. So we look at the measure
named closest before the number, not just anywhere in the quote.
"""
import re

LABELS = {
    "Net profit": r"net profit|net income(?: \(loss\))?|npat|profit after tax|profit for the year",
    "Operating profit after tax": r"opat|core earnings|operating profit after tax",
    "New business value": r"vonb|vnb|\bnbv\b|value of new business|new business value|new business profit",
    "New business margin": r"(?:vonb|vnb|nbv|new business(?: profit| value)?) margin(?: \(% ?(?:of )?ape\))?",
    "New sales": r"annuali[sz]ed new premiums?|annuali[sz]ed premium equivalents?|\banp\b|\bape\b|new business sales",
    "Solvency ratio": r"capital ratio|licat(?: total)? ratio|cover(?:age)? ratio|solvency ratio",
    "Embedded value": r"\bt?ev equity|\btev\b|embedded value(?: \(ev\))?",
    "Total assets": r"total assets",
    "Shareholders' equity": r"equity(?! holders)",
    "Dividend per share": r"dividends?",
}
# Measures we never ask for, which are easy to confuse with the ones we do
OTHERS = (r"before tax", r"total (?:group )?gws cover(?:age)? ratio", r"allocated equity",
          r"equity and liabilities", r"total liabilities", r"csm margin")


def labels_in(text):
    """Every measure named in the text, as (end, length, measure)."""
    found = []
    for measure, pattern in [*LABELS.items(), *((None, other) for other in OTHERS)]:
        found += [(m.end(), m.end() - m.start(), measure) for m in re.finditer(pattern, text, re.I)]
    return found


def label_problem(measure, value, quote):
    """Return what is wrong with the label, or an empty string if it is fine."""
    number = re.search(r"\d[\d,]*(?:\.\d+)?", value)
    if not number:
        return "" if re.search(LABELS[measure], quote, re.I) else "the quote does not name the figure"
    wanted = number.group().replace(",", "")
    place = next((m.start() for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", quote)
                  if m.group().rstrip(",").replace(",", "") == wanted), len(quote))
    before, after = labels_in(quote[:place]), labels_in(quote[place:])
    if before:
        nearest = max(before)[2]                                   # latest, then longest
    elif after:
        nearest = min(after, key=lambda label: (label[0] - label[1], -label[1]))[2]
    else:
        return "the quote does not name the figure"
    return "" if nearest == measure else f"the number belongs to {nearest or 'a different measure'}"
