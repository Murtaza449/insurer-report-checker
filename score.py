"""Score the tool's figures against reference figures.

Usage:  python score.py                  score results.csv
        python score.py results_v1.csv   score an earlier run

Reads results.csv (the tool) and checks.csv (the reference figures, taken from
each company's separate results announcement). "none" or "not reported" there
means the company has no such figure. Fill in confirmed_page once you have seen
the figure in the annual report yourself.
"""
import csv
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

from figures import UNSEEN
from search import words

HERE = Path(__file__).parent
# Words too general to show what a number is
GENERAL = {"total", "group", "new", "company", "limited", "aia", "basis", "over"}


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return {(r["company"], r["figure"]): r for r in csv.DictReader(file)}


def parse(text):
    """Return (amount, half a unit of its last digit, is it a percentage)."""
    match = re.search(r"\d[\d,]*(?:\.\d+)?", text)
    if not match:
        return None
    number = Decimal(match.group().replace(",", ""))
    step = Decimal(1).scaleb(number.as_tuple().exponent) / 2
    scale = 1000 if re.search(r"billion|\d\s*bn\b|\$\s*bn\b", text, re.I) else 1
    percent = bool(re.search(r"%|per ?cent\b(?!s)", text, re.I))
    return number * scale, step * scale, percent


def same(tool, hand):
    """Equal once rounded to the less precise one: $37.8bn matches $37,812m."""
    a, b = parse(tool), parse(hand)
    if not a or not b or a[2] != b[2]:
        return False
    return abs(a[0] - b[0]) <= (0 if a[1] == b[1] else max(a[1], b[1]))


def outcome(result, hand):
    if not hand.strip():
        return "unchecked"
    answered = result["status"] == "supported"
    if hand.strip().lower() in ("none", "not reported"):
        # "No dividend" is right; any amount above zero is not.
        amount = parse(result["value"]) if answered else None
        return "wrong" if amount and amount[0] else "correct refusal"
    if not answered:
        return "missed"
    return "correct" if same(result["value"], hand) else "wrong"


def weak_evidence(result):
    """Quotes that are real but do not show, by themselves, what the number is."""
    if result["status"] != "supported":
        return ""
    problems = []
    if not (set(words(result["company_term"])) - GENERAL) & set(words(result["quote"])):
        problems.append("quote does not name the figure")
    if "2025" not in result["quote"]:
        problems.append("quote does not give the year")
    return "; ".join(problems)


def main():
    path = HERE / (sys.argv[1] if len(sys.argv) > 1 else "results.csv")
    if not path.exists():
        raise SystemExit(f"No {path.name} yet. Run: python figures.py")
    results, checks = read(path), {}
    for file in sorted(HERE.glob("checks*.csv")):
        checks.update(read(file))
    tally, weak, groups = Counter(), [], {}
    for key, result in results.items():
        hand = checks.get(key, {}).get("correct_value") or ""
        verdict = outcome(result, hand)
        tally[verdict] += 1
        group = "Unseen insurer" if key[0] in UNSEEN else "Used for tuning"
        if verdict != "unchecked":
            groups.setdefault(group, []).append(verdict in ("correct", "correct refusal"))
        if verdict in ("wrong", "missed"):
            print(f"{verdict.upper()}: {key[0]}, {key[1]}: tool said "
                  f"{result['value'] or result['status']}, correct is {hand}")
        if weak_evidence(result):
            weak.append(f"{key[0]}, {key[1]}: {weak_evidence(result)} (page {result['page']})")
    checked = sum(tally.values()) - tally["unchecked"]
    right = tally["correct"] + tally["correct refusal"]
    confirmed = sum(bool((checks.get(key, {}).get("confirmed_page") or "").strip()) for key in results)
    print(f"\nScored: {checked} of {len(results)}")
    print(f"Reference figures confirmed in the annual report by a person: {confirmed}")
    if checked:
        print(f"Right: {right} of {checked} ({right / checked:.0%})")
        for group, marks in groups.items():
            print(f"  {group}: {sum(marks)} of {len(marks)}")
        print(f"Wrong answers given: {tally['wrong']}, figures missed: {tally['missed']}")
    print(f"\nEvidence to look at yourself: {len(weak)}")
    print("\n".join(f"  {line}" for line in weak))


if __name__ == "__main__":
    main()
