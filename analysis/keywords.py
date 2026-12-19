"""Config-free analysis: the most frequent "technical" words in descriptions.

DOU vacancies are written in Ukrainian or English, and technologies are almost
always written in Latin script. So we take only Latin tokens, drop English
stop-words and generic job words, and count in how many vacancies each word
appears. A new popular technology shows up here without updating config.py.
"""

import re
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

import pandas as pd

# A token starts with a Latin letter and is not the tail of a contraction
# (you’ll, we're -> "ll", "re" are skipped).
TOKEN_RE = re.compile(r"(?<![\w'’])[a-z][a-z0-9+#]*(?:[.\-/][a-z0-9+#]+)*")

# Small built-in list, so nltk is not required. If nltk with downloaded
# stop-words is installed, its list is added as well.
ENGLISH_STOPWORDS = set(
    """
    a about above after again against all am an and any are aren't as at be because
    been before being below between both but by can can't cannot could couldn't did
    didn't do does doesn't doing don't down during each few for from further had
    hadn't has hasn't have haven't having he her here hers herself him himself his
    how i if in into is isn't it it's its itself let's me more most mustn't my myself
    no nor not of off on once only or other ought our ours ourselves out over own
    same she should shouldn't so some such than that the their theirs them themselves
    then there these they this those through to too under until up very was wasn't
    were weren't what when where which while who whom why with won't wouldn't yourself
    yourselves get got via etc able across among around every many much may might
    need needed needs per since upon whether yet already always never often still
    """.split()
)


def _stopwords(extra: Iterable[str]) -> set[str]:
    words = set(ENGLISH_STOPWORDS) | {word.lower() for word in extra}
    try:
        from nltk.corpus import stopwords  # optional dependency

        words |= set(stopwords.words("english"))
    except (ImportError, LookupError):
        pass
    return words


def tokenize(text: str) -> list[str]:
    tokens = TOKEN_RE.findall(text.lower())
    return [token.rstrip(".-/") for token in tokens]


def top_keywords(texts: Iterable[str], extra_stopwords: Iterable[str] = (), top: int = 40) -> pd.Series:
    stopwords = _stopwords(extra_stopwords)
    counter: Counter[str] = Counter()
    for text in texts:
        tokens = {token for token in tokenize(text) if len(token) > 1 and token not in stopwords}
        counter.update(tokens)  # document frequency: one vacancy = one vote
    _merge_plurals(counter)
    return pd.Series(dict(counter.most_common(top)), name="vacancies", dtype=int)


def _merge_plurals(counter: Counter[str]) -> None:
    """'apis' -> 'api', 'pipelines' -> 'pipeline' when the singular form is also present."""
    for word in list(counter):
        singular = word[:-1]
        if word.endswith("s") and not word.endswith("ss") and singular in counter:
            counter[singular] = max(counter[singular], counter.pop(word))


def save_wordcloud(frequencies: pd.Series, path: Path) -> bool:
    """Save a word cloud image if the optional `wordcloud` package is installed."""
    try:
        from wordcloud import WordCloud
    except ImportError:
        return False
    cloud = WordCloud(width=1600, height=800, background_color="white", colormap="viridis")
    cloud.generate_from_frequencies(frequencies.to_dict()).to_file(str(path))
    return True
