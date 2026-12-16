"""Only authored prose is eligible for editing. Escape all report inputs as text."""

from dataclasses import dataclass
from html import escape

from . import gemini
from .history import require
from .privacy import redact
from .validate import validate_html


STYLE = """
:root{--paper:#fcfbf7;--ink:#182e35;--muted:#4b6062;--rule:#cbd5cf;--teal:#006758;--tint:#e0f1e9}
@media (prefers-color-scheme: dark){
:root{--paper:#101d22;--ink:#f0f3ef;--muted:#bccdc9;--rule:#39514e;--teal:#7edcc1;--tint:#183932}}
body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.75 -apple-system,"Hiragino Sans",sans-serif}
main{max-width:850px;margin:0 auto;padding:32px 24px 72px;overflow-wrap:anywhere}
h1{font-size:1rem;color:var(--muted);margin:0 0 20px;border-bottom:1px solid var(--rule);padding-bottom:12px}
h2{font-size:1.19rem;margin:32px 0 8px;line-height:1.5}
h3,summary{font-weight:600;font-size:1rem}
header h2{margin:0;color:var(--teal);font-size:.95rem}
header p{font-size:clamp(1.24rem,3vw,1.72rem);font-weight:600;line-height:1.55;max-width:32em}
p,ul{margin:6px 0 12px}
ul{padding-left:1.35em}
li{margin:3px 0}
figure{margin:18px 0 24px;padding:16px 8px;border:1px solid var(--rule);border-radius:10px}
svg{display:block;width:100%;max-width:465px;height:auto;margin:0 auto}
rect, circle{fill:var(--tint);stroke:var(--teal)}
path{fill:none;stroke:var(--teal);stroke-width:1.8}
text{font-size:15px;fill:var(--ink);font-weight:600}
figcaption{margin:8px 0 0;text-align:center;color:var(--muted);font-size:.9rem}
aside{margin:20px 0;border-left:3px solid var(--teal);padding:6px 14px}
table{width:100%;border-collapse:collapse;margin:14px 0;font-size:1rem}
td,th{padding:9px;text-align:left;vertical-align:top;border-bottom:1px solid var(--rule)}
th{background:var(--tint)}
pre{white-space:pre-wrap;background:var(--tint);padding:14px;font-size:.88rem;line-height:1.6;tab-size:4}
details{margin:14px 0;border-top:1px solid var(--rule);padding:12px 0}
summary{color:var(--teal)}
@media (max-width:550px){main{padding:20px 16px 44px}h2{margin-top:24px}h1{margin-bottom:14px}body{font-size:16px}}
"""


def page(title, conclusion, body):
    source = f"""<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><style>{STYLE}</style></head>
<body><main><h1>{escape(title)}</h1>
<header><h2>結論</h2><p>{escape(conclusion)}</p></header>
{body}</main></body></html>
"""
    validate_html(source)
    return source


def figure(labels):
    require(2 <= len(labels) <= 3 and all(0 < len(s) <= 5 for s in labels),
            "図は2〜3段階、各ラベルは5文字以内にしてください。")
    width = len(labels) * 111 - 21
    caption = escape(" → ".join(labels))
    nodes = [f'<figure><svg viewBox="0 0 {width} 52" role="img" aria-label="{caption}">']
    for n, label in enumerate(labels):
        x = n * 111
        if n:
            nodes.append(f'<path d="M{x-19} 26h16m-6 -6l6 6 -6 6"/>')
        nodes.append(f'<rect x="{x+1}" y="2" width="88" height="48" rx="7"/>'
                     f'<text x="{x+45}" y="32" text-anchor="middle">{escape(label)}</text>')
    return "".join(nodes) + "</svg></figure>"


def table(rows):
    require(len(rows) > 1 and rows[0] and all(len(r) == len(rows[0]) for r in rows))
    return "<table>" + "".join(
        "<tr>" + "".join(f"<{tag}>{escape(cell)}</{tag}>" for cell in row) + "</tr>"
        for i, row in enumerate(rows) for tag in ["td" if i else "th"]
    ) + "</table>"


def code(value):
    return f"<pre><code>{escape(value)}</code></pre>"


def delta(value):
    if not value:
        return "<p>変更なし</p>"
    if len(value) > 700 or value.count("\n") > 15:
        return "<details><summary>全文を開く</summary>" + code(value) + "</details>"
    return code(value)


@dataclass
class Report:
    documents: dict[str, str]
    conclusion: str
    changes: list[str]
    local: bool


def prepare(request, comparison, agreement=None, writer=None):
    masked = False

    def clean(value):
        nonlocal masked
        require(isinstance(value, str))
        text = redact(value)
        masked |= value != text
        return text

    # Never derive this payload by scraping HTML. Omit headings, supplied excerpts,
    # names of files, diagrams, tables, attachments and both diffs before editing.
    prose = dict(kind=request["kind"], conclusion=request["conclusion"],
                 changes=[] if comparison.label else request.get("changes", []),
                 sections=[{"paragraphs": s["paragraphs"]} for s in request.get("sections", [])],
                 names=request.get("names", []))
    require(isinstance(prose["changes"], list) and (comparison.label or prose["changes"]),
            "前回との違いを、変更点の箇条書きにしてください。")
    require(all(isinstance(s["paragraphs"], list) for s in prose["sections"]))
    title = clean(request.get("title", "確認のお願い"))
    details = ""
    if request.get("diagram"):
        details += figure([clean(s) for s in request["diagram"]])
    if request.get("table"):
        details += table([[clean(s) for s in row] for row in request["table"]])
    source = "".join(f"<blockquote>{escape(clean(s))}</blockquote>" for s in request.get("quotes", []))
    source += "".join(code(clean(s)) for s in request.get("code", []))
    source += "<h2>差分の全体</h2>"
    if comparison.files:
        source += "<h3>変更したファイル</h3>" + code(clean(comparison.files))
    source += delta(clean(comparison.patch))
    extra = ""
    if comparison.approved:
        extra = "<h3>最後に承認した版からの変更点</h3>" + delta(clean(comparison.approved_patch))

    def render(fields):
        conclusion = clean(fields["conclusion"])
        changes = [clean(s) for s in fields["changes"]]
        require(all(s.strip() for s in changes))
        body = "<h2>前回の報告からの変更点</h2>"
        if comparison.label:
            changes = [comparison.label]
            body += f"<p>{comparison.label}</p>"
        else:
            body += "<ul>" + "".join(f"<li>{escape(s)}</li>" for s in changes) + "</ul>"
        body += extra + details
        if fields.get("gemini_notice"):
            body += "<aside>" + escape(clean(fields["gemini_notice"])) + "</aside>"
        for i, section in enumerate(fields["sections"]):
            body += "<h2>" + escape(clean(request["sections"][i]["heading"])) + "</h2>"
            body += "".join(f"<p>{escape(clean(p))}</p>" for p in section["paragraphs"])
        return page(title, conclusion, body + source), conclusion, changes

    draft, _, _ = render(prose)
    documents = {}
    if comparison.spec:
        validate_html(comparison.spec)
        documents["spec.html"] = comparison.spec
    if agreement is not None:
        # Render the content as inert text, never pass the original Markdown or its path.
        documents["agreement.html"] = page("指摘への対応", "採用と見送りの理由をご確認ください。",
                                           "<h2>対応の記録</h2>" + code(clean(agreement)))
    edited = gemini.process(prose, draft, writer)
    html, conclusion, changes = render(edited)
    return Report({"report.html": html, **documents}, conclusion, changes, masked)
