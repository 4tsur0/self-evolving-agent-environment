import html
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.review_html.privacy import redact, sensitive
from scripts.review_html.validate import validate_html


ROOT = Path(__file__).resolve().parents[1]
LEAD = '<h2 id="conclusion">結論</h2><p>更新しました。<strong>承認しますか？</strong></p>'


def page(body=LEAD, css=''):
    return ('<!doctype html><html lang="ja"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>報告</title><style>' + css + '</style></head>'
            '<body><main>' + body + '</main></body></html>')


class ValidateTest(unittest.TestCase):
    def test_real_template(self):
        validate_html((ROOT / 'templates/flow/spec.html').read_text(encoding='utf-8'))

    def test_report(self):
        payload = '<script>alert("not markup")</script>\n<img src="//outside.invalid/a">'
        body = (
            '<header><h1>仕様</h1><p class="lead">第2版・<code>spec.html</code></p></header>'
            '<section>' + LEAD + '<p>3.12.1で試しました。</p></section>'
            '<h2>変更点</h2><aside><ol><li>表示</li></ol></aside>'
            '<table><tr><th scope="col">変更</th><td>完了</td></tr></table>'
            '<figure><svg xmlns="http://www.w3.org/2000/svg" role="img" aria-hidden="true"'
            ' viewBox="0 0 80 20"><defs><marker id="arr"><path d="M0,0 L1,1"/>'
            '</marker></defs><line x1="2" y1="10" x2="18" y2="10" marker-end="url(#arr)"/>'
            '<text x="22" y="15">確認</text></svg></figure>'
            '<details open><summary>差分</summary><pre><code>' + html.escape(payload)
            + '</code></pre></details>'
        )
        css = (':root{--ink:#123}body{color:var(--ink);max-width:min(55rem,100%)}'
               '@media (max-width: 600px){main{display:grid;gap:1rem}}')
        validate_html(page(body, css))

    def test_short_conclusions(self):
        for paragraph in ('<p>完了</p>', '<p><b>完了。</b>確認をお願いします！</p><p>進めますか？</p>',
                          '<p>Done. Ready? Yes!</p>', '<p>更新しました&#x3002;</p>'):
            with self.subTest(paragraph=paragraph):
                validate_html('<h2>結論</h2>' + paragraph)

    def test_conclusion_must_be_first_and_visible(self):
        for body in (
            '', '結論です。', '<h2>結論</h2>', '<p>先に読むもの</p>' + LEAD,
            '<h2>目的</h2>' + LEAD, '<ul><li>前置き</li></ul>' + LEAD,
            '<h2>結論</h2><p></p>', '<h2>結論</h2><p>。 ！？</p>',
            '<h2>結論</h2><p>一。二。三。四。</p>',
            '<h2>結論</h2><p>一．二．三．四．</p>',
            '<h2>結論</h2><p>One. Two. Three. Four.</p>',
            '<h2>結論</h2><p>一？二！三。四</p>', LEAD + '<p>三。</p><p>四。</p>',
            '<details>' + LEAD + '</details>', '<div hidden>' + LEAD + '</div>',
            '<section aria-hidden="true">' + LEAD + '</section>',
            '<h2>結論</h2><p><details>隠す</details></p>',
            '<h2>結論</h2><p>&#8203;</p>', '<h2>結論</h2><p><br></p>',
        ):
            with self.subTest(body=body), self.assertRaises(ValueError):
                validate_html(page(body))

    def test_reject_active_markup_and_ambiguous_parsing(self):
        for payload in (
            '<img src="file:///tmp/one">', '<video poster="movie"/>', '<audio src="song"/>',
            '<link rel="preload" href="a">', '<base href="https://outside.invalid/">',
            '<a href="#a">a</a>', '<object data="a"></object>', '<iframe srcdoc="x"></iframe>',
            '<script>alert(1)</script>', '<ScRiPt src="//outside.invalid"></ScRiPt>',
            '<meta http-equiv="refresh" content="0; URL=/x">', '<meta charset="shift_jis">',
            '<picture><source srcset="a"></picture>', '<form action="a"></form>',
            '<math><mtext></mtext></math>', '<span onclick="noop()">abc</span>',
            '<p style="background:url(a)">a</p>', '<span class="x" CLASS="y"></span>',
            '<svg><use href="#here"/></svg>', '<svg><image xlink:href="/x"/></svg>',
            '<svg><animate attributeName="href"/></svg>', '<svg><foreignObject/></svg>',
            '<svg><path fill="u&#114;l(//outside.invalid)"/></svg>',
            '<svg><path stroke="url(file:///etc/hosts)"/></svg>',
            '<svg><style>text{fill:url(https://outside.invalid)}</style></svg>',
            '<svg><script>alert(1)</script></svg>', '<svg onload="alert(1)"></svg>',
            '<svg><g></svg>', '<p/>', '<!--><img src="//outside.invalid">-->',
            '<!---!><script>alert(1)</script>-->', '<!DOCTYPE html SYSTEM "x">',
            '<?xml-stylesheet href="file:///x"?>', '<p title="broken>test</p>',
            '<p\x00onclick="go()">x</p>', '<div class=x></div>', '<svg><g',
        ):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate_html(page(LEAD + payload))

    def test_reject_active_or_hidden_css(self):
        for css in (
            '@import "//outside.invalid";', '@font-face{font-family:x;src:url(local)}',
            'p{background:url(//outside.invalid)}', 'p{background:URL("/relative")}',
            'p{background:url(data:image/png;base64,AAAA)}',
            'p{background:image-set("one" 1x)}', 'p{background:-webkit-image-set("one" 1x)}',
            'p{background:image("a")}', 'p{--asset:url(file:///tmp/a)}',
            r'p{background:u\72l(a)}', r'p{background:\69mage-set("a" 1x)}',
            'p{cursor:url(a),auto}', 'p{background:u/**/rl(a)}', 'p{content:attr(title)}',
            'p{opacity:0}', 'p{display:none}', 'p{display:var(--invisible)}',
            'p{font-size:0px}', 'p{visibility:hidden}', 'p{color:transparent}',
            '@media (max-width:600px){p{display:none}}', 'p{color:#fff',
            '</style><script>evil()</script><style>',
        ):
            with self.subTest(css=css), self.assertRaises(ValueError):
                validate_html(page(css=css))

    def test_sensitive_source_and_visible_text(self):
        for payload in ('<p>fa<strong>ke@</strong>example.invalid</p>',
                        '<p>API_<b>KEY</b>=placeholder</p>',
                        '<h2>Data</h2><p>API_<b>KEY</b>=placeholder</p>',
                        '<p>foo&#64;example.invalid</p>', '<!-- foo@example.invalid -->',
                        '<p title="foo@example.invalid">文</p>'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate_html(page(LEAD + payload))

    def test_cli_sanitizes_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'private@example.invalid.html'
            for content, expected in [(None, 1), (b'\xff', 1), (page().encode(), 0),
                                      (page(LEAD + '<p>private@example.invalid</p>').encode(), 1)]:
                if content is not None:
                    file.write_bytes(content)
                proc = subprocess.run([sys.executable, '-m', 'scripts.review_html.validate', str(file)],
                                      cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(proc.returncode, expected)
                self.assertNotIn('private', proc.stdout + proc.stderr)
                self.assertNotIn('Traceback', proc.stderr)


class PrivacyTest(unittest.TestCase):
    def test_no_secret_in_clean_hashes_or_explanatory_text(self):
        clean = ('秘密情報や個人情報は渡しません。電話番号は伏せています。\n'
                 'API キーの保護、パスワードの変更。Bearer tokens are not included.\n'
                 'Git 0123456 0123456789abcdef0123456789abcdef01234567\n'
                 'SHA-256 ' + '0123456789abcdef' * 4 + '\n'
                 'main/task-configuration-v1.2.3, 127.0.0.1, 2026-12-17')
        self.assertFalse(sensitive(clean))
        self.assertEqual(redact(clean), clean)

    def test_sensitive_values_including_filenames(self):
        for value in (
            'foo@example.invalid.txt', 'name+test@dept.example.org', 'foo&#64;example.org',
            '担当者の氏名：試験 太郎', '氏名: 試験 太郎', '住所：東京都千代田区架空町1-2',
            '氏名は試験太郎です。', 'Name: Sample Person', 'Full name: Placeholder',
            'パスワードは「サンプル」', 'APIキー=架空の値', '電話番号：０９０１２３４５６７８',
            '090-1234-5678', '+81-90-1234-5678', '03-1234-5678', '123-45-6789',
            '4111 1111 1111 1111', '〒123-4567 架空町', '/Users/placeholder/private.txt',
            'Bearer abcdefghijk', 'Authorization: Basic ZmFrZTphYmM=', 'AWS_SECRET_ACCESS_KEY=sample',
            'ghp_ABCDEFGH123456789', 'sk-proj-1234567890', 'API_KEY=sk-...',
            'command --token placeholder', 'API KEY is sample',
            'github_pat_faketoken12345', 'AKIA0123456789ABCDEF', 'xoxb-9876543210',
            'postgres://sample:fake@localhost/db', '{"password": "a b c"}',
            '-----BEGIN OPENSSH PRIVATE KEY-----\n+payload\n+-----END OPENSSH PRIVATE KEY-----',
        ):
            with self.subTest(value=value):
                self.assertTrue(sensitive(value))
                masked = redact(value)
                self.assertIn('［伏せ字］', masked)
                self.assertFalse(sensitive(masked))
                self.assertEqual(redact(masked), masked)
                self.assertNotIn(value, masked)

    def test_multiline_assignments(self):
        for value in ('+API_KEY = \\\n+  PRIVATE', '+password: |\n+  PRIVATE\n+  PRIVATE',
                      'token = """\nPRIVATE\n"""', "secret = '''PRIVATE\nPRIVATE'''",
                      'password=\n\n  PRIVATE', 'token:\n+  PRIVATE'):
            with self.subTest(value=value):
                source = '前\n' + value + '\n後'
                self.assertTrue(sensitive(source))
                masked = redact(source)
                self.assertNotIn('PRIVATE', masked)
                self.assertTrue(masked.startswith('前\n') and masked.endswith('\n後'))
                self.assertFalse(sensitive(masked))

    def test_complete_diffs_and_private_key_assignment(self):
        source = ('--- a/foo@example.invalid.txt\n+++ b/file.txt\n@@ -1,3 +1,5 @@\n'
                  '-API_KEY=FAKE FIRST\n+API_KEY:\n+  FAKE SECOND\n'
                  '+PRIVATE_KEY=-----BEGIN PRIVATE KEY-----\n+PRIVATE PAYLOAD\n'
                  '+-----END PRIVATE KEY-----\n+保持する行\n')
        masked = redact(source)
        for leaked in ('example.invalid', 'FAKE', 'PAYLOAD', 'PRIVATE KEY'):
            self.assertNotIn(leaked, masked)
        for retained in ('+++ b/file.txt', '@@ -1,3 +1,5 @@', '+保持する行'):
            self.assertIn(retained, masked)
        self.assertFalse(sensitive(masked))
        self.assertEqual(redact(masked), masked)


if __name__ == '__main__':
    unittest.main()
