"""Pattern checks for prose, filenames and complete diffs, before escaping.

A human must still check names, arbitrary opaque values, unusual encodings and
context. A negative match is never sufficient authority to transmit text.
"""

from html import unescape
import re
import unicodedata


_MASK = '［伏せ字］'

# Scan complete inputs, including deleted lines, continuation lines and filenames.
# Mask through the end of the line for assignments. Secrets can contain spaces
# and shell punctuation. Keep a diff's +/- signs and other lines when possible.
_PEM = re.compile(
    r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)',
    re.IGNORECASE,
)
_KEY = (
    r'(?:[a-z0-9]{1,32}[_-]){0,5}(?:api[ _-]?key|access[ _-]?key(?:[ _-]?id)?|'
    r'(?:access|auth|refresh|id|session|bearer)[ _-]?token|token|secret(?:[ _-]?key)?|'
    r'password|passwd|passphrase|pwd|private[ _-]?key|authorization|cookie|'
    r'client[ _-]?secret|full[ _-]?name|first[ _-]?name|last[ _-]?name|'
    r'e-?mail|phone|mobile|ssn|street[ _-]?address|date[ _-]?of[ _-]?birth)'
    r'|(?:API[ \t]?|秘密|認証|アクセス)キー|トークン|パスワード|暗証番号|シークレット|'
    r'秘密情報|個人情報|氏名|お名前|住所|生年月日|マイナンバー|電話番号|メールアドレス'
)
_ASSIGNMENT = (
    rf'(?<![a-z0-9])(?:{_KEY})["\']?[ \t]*(?:=>|[:=]|is[ \t]|[はが](?=[「『"a-z0-9])|を「)[ \t]*'
    r'(?:\r?\n[ +\-\t]*)*'
    # Triple-quoted strings, YAML blocks and shell line continuations.
    r'(?:(?P<quote>"""|\'\'\')[\s\S]*?(?:(?P=quote)|\Z)'
    r'|[|>][+-]?[ \t]*(?:\r?\n[+-]?[ \t]+[^\r\n]*)+'
    r'|(?:[^\r\n]*\\[ \t]*\r?\n)*[^\r\n]+)'
)
_PATTERN = re.compile('|'.join((
    _ASSIGNMENT,
    rf'--(?:{_KEY})[ \t]+[^\r\n]+',
    r'(?<![a-z0-9])(?:bearer|basic)\s+[a-z0-9._~+/=-]{8,}',
    r'(?<![a-z0-9])(?:sk[-_]|rk_(?:live|test)_|gh[pousr]_|github_pat_|glpat-|xox[baprs]-|'
    r'(?-i:AIza|AKIA|ASIA)|ya29\.)[a-z0-9._-]{8,}',
    r'eyJ[a-z0-9_-]+\.[a-z0-9_-]+\.[a-z0-9_-]+',
    r'[a-z][a-z0-9+.-]{0,24}://[^\s/@]+@[^\s/]+',
    r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]{1,128}@[a-z0-9-]+(?:\.[a-z0-9-]+)+",
    r'(?<![a-z0-9])(?:\+81[ -]?(?:\(0\))?|\(?0)'
    r'(?:[1-9][ )-]?\d{4}|[1-9]\d[ )-]?\d{3,4}|[1-9]\d{2}[ )-]?\d{2,3}|[1-9]\d{3}[ )-]?\d{1,2})'
    r'[ -]?\d{4}(?![a-z0-9])',
    r'(?<![a-z0-9])(?:\+?1[ -]?)?\(?\d{3}\)?[ -]\d{3}[ -]\d{4}(?![a-z0-9])',
    r'(?<![a-z0-9])(?:\d{3}-\d{2}-\d{4}|\d{4}(?:[ -]?\d{4}){2,3})(?![a-z0-9])',
    r'〒\s*\d{3}[ -]?\d{4}[^\r\n]*',
    r'(?:氏名|お名前|住所)は[一-龥]{2,}[^\r\n]*',
    r'(?<![a-z0-9])name:[ \t]+[a-z]{2,}[ \t]+[a-z]{2,}[^\r\n]*',
    r'(?:東京都|北海道|大阪府|京都府|[一-龥]{2,3}県)[一-龥ぁ-んァ-ン]{1,20}[市区町村郡][^\r\n]*',
    r'(?:/Users/|/home/|[A-Z]:\\Users\\)[^\s/\\]+',
)), re.IGNORECASE)


def _normalized(text: str) -> str:
    return unicodedata.normalize('NFKC', unescape(text))


def sensitive(text: str) -> bool:
    """Check the original and a decoded view without modifying clean inputs."""
    return any(_PEM.search(view) or _PATTERN.search(view)
               for view in {text, _normalized(text)})


def redact(text: str) -> str:
    """Conservatively remove recognized data, including encoded equivalents."""
    masked = _PATTERN.sub(_MASK, _PEM.sub(_MASK, text))
    if not sensitive(masked):
        return masked
    # A decoded entity or full-width form can change offsets. Do not splice
    # decoded indices into the source, or expose part of a multi-line secret.
    decoded = _normalized(masked)
    if _PEM.search(decoded) or any('\n' in m[0] for m in _PATTERN.finditer(decoded)):
        return _MASK
    lines = '\n'.join(_MASK if sensitive(line) else line for line in masked.split('\n'))
    return _MASK if sensitive(lines) else lines
