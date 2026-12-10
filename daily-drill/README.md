# Daily Drill pipeline

Feeds the **Brief** tab of the Daily Drill artifact with three 10-minute learning sessions a day while spending as few LLM tokens as possible.

The artifact's HTML is a fixed app shell. Each day's content is one JSON record (`briefs/<date>`) in its database, and the page already builds the day plan in code. So the only daily LLM work is choosing and writing about 20 cards.

| Step | Who | Tokens |
|---|---|---|
| `fetch.py`: pull arXiv, HN and AI feeds, drop used URLs and items older than 72 h, rank, print top 15 | code | ~2-3k printed |
| `topics.py`: today's evergreen slots (pattern, mental model, how-it-works) in strict rotation | code | ~150 |
| Pick 3 stories | LLM | small |
| `extract.py`: readable text of only the picked pages, capped at 900 words each | code | ~5-7k |
| Write the brief JSON | LLM | ~6k out |
| `validate.py`: schema, item mix, varied quiz answers, no em-dashes, every source was really opened | code | ~50 |
| Write to the DB, commit `state/` | LLM tool call | ~6k |

Adaptive mode: if the page has not been opened for 72 hours (`meta/opens.recent`), the run writes the morning session only.

`PROMPT.md` is the scheduled task's prompt. Tests: `python3 -m unittest tests/test_pipeline.py` (offline, using fixture feeds).
