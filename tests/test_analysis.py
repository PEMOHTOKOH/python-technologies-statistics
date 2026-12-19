import pandas as pd
import pytest

import config
from analysis.keywords import tokenize, top_keywords
from analysis.salary import parse_salary
from analysis.technologies import compile_technology_patterns, count_technologies, technology_matrix

PATTERNS = compile_technology_patterns(config.TECHNOLOGIES)


def found(text: str) -> set[str]:
    matrix = technology_matrix(pd.Series([text]), PATTERNS)
    return set(count_technologies(matrix).index)


def test_technologies_detected():
    techs = found("Python/Django, DRF, PostgreSQL, Docker, k8s, AWS. CI/CD. C++ and React.js")
    assert {"Python", "Django", "DRF", "PostgreSQL", "Docker", "Kubernetes", "AWS", "CI/CD", "C++", "React"} <= techs


def test_no_false_positives():
    techs = found("We take care of the rest. Solid experience. Javascript-free email, said Maria")
    assert "REST" not in techs
    assert "SOLID" not in techs
    assert "Java" not in techs  # "Javascript" must not count as Java
    assert "Artificial Intelligence" not in techs  # "said", "email"


def test_case_sensitive_short_names():
    assert {"REST", "SOLID", "Artificial Intelligence", "Machine Learning"} <= found("REST API, SOLID, AI and ML")


def test_count_is_per_vacancy():
    matrix = technology_matrix(pd.Series(["python python python", "Python", "Go (golang)"]), PATTERNS)
    counts = count_technologies(matrix)
    assert counts["Python"] == 2
    assert counts["Go"] == 1


@pytest.mark.parametrize(
    ("text", "expected"),
    [("$3300–3500", 3400), ("від $2000", 2000), ("до $5\xa0000", 5000), ("", None), ("30000 грн", None)],
)
def test_parse_salary(text, expected):
    assert parse_salary(text) == expected


def test_keywords_without_config():
    texts = [
        "Experience with Python, FastAPI and Kafka. Знання англійської.",
        "Python developer: Django, Kafka, team work",
        "We need Python and Rust skills",
    ]
    keywords = top_keywords(texts, config.KEYWORD_EXTRA_STOPWORDS, top=5)
    assert keywords["python"] == 3
    assert keywords["kafka"] == 2
    assert "experience" not in keywords and "with" not in keywords


def test_tokenize_keeps_tech_symbols():
    assert tokenize("C++, C#, node.js і Vue.") == ["c++", "c#", "node.js", "vue"]


def test_keywords_skip_contractions_and_merge_plurals():
    texts = ["You’ll build REST APIs, we're happy", "Design an API"]
    keywords = top_keywords(texts, config.KEYWORD_EXTRA_STOPWORDS, top=10)
    assert "ll" not in keywords and "re" not in keywords
    assert keywords["api"] == 1 or keywords["api"] == 2
    assert "apis" not in keywords
