"""Lexical matching for questions and extracts, independent of stored vectors."""

import re

STOP_WORDS = set(
    "a an and are as at be by can do does for from how i in is it me my of on or our should that the their this to we what when where which who with you your please tell about according policy document documents".split()
)
RUSSIAN_STOP_WORDS = set(
    "а в во где для и из как какая какие какой каков на о по с у что это пожалуйста".split()
)


def normalize(words: set[str]) -> set[str]:
    return {word[:-1] if len(word) > 4 and word.endswith("s") else word for word in words}


def terms(text: str) -> set[str]:
    words = set(re.findall(r"[^\W_]+", text.lower()))
    return normalize(words - STOP_WORDS - RUSSIAN_STOP_WORDS)


# Shared by PostgreSQL candidate selection and Python sentence selection.
_DAY = r"(?:0?[1-9]|[12][0-9]|3[01])"
_MONTH = r"(?:0?[1-9]|1[0-2])"
_YEAR = r"[12][0-9]{3}"
_MONTH_NAME = (
    r"(?:января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря"
    r"|january|february|march|april|may|june|july|august|september|october|november|december)"
)
DATE_PATTERN = (
    rf"(?<![0-9])(?:{_DAY}[./-]{_MONTH}[./-]{_YEAR}|{_YEAR}-{_MONTH}-{_DAY}"
    rf"|{_DAY}\s+{_MONTH_NAME}\s+{_YEAR}|{_MONTH_NAME}\s+{_DAY},?\s+{_YEAR})(?![0-9])"
)


def asks_for_date(query: set[str]) -> bool:
    return query in ({"дата"}, {"даты"}, {"date"})
