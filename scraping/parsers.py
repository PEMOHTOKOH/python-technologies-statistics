"""Pure HTML parsing functions (no network here)."""

import re

from bs4 import BeautifulSoup, Tag

from scraping.models import VacancyPreview

VACANCY_ID_RE = re.compile(r"/vacancies/(\d+)/?")


def _clean(text: str | None) -> str:
    """Collapse whitespace and non-breaking spaces."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _text(parent: Tag, selector: str) -> str:
    element = parent.select_one(selector)
    return _clean(element.get_text(" ")) if element else ""


def parse_vacancy_id(url: str) -> int | None:
    match = VACANCY_ID_RE.search(url)
    return int(match.group(1)) if match else None


def normalize_vacancy_url(url: str) -> str:
    """Remove tracking query string (?from=list_hot) so urls can be compared."""
    return url.split("?", 1)[0]


def parse_vacancy_card(card: Tag) -> VacancyPreview | None:
    link = card.select_one("a.vt")
    if link is None or not link.get("href"):
        return None

    url = normalize_vacancy_url(link["href"])
    vacancy_id = parse_vacancy_id(url)
    if vacancy_id is None:
        return None

    return VacancyPreview(
        id=vacancy_id,
        url=url,
        title=_clean(link.get_text()),
        company=_text(card, "a.company"),
        salary=_text(card, ".salary"),
        cities=_text(card, ".cities"),
        date=_text(card, ".date"),
        short_description=_text(card, ".sh-info"),
    )


def parse_vacancy_list(html: str) -> list[VacancyPreview]:
    """Parse a vacancies list page or the html chunk returned by xhr-load."""
    soup = BeautifulSoup(html, "html.parser")
    previews = []
    for card in soup.select("li.l-vacancy"):
        preview = parse_vacancy_card(card)
        if preview is not None:
            previews.append(preview)
    return previews


def parse_vacancy_description(html: str) -> str:
    """Return plain text of a vacancy description from the vacancy page."""
    soup = BeautifulSoup(html, "html.parser")
    section = soup.select_one(".b-vacancy .vacancy-section") or soup.select_one(
        ".vacancy-section"
    )
    if section is None:
        return ""
    for br in section.find_all("br"):
        br.replace_with("\n")
    lines = (_clean(line) for line in section.get_text("\n").splitlines())
    return "\n".join(line for line in lines if line)
