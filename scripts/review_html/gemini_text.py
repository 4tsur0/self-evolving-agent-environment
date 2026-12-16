"""Length and lossless placeholders for the writer's prose only."""

from html.parser import HTMLParser
import re
import unicodedata

from .privacy import sensitive


class Unsafe(ValueError):
    """No more calls should be made in this session."""


class _Counter(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sections = [0]
        self.prose = self.excluded = 0

    def handle_starttag(self, tag, attrs):
        if tag == 'h2' and not self.excluded:
            self.sections.append(0)
        self._change(tag, 1)

    def handle_endtag(self, tag):
        self._change(tag, -1)

    def _change(self, tag, delta):
        if tag in ('p', 'li', 'blockquote', 'q'):
            self.prose += delta
        if tag in ('svg', 'table', 'code', 'pre', 'figcaption', 'script', 'style',
                   'h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            self.excluded += delta

    def handle_data(self, data):
        if self.prose and not self.excluded:
            self.sections[-1] += len(''.join(data.split()))


def counts(html: str) -> list[int]:
    counter = _Counter()
    counter.feed(html)
    counter.close()
    return counter.sections


def too_long(html: str) -> bool:
    sizes = counts(html)
    return sum(sizes) > 1200 or max(sizes) > 400


# Plain excerpts cannot be identified by syntax. Exclude by provenance first.
_UNSAFE = re.compile(
    r'[`{}<>=;#$|@]|://|\b(?:def|class|function|const|var|let|import|return|'
    r'print|echo|sudo|curl|chmod|rm|cat|select|eval|exec|export)\b|'
    r'[a-z_]\w*\s*\(|(?:^|\s)(?://|--?\w)|(?:ファイル|原文|引用|抜粋|出典|本文|出力)\s*[:「『]|'
    r'(?:引用|抜粋|から転載)|\w+\.\w+:\d+',
    re.I | re.M,
)
# Conservatively protect Latin identifiers (including code names), paths and
# numerals in addition to the writer's list, including names in Japanese.
_PROTECTED = (r'(?:[a-zA-Z]:|~|\.{1,2})?[\\/][^\s、。！？「」]+|'
              r'[a-zA-Z_][a-zA-Z_\d.\-]*(?:[\\/][^\s、。！？「」]+)?|'
              r'[+−\-]?\d+(?:[.,:．，]\d+)*[%％]?|[〇一二三四五六七八九十百千万億兆]+')
_MARK = re.compile(r'【[0-9]+】')


def inspect_text(text: str):
    if not isinstance(text, str) or not text.strip():
        raise Unsafe
    normalized = unicodedata.normalize('NFKC', text)
    if (any(unicodedata.category(c).startswith('C') and c not in '\n\t' for c in text)
            or sensitive(text) or sensitive(normalized) or _UNSAFE.search(normalized)):
        raise Unsafe


class Protection:
    def __init__(self, lines, names):
        if not isinstance(names, list) or any(
                not isinstance(name, str) or not name.strip() for name in names):
            raise Unsafe
        self.pattern = re.compile('|'.join([
            *map(re.escape, sorted(names, key=len, reverse=True)), _PROTECTED]))
        self.values = {}
        self.masked = []
        for line in lines:
            inspect_text(line)
            if '【' in line or '】' in line:
                raise Unsafe
            self.masked.append(self.pattern.sub(self._replace, line))

    def _replace(self, match):
        key = f'【{len(self.values)}】'
        self.values[key] = match[0]
        return key

    def validate(self, lines):
        if not isinstance(lines, list) or len(lines) != len(self.masked):
            raise Unsafe
        for old, new in zip(self.masked, lines):
            inspect_text(new)
            if _MARK.findall(old) != _MARK.findall(new):
                raise Unsafe
            rest = _MARK.sub('', new)
            if '【' in rest or '】' in rest or self.pattern.search(rest):
                raise Unsafe

    def restore(self, text):
        inspect_text(text)
        if any(key not in self.values for key in _MARK.findall(text)):
            raise Unsafe
        return _MARK.sub(lambda m: self.values[m[0]], text)
