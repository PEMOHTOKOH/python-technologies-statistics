from pathlib import Path

from scraping.parsers import parse_vacancy_description, parse_vacancy_id, parse_vacancy_list

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_vacancy_list():
    previews = parse_vacancy_list((FIXTURES / "list_page.html").read_text(encoding="utf-8"))
    assert [p.id for p in previews] == [100001, 100002, 100003]
    hot = previews[0]
    assert hot.url == "https://jobs.dou.ua/companies/acme/vacancies/100001/"  # tracking removed
    assert hot.title == "Data Engineer | Python, Snowflake, Azure"
    assert hot.company == "Acme Recruitment"
    assert hot.salary == "$3300–3500"
    assert hot.cities == "Київ"
    assert hot.date == "30 листопада"
    assert previews[1].salary == ""


def test_parse_vacancy_description():
    text = parse_vacancy_description((FIXTURES / "vacancy_page.html").read_text(encoding="utf-8"))
    assert text.startswith("Requirements")
    assert "FastAPI, Django REST Framework" in text
    assert "Відгукнутися" not in text
    assert "\xa0" not in text


def test_parse_vacancy_id():
    assert parse_vacancy_id("https://jobs.dou.ua/companies/x/vacancies/381407/?from=list_hot") == 381407
    assert parse_vacancy_id("https://jobs.dou.ua/companies/x/") is None


def test_empty_html():
    assert parse_vacancy_list("") == []
    assert parse_vacancy_description("<html></html>") == ""
