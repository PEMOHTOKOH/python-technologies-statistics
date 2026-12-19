# Python technologies statistics

Which technologies does the Ukrainian market expect from a Python developer **right now**?
This project scrapes public Python vacancies from [jobs.dou.ua](https://jobs.dou.ua/vacancies/?category=Python),
counts in how many vacancies every technology is mentioned (overall and per experience level),
and keeps the results of every run, so you can see which technologies grow and which fade.

![Most demanded technologies](results/latest/technologies_all.png)

## Features

- **Two independent parts (SRP).** `scraping/` only downloads and stores vacancies; `analysis/` only reads CSV
  snapshots and builds statistics. The only contract between them is `data/raw/vacancies_YYYY-MM-DD.csv`.
- **Async scraping** with `asyncio` + `aiohttp`: all experience levels and all vacancy pages are downloaded concurrently
  (with a concurrency limit, a polite delay and retries).
- **Few requests.** List pages return 20 vacancies; the rest are loaded with the same XHR request the
  "More vacancies" button uses, and only when needed. Every vacancy page is downloaded once: descriptions are cached
  in `data/cache/descriptions.json`, so the next runs download only new vacancies.
- **Experience levels:** junior (0-1 y), middle (1-3 y), senior (3-5 y), senior+ (5+ y) and vacancies without a level.
- **Config** (`config.py`): technologies (regex patterns), experience levels, request limits, paths, chart sizes.
- **History:** results of every run are stored in `results/<date>/`; `results/history/` shows trends between runs.
- **No technologies config needed (optional task):** the most frequent technical words are found automatically,
  so a new popular technology appears even before it is added to `config.py`. Optional word cloud.
- **Salary analysis:** median salary by experience level and by technology.
- Only public pages, no login.

## Project structure

```
├── config.py               # all settings, list of technologies
├── scrape.py               # entry point: scraping part
├── analyze.py              # entry point: analysis part
├── main.py                 # runs both parts one after another
├── scraping/
│   ├── http_client.py      # async HTTP: semaphore, delay, retries
│   ├── parsers.py          # HTML -> data (pure functions)
│   ├── dou_scraper.py      # request plan for jobs.dou.ua
│   ├── cache.py            # cache of vacancy descriptions
│   ├── storage.py          # CSV snapshots
│   └── models.py
├── analysis/
│   ├── loader.py           # reading snapshots
│   ├── technologies.py     # counting technologies from config
│   ├── keywords.py         # config-free keywords + word cloud
│   ├── salary.py           # salary parsing and statistics
│   ├── history.py          # trends over all runs
│   └── plotting.py         # charts
├── data/raw/               # vacancies_YYYY-MM-DD.csv
├── results/
│   ├── YYYY-MM-DD/         # charts + csv of one run
│   ├── latest/             # copy of the last run (used in this README)
│   └── history/            # trends between runs
└── tests/
```

## How to run

Requires Python 3.11+.

```bash
git clone <repo-url>
cd <repo>
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
pip install -r requirements-optional.txt   # optional: word cloud, nltk stop-words
```

Run everything:

```bash
python main.py
```

or the parts separately:

```bash
python scrape.py               # -> data/raw/vacancies_<today>.csv
python scrape.py --no-cache    # re-download all vacancy descriptions
python analyze.py              # analyze the latest snapshot -> results/<date>/
python analyze.py --file data/raw/vacancies_2026-12-20.csv --top 40
```

Run it regularly (e.g. once a week) to build the history.

Tests (no internet needed: the scraper is tested against a local fake server):

```bash
pip install -r requirements-dev.txt
pytest
```

## Results

Every run produces in `results/<date>/` (and copies to `results/latest/`):

| File | What it is |
|---|---|
| `technologies_all.png`, `technologies.csv` | technologies in all vacancies (counts per level + share) |
| `technologies_junior.png`, `..._middle.png`, `..._senior.png`, `..._senior_plus.png` | the same per experience level |
| `technologies_by_level_heatmap.png` | % of vacancies of each level mentioning a technology |
| `keywords.png`, `keywords.csv`, `wordcloud.png` | most frequent technical words, without the config |
| `salary_by_level.png`, `salary_by_technology.png` | median salaries, USD |
| `summary.json` | short summary of the run |

### Requirements by experience level

![Technologies by level](results/latest/technologies_by_level_heatmap.png)

| Junior | Middle |
|---|---|
| ![junior](results/latest/technologies_junior.png) | ![middle](results/latest/technologies_middle.png) |
| **Senior** | **Senior+** |
| ![senior](results/latest/technologies_senior.png) | ![senior+](results/latest/technologies_senior_plus.png) |

### Without a technologies config

![Keywords](results/latest/keywords.png)

![Word cloud](results/latest/wordcloud.png)

### Salaries

![Salary by level](results/latest/salary_by_level.png)
![Salary by technology](results/latest/salary_by_technology.png)

### History

![History](results/history/technologies_history.png)

`results/history/technologies_trend.csv` shows how the share of every technology changed between the first and
the last run (in percentage points).

## Notes

- **Why DOU:** work.ua now answers scripts with a bot-protection page (HTTP 403), djinni does not allow scraping,
  LinkedIn requires login. DOU vacancy lists and pages are public.
- **Views and applications** are not shown publicly on DOU, so instead of them the project analyzes salaries
  (median by level and by technology).
- A technology is counted once per vacancy, no matter how many times it is mentioned. The search uses title +
  full description. Short ambiguous names (`REST`, `SOLID`, `AI`, `ML`) are matched case-sensitively to avoid
  false positives like "the rest" or "solid experience".
- To track another stack, change `CATEGORY` and `TECHNOLOGIES` in `config.py`.
