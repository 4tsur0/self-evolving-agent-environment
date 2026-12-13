import re

_RE = re.compile(r"(\d+)h(\d+)m")


def parse_duration(text):
    """Return the number of seconds in a duration such as "1h30m"."""
    m = _RE.fullmatch(text)
    if not m:
        return 0
    return int(m[1]) * 3600 + int(m[2]) * 60
