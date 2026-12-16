"""Preflight for the restricted, self-contained review document format.

The check is structural. Authors still check legibility in both viewports,
the meaning of the conclusion and any unrecognized sensitive information.
"""

from html import unescape
from pathlib import Path
import re
import sys
from xml.etree.ElementTree import Element, SubElement

from .privacy import sensitive


_INLINE = set('span b strong i em u s del ins mark small code kbd samp var sub sup time abbr q br wbr'.split())
_HTML = _INLINE | set("""
    html head meta title style body main header footer section article aside div
    h1 h2 h3 h4 h5 h6 p blockquote pre hr ul ol li dl dt dd figure figcaption
    table caption thead tbody tfoot tr th td colgroup col details summary svg
""".split())
_VOID = {'meta', 'br', 'wbr', 'hr', 'col'}
_SVG = set('g defs marker path rect circle ellipse line polyline polygon text tspan title desc'.split())
_GLOBAL = set('id class lang title role aria-label aria-labelledby aria-describedby'.split())
_ATTRIBUTES = {
    'th': {'colspan', 'rowspan', 'scope'}, 'td': {'colspan', 'rowspan'},
    'col': {'span'}, 'ol': {'start'}, 'time': {'datetime'}, 'details': {'open'},
}
_SVG_ATTRIBUTES = set("""
    viewbox preserveaspectratio width height x y x1 x2 y1 y2 cx cy r rx ry d
    points dx dy text-anchor dominant-baseline transform fill stroke stroke-width
    stroke-linecap stroke-linejoin stroke-dasharray marker-start marker-mid marker-end
    refx refy markerwidth markerheight orient font-size font-weight
""".split())

_HTML_ERROR = 'HTMLの構造または属性を確認してください。外部参照やスクリプトは使えません。'
_CSS_ERROR = '許可していない装飾があります。外部参照や非表示の指定を取り除いてください。'
_LEAD_ERROR = '冒頭に「結論」の見出しと、1〜3文の段落を置いてください。'
_PRIVACY_ERROR = '秘密情報や個人情報の可能性があります。内容を確認してください。'


def _require(ok, message=_HTML_ERROR):
    if not ok:
        raise ValueError(message)


# Only fragment references to markers in this document may use url(). No
# escape sequences, comments, string-based image functions or imported CSS.
_FUNCTIONS = set('var calc min max clamp minmax repeat rgb rgba hsl hsla translate scale rotate matrix'.split())
_PROPERTIES = set("""
    color background background-color font font-size font-family font-weight font-style
    line-height letter-spacing text-align text-decoration text-transform vertical-align
    max-width min-width width height min-height max-height box-sizing box-shadow
    display flex flex-direction flex-wrap flex-grow flex-basis grid-template-columns
    grid-column gap row-gap column-gap justify-content align-items align-self
    overflow overflow-x overflow-y overflow-wrap word-break white-space tab-size
    list-style list-style-type border-collapse border-spacing table-layout
    fill stroke stroke-width stroke-dasharray rx marker-start marker-mid marker-end
""".split())


def _value(value):
    _require(re.fullmatch(r"""[a-zA-Z0-9.,%#() +*/'"\t\r\n_-]+""", value)
             and '/*' not in value, _CSS_ERROR)
    local = re.sub(r'(?<![\w-])url\(#[a-zA-Z][\w-]*\)', '', value)
    _require(set(re.findall(r'([\w-]+)\s*\(', local)) <= _FUNCTIONS, _CSS_ERROR)


def _declarations(block):
    for declaration in block.split(';'):
        if not declaration.strip():
            continue
        name, _, value = declaration.partition(':')
        name, value = name.strip(), value.strip()
        _require(name in _PROPERTIES or re.fullmatch(
            r'--[\w-]+|(?:margin|padding|border)(?:-(?:top|right|bottom|left|block|inline))?'
            r'(?:-(?:width|radius|color|style|start|end))?', name), _CSS_ERROR)
        _value(value)
        if name == 'display':
            _require(value in ('block', 'inline', 'inline-block', 'flex', 'inline-flex',
                               'grid', 'inline-grid', 'table', 'table-cell'), _CSS_ERROR)
        if name.startswith('overflow'):
            _require(value not in ('hidden', 'clip'), _CSS_ERROR)
        if name in ('font', 'font-size', 'line-height'):
            _require(not re.match(r'0+(?:\.0+)?(?![\d.])', value), _CSS_ERROR)
        if name == 'color':
            _require(value != 'transparent', _CSS_ERROR)


def _stylesheet(css):
    parts = re.split(r'([{}])', css)
    media = rule = False
    for token, brace in zip(parts[::2], parts[1::2]):
        token = token.strip()
        if rule:
            _require(brace == '}', _CSS_ERROR)
            _declarations(token)
            rule = False
        elif brace == '}':
            _require(media and not token, _CSS_ERROR)
            media = False
        elif token.startswith('@media'):
            _require(not media and re.fullmatch(r'@media\s+[a-zA-Z0-9:(),.\s-]+', token), _CSS_ERROR)
            media = True
        else:
            _require(re.fullmatch(r'[\w .,#:>*+\r\n\t-]+', token), _CSS_ERROR)
            rule = True
    _require(not rule and not media and not parts[-1].strip(), _CSS_ERROR)


