# FinChat

A small FAQ chatbot for a fictional payments app, FinPay, with an automated test
suite that checks whether its answers are correct, safe and consistent.

FinPay and all its rules, limits and timelines are made up.

**Status:** Phase 1 of 9. The FAQ loader and retriever work. There is no chatbot yet.

## Setup

Needs Python 3.11 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the tests

```bash
pytest
```

## Try the retriever

```bash
python -m app.retriever "how long does a refund take"
```

## Choosing the threshold

The retriever returns no FAQs when the best match scores below `MIN_SCORE` (0.13,
in `app/config.py`). In a trial of 23 answerable questions and 14 that the FAQs
don't cover:

- The lowest score for an answerable question was 0.151 ("refnd kab milega").
- The highest score for an uncovered question was 0.403 ("Can I send money to the USA?").

These ranges overlap, so no threshold separates them cleanly. It is set low to
keep every answerable question. The LLM has to handle uncovered questions that
get through (5 of the 14 did), and the evaluation suite will test that.
