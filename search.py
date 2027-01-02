"""Find the passages of a report most likely to answer a question.

Uses BM25, a standard keyword ranking: a passage scores higher when it contains
the question's words, and rare words count for more than common ones.

Usage:  python search.py AIA "shareholder capital ratio"
"""
import math
import re
import sys
from collections import Counter
from itertools import zip_longest

from prepare import load_pages

LINES, OVERLAP = 25, 5  # passage length, and lines shared with the next passage
HEADING = 4             # first lines of the page repeated in its later passages
K1, B = 1.5, 0.75       # standard BM25 settings
STOPWORDS = set("a an and are as at be by for from how in is it its of on or that "
                "the this to was were what when which who with did does do".split())


def words(text):
    return [w for w in re.findall(r"[a-z]+|\d[\d,.]*\d|\d", text.lower()) if w not in STOPWORDS]


def terms(text):
    """Single words plus neighbouring pairs, so "total assets" counts as a phrase."""
    single = words(text)
    return single + [f"{a} {b}" for a, b in zip(single, single[1:])]


def split_passages(pages, version="text"):
    """Cut each page into overlapping passages, remembering the page number.

    Later passages start with the page's first lines, so that the second half of a
    balance sheet still carries its title and year headings.
    """
    passages = []
    for page in pages:
        lines = [re.sub(r"\s+", " ", line).strip() for line in page.get(version, "").splitlines()]
        lines = [line for line in lines if line]
        for start in range(0, len(lines), LINES - OVERLAP):
            heading = lines[:HEADING] if start else []
            passages.append({"page": page["page"], "text": "\n".join(heading + lines[start:start + LINES])})
            if start + LINES >= len(lines):
                break
    return passages


class Ranking:
    """BM25 ranking over one set of passages."""

    def __init__(self, passages):
        self.passages = passages
        self.counts = [Counter(terms(p["text"])) for p in passages]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / max(len(self.lengths), 1)
        self.containing = Counter(w for c in self.counts for w in c)

    def find(self, question):
        query, total, scored = set(terms(question)), len(self.passages), []
        for passage, counts, length in zip(self.passages, self.counts, self.lengths):
            score = 0.0
            for word in query:
                n = counts[word]
                if n:
                    seen = self.containing[word]
                    rarity = math.log(1 + (total - seen + 0.5) / (seen + 0.5))
                    score += rarity * n * (K1 + 1) / (n + K1 * (1 - B + B * length / self.average))
            if score > 0:
                scored.append({**passage, "score": score})
        return sorted(scored, key=lambda p: -p["score"])


class Search:
    def __init__(self, pages):
        self.pages = {p["page"]: p for p in pages}
        self.rankings = [Ranking(split_passages(pages, version)) for version in ("text", "plain")
                         if any(p.get(version) for p in pages)]

    def find(self, question, top=5, skip=0):
        """Return the best passages, taking turns between the two ways of reading."""
        mixed = [hit for hits in zip_longest(*(r.find(question) for r in self.rankings))
                 for hit in hits if hit]
        return mixed[skip:skip + top]

    def full_text(self, page):
        return [self.pages[page][version] for version in ("text", "plain") if version in self.pages[page]]


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    for hit in Search(load_pages(sys.argv[1])).find(sys.argv[2]):
        print(f"--- page {hit['page']}  (score {hit['score']:.1f})\n{hit['text'][:500]}\n")