def _check_attrs(tag, attrs, svg):
    if tag == 'meta':
        _require(attrs == {'charset': 'utf-8'} or (
            set(attrs) == {'name', 'content'} and attrs['name'] == 'viewport'))
        return
    allowed = _GLOBAL | _ATTRIBUTES.get(tag, set())
    if svg:
        allowed |= _SVG_ATTRIBUTES | {'aria-hidden'}
        for name in _SVG_ATTRIBUTES & attrs.keys():
            _value(attrs[name])
        if tag == 'svg' and 'xmlns' in attrs:
            _require(attrs['xmlns'] == 'http://www.w3.org/2000/svg')
            allowed.add('xmlns')
    _require(attrs.keys() <= allowed)


# Parse a small unambiguous subset. Do not silently repair malformed HTML,
# infer missing quotes/closing tags, or skip unknown declarations/attributes.
_ATTR = re.compile(r"""\s+([a-zA-Z][a-zA-Z0-9-]*)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'))?""", re.ASCII)


def _parse(source):
    _require(not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', source))
    source = re.sub(r'\A\s*<!doctype html>', '', source.removeprefix('\ufeff'), flags=re.I | re.ASCII)
    root = Element('document')
    stack = [root]
    svg = False
    for match in re.finditer(r'[^<]+|<[^<>]*>|<', source):
        token = match[0]
        parent = stack[-1]
        if not token.startswith('<'):
            if parent.tag != 'style':
                token = unescape(token)
            if len(parent):
                parent[-1].tail = (parent[-1].tail or '') + token
            else:
                parent.text = (parent.text or '') + token
            continue
        if token.startswith('</'):
            _require(len(stack) > 1 and token.lower() == f'</{parent.tag}>')
            if parent.tag == 'style':
                _stylesheet(parent.text or '')
            if parent.tag == 'svg':
                svg = False
            stack.pop()
            continue
        _require(parent.tag not in {'style', 'title'})
        if re.fullmatch(r'<!--(?!-)(?:(?!--).)*-->', token, re.S):
            continue
        start = re.fullmatch(r'<([a-zA-Z][a-zA-Z0-9]*)(.*?)(/?)>', token, re.S)
        _require(start and len(stack) <= 64)
        tag, raw, closed = start.groups()
        tag = tag.lower()
        raw = raw.rstrip(' \t\r\n')
        _require(tag in (_SVG if svg else _HTML))
        svg = svg or tag == 'svg'
        attrs = {}
        pos = 0
        while pos < len(raw):
            attr = _ATTR.match(raw, pos)
            _require(attr)
            name, double, single = attr.groups()
            name = name.lower()
            value = double if double is not None else single
            _require(name not in attrs and (value is not None or name == 'open'))
            attrs[name] = unescape(value or '')
            pos = attr.end()
        _check_attrs(tag, attrs, svg)
        element = SubElement(parent, tag, attrs)
        if closed:
            _require(tag in _VOID or svg and tag != 'svg')
        elif tag not in _VOID:
            stack.append(element)
    _require(len(stack) == 1)
    return root


def _blank(element):
    return not (element.text or '').strip() and all(not (c.tail or '').strip() for c in element)


def _body(root):
    body = root
    if len(root) and root[0].tag == 'html':
        html = root[0]
        _require(len(root) == 1 and _blank(root) and _blank(html))
        _require([c.tag for c in html] == ['head', 'body'])
        head, body = html
        _require(_blank(head) and all(c.tag in ('title', 'meta', 'style') for c in head))
    _require(all(e.tag not in ('html', 'head', 'meta', 'body', 'style') for e in body.iter()
                 if e is not body))
    return body


def _blocks(element):
    _require(_blank(element), _LEAD_ERROR)
    for child in element:
        if child.tag in ('main', 'header', 'section', 'article', 'div'):
            yield from _blocks(child)
        else:
            yield child


def _text(element):
    _require(all(c.tag in _INLINE for c in element.iter() if c is not element), _LEAD_ERROR)
    return ''.join(element.itertext()).strip()


def _conclusion(body):
    blocks = _blocks(body)
    first = next(blocks, None)
    if first is not None and first.tag == 'h1':
        _text(first)
        first = next(blocks, None)
    if first is not None and first.tag == 'p' and set(first.get('class', '').split()) & {'lead', 'meta'}:
        _text(first)
        first = next(blocks, None)
    _require(first is not None and first.tag == 'h2' and _text(first) == '結論', _LEAD_ERROR)
    count = 0
    for paragraph in blocks:
        if paragraph.tag != 'p':
            break
        parts = re.split(r'[。｡．！？!?]+|\.+(?=\s|$)', _text(paragraph))
        sentences = sum(any(c.isalnum() for c in part) for part in parts)
        _require(sentences, _LEAD_ERROR)
        count += sentences
    _require(1 <= count <= 3, _LEAD_ERROR)


def _visible(element):
    # Join words split by emphasis, but keep a heading from consuming a key's
    # word boundary at the start of the next paragraph.
    yield element.text or ''
    for child in element:
        if child.tag not in _INLINE:
            yield '\n'
        yield from _visible(child)
        if child.tag not in _INLINE:
            yield '\n'
        yield child.tail or ''


def validate_html(source: str) -> None:
    """Validate the exact source to be opened. Never log the rejected input."""
    root = _parse(source)
    body = _body(root)
    _conclusion(body)
    _require(not sensitive(source) and not sensitive(''.join(_visible(body))), _PRIVACY_ERROR)


def main():
    if len(sys.argv) != 2:
        print('使い方  python3 -m scripts.review_html.validate file.html', file=sys.stderr)
        return 2
    try:
        source = Path(sys.argv[1]).read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        print('UTF-8のHTMLファイルを読み込めません。', file=sys.stderr)
        return 1
    try:
        validate_html(source)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
