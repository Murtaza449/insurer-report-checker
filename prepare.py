"""Download the annual reports and save the text of every page.

Usage:  python prepare.py

Page numbers are positions in the PDF file (the number a PDF viewer shows),
which can differ from the number printed on the page.
"""
import json
import urllib.request
from pathlib import Path

import pymupdf

DATA = Path(__file__).parent / "data"
REPORTS = {
    "AIA": "https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0415/2026041500897.pdf",
    "Prudential": "https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0423/2026042300087.pdf",
    "FWD": "https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0416/2026041600073.pdf",
    "Manulife": "https://www.manulife.com/content/dam/manulife-com/ca/financial-documents/investors/MFC_SR_2025_Y1_EN.pdf",
}


def download(url, path):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=180) as response:
        content = response.read()
    if not content.startswith(b"%PDF"):
        raise ValueError("the link did not return a PDF")
    path.write_bytes(content)


def read_pages(path):
    """Read every page in two ways, because one way can't suit both tables and columns.

    "text" goes straight across the page, which keeps table rows together but mixes
    up side-by-side columns. "plain" follows the PDF's own order, which keeps
    columns of sentences intact but can split table rows.
    """
    with pymupdf.open(path) as pdf:
        return [{"page": number, "text": page.get_text(sort=True), "plain": page.get_text()}
                for number, page in enumerate(pdf, 1)]


def load_pages(company, data=DATA):
    path = Path(data) / f"{company}.json"
    if not path.exists():
        raise FileNotFoundError(f"No text for {company}. Run: python prepare.py")
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    DATA.mkdir(exist_ok=True)
    for company, url in REPORTS.items():
        pdf = DATA / f"{company}.pdf"
        try:
            if not pdf.exists():
                print(f"{company}: downloading...", flush=True)
                download(url, pdf)
            pages = read_pages(pdf)
        except (OSError, ValueError, RuntimeError) as error:
            print(f"{company}: failed ({error}). Download it by hand from\n  {url}\n"
                  f"  and save it as {pdf}")
            continue
        (DATA / f"{company}.json").write_text(json.dumps(pages), encoding="utf-8")
        empty = sum(len(p["text"].split()) < 20 for p in pages)
        words = sum(len(p["text"].split()) for p in pages)
        print(f"{company}: {len(pages)} pages, {words:,} words, {empty} pages with little text")


if __name__ == "__main__":
    main()
