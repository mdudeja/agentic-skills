"""Small helpers for text, time and printed commands."""

import datetime
import re
import shlex
import sys
from pathlib import Path


class Problem(Exception):
    """Something the caller has to know about. Printed without a traceback."""


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def one_line(text):
    return " ".join(text.split())


def shorten(text, limit=100):
    text = one_line(text)
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def quote(text):
    """As a Markdown quote, so no line in it can be read as a field or heading."""
    return "\n".join(("> " + line).rstrip() for line in text.strip().splitlines())


def safe(text):
    """Indent headings, which would otherwise start a new section."""
    return re.sub(r"^(#{1,2} )", r" \1", text.strip(), flags=re.M)


def from_argument(value):
    return sys.stdin.read().strip() if value == "-" else value


def command(*parts):
    words = ["python3", str(Path(__file__).resolve().with_name("issues.py")), *parts]
    return " ".join(shlex.quote(word) for word in words)
