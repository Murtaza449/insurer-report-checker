# Insurer report checker

Answers questions about insurers' annual reports, shows the page and quote behind each answer, and refuses to answer when the evidence doesn't hold up.

*Work in progress. Accuracy results will be added once testing is finished.*

## How it works

1. **Prepare:** `prepare.py` downloads the 2025 annual reports of AIA, Prudential, FWD and Manulife, and saves the text of every page.
2. **Search:** `search.py` finds the passages most likely to hold the answer.
3. **Ask:** `ask.py` has a small AI model, running on the same machine, answer from those passages only.
4. **Check:** ordinary code, not AI, confirms that the quote is really in the report and contains the answer. It also checks that the measure named closest to the number is the one that was asked for (`measures.py`). If anything fails, the tool tries again with the next passages, and after three tries it gives no answer.
5. **Compare:** `figures.py` repeats this for 10 key figures per insurer and saves them to `results.csv`, next to the term each company uses.

`checks.csv` and `checks_manulife.csv` hold reference figures taken from each company's separate results announcement. The `confirmed_page` column is filled in once a person has seen the figure in the annual report itself. `score.py` compares the two, and lists quotes that are real but don't show what the number is or which year it's for.

The check shows that the evidence is real. It can't tell whether the model picked last year's number, which is why accuracy is tested separately.

## Run it

```bash
pip install -r requirements.txt
python prepare.py
ollama serve                 # in a second terminal
ollama pull qwen3.5:4b
python ask.py AIA "What was the shareholder capital ratio at 31 December 2025?"
python figures.py            # all 10 figures for every insurer
python score.py              # compare with the reference figures
python -m pytest
```

The reports belong to the companies, so they are downloaded and not stored here.

## What testing changed

The first version got 24 of 30 figures right (`results_v1.csv`). Four wrong answers were real numbers for the wrong measure, such as profit before tax instead of after tax. Two figures were missed: one because the search didn't reach the balance sheet, and one because text from two columns had been mixed together.

Fixing those raised it to 26 of 30 and halved the wrong answers from four to two (`results_v2.csv`). The two left were group totals that included minority owners' profit, because the question hadn't said which version was wanted.

After fixing those, all 30 came out right, but that isn't a fair measure of accuracy because the same 30 figures were used to improve the tool. So it was then tested on Manulife, an insurer it had never seen. The questions and answers were fixed before the run, and the code was not changed afterwards.
