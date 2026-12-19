"""Run the whole pipeline: scrape today's vacancies, then analyze them.

The two parts are independent; you can also run them separately:
    python scrape.py
    python analyze.py
"""

import analyze
import scrape


def main() -> None:
    scrape.main()
    analyze.main()


if __name__ == "__main__":
    main()
