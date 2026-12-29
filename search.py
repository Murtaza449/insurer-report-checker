"""Find the passages of a report most likely to answer a question.

Uses BM25, a standard keyword ranking: a passage scores higher when it contains
the question's words, and rare words count for more than common ones.

Usage:  python search.py AIA "shareholder capital ratio"
"""
import math
import re
import sys
from collections import Counter

from prepare import load_pages

LINES, OVERLAP = 25, 5  # passage length, and lines shared with the next passage
K1, B = 1.5, 0.75       # standard BM25 settings
STOPWORDS = set("a an and are as at be by for from how in is it its of on or that "
                "the this to was were what when which who with did does do".split())


def words(text):
    return [w for w in re.findall(r"[a-z]+|\d[\d,.]*\d|\d", text.lower()) if w not in STOPWORDS]


def split_passages(pages):
    """Cut each page into overlapping passages, remembering the page number."""
    passages = []
    for page in pages:
        lines = [re.sub(r"\s+", " ", line).strip() for line in page["text"].splitlines()]
        lines = [line for line in lines if line]
        for start in range(0, len(lines), LINES - OVERLAP):
            passages.append({"page": page["page"], "text": "\n".join(lines[start:start + LINES])})
            if start + LINES >= len(lines):
                break
    return passages


class Search:
    def __init__(self, pages):
        self.passages = split_passages(pages)
        self.counts = [Counter(words(p["text"])) for p in self.passages]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / max(len(self.lengths), 1)
        self.containing = Counter(w for c in self.counts for w in c)

    def find(self, question, top=5):
        """Return the best passages, highest score first."""
        query, total = set(words(question)), len(self.passages)
        scored = []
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
        return sorted(scored, key=lambda p: -p["score"])[:top]


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    for hit in Search(load_pages(sys.argv[1])).find(sys.argv[2]):
        print(f"--- page {hit['page']}  (score {hit['score']:.1f})\n{hit['text'][:500]}\n")
