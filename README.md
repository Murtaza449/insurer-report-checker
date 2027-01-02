# Insurer report checker

Answers questions about insurers' annual reports, shows the page and quote behind each answer, and refuses to answer when the evidence doesn't hold up.

*Work in progress. Accuracy results will be added once testing is finished.*

## How it works

1. **Prepare:** `prepare.py` downloads the 2025 annual reports of AIA, Prudential and FWD, and saves the text of every page.
2. **Search:** `search.py` finds the passages most likely to hold the answer.
3. **Ask:** `ask.py` has a small AI model, running on the same machine, answer from those passages only.
4. **Check:** ordinary code, not AI, confirms that the quote is really in the report and contains the answer. If not, the answer is rejected.
5. **Compare:** `figures.py` repeats this for 10 key figures per insurer and saves them to `results.csv`, next to the term each company uses.

`checks.csv` holds reference figures taken from each company's separate results announcement. The `confirmed_page` column is filled in once a person has seen the figure in the annual report itself. `score.py` compares the two, and lists quotes that are real but don't show what the number is or which year it's for.

The check shows that the evidence is real. It can't tell whether the model picked the wrong year or the wrong measure, which is why accuracy is tested separately.

## Run it

```bash
pip install -r requirements.txt
python prepare.py
ollama serve                 # in a second terminal
ollama pull qwen3.5:4b
python ask.py AIA "What was the shareholder capital ratio at 31 December 2025?"
python figures.py            # all 10 figures for all 3 insurers
python score.py              # compare with the reference figures
python -m pytest
```

The reports belong to the companies, so they are downloaded and not stored here.
