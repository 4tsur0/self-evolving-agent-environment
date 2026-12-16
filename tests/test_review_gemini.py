"""AC8–11. No connection to agy or to the developer's HOME, even on errors."""

import hashlib
from datetime import date
from scripts.review_html.exchange import Exchange, Pending
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.review_html import gemini as g
from scripts.review_html import gemini_session as session
from scripts.review_html.gemini_text import Protection, Unsafe


def html(*sizes):
    return '<h2>次</h2>'.join('<p>' + '報' * n + '</p>' for n in sizes)


LONG = html(401)
REPORT = {'kind': 'implementation', 'conclusion': '設定は削除しません。'}
GOOD = {'summary': '設定を残す。', 'terms': []}
HAZARDS = ['def unsafe(x):', 'const foo = 2', '`private()`', '> 資料の抜粋',
           'ファイル：「未公開の内容」', '引用:社内の資料', 'API_KEY=fake',
           '氏名：仮の氏名', 'test@example.org', '090-1234-5678']


class Counting(unittest.TestCase):
    def test_counts(self):
        sample = """
          見出し以外の外側<p>あ <b>い</b>&amp;　<code>除外</code>
          <svg><text>除外</text></svg></p>
          <h2>いろいろ</h2><blockquote><p>た</p><ul><li>ち
          <ul><li>つ</li></ul></li></ul></blockquote>
          <table><tr><td><p>表</p></td></tr></table>
          <figcaption><p>図の説明</p></figcaption><pre>除外</pre>
          <h2>空</h2><h2>引用</h2><q>て</q>"""
        self.assertEqual(g.counts(sample), [3, 3, 0, 1])

    def test_missing_record_never_starts_even_with_piped_input(self):
        home = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, HOME=home))
        with patch('sys.stdin', io.StringIO('はい\n')), patch('sys.stderr', io.StringIO()), \
                patch('shutil.which', return_value='/fake/agy'), patch('subprocess.run') as run:
            self.assertEqual(g.process(REPORT, LONG)['gemini_notice'], g.SKIPPED)
            run.assert_not_called()

    def test_no_prose(self):
        self.assertEqual(g.counts(''), [0])
        self.assertFalse(g.too_long('<code>' + LONG + '</code>'))


class Flow(unittest.TestCase):
    def setUp(self):
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, HOME=str(home), PATH=str(home),
                                     GEMINI_API_KEY='do-not-forward', PWD='private'))
        self.rule = home / '.gemini/config/AGENTS.md'
        self.rule.parent.mkdir(parents=True)
        self.rule.write_text('個別の情報は含まない。')
        self.binary = home / 'agy'
        self.binary.touch(mode=0o700)
        self.enterContext(patch.object(subprocess, 'run', self.fake))
        self.log = self.enterContext(patch('sys.stderr', new_callable=io.StringIO))
        self.enterContext(patch('sys.stdin', io.StringIO('')))
        self.record = home / '.config/review-html/subscription.json'
        self.record.parent.mkdir(mode=0o700, parents=True)
        self.eligible = dict(checked_on=str(date.today()), account_confirmed=True,
                             subscription_only=True, extra_spend=False, model=session.MODEL,
                             global_rules_reviewed=True, global_rules=session._rules())
        self.record.write_text(json.dumps(self.eligible))
        self.record.chmod(0o600)
        self.control = ''
        self.calls, self.dirs, self.outbound, self.prompts = [], [], [], []
        self.rewrite = None
        self.checks = [GOOD]
        self.edits, self.decline = [], []

    def writer(self, question):
        self.prompts.append(question)
        if self.decline and self.decline[0] in question:
            self.decline.pop(0)
            return False
        return True

    def process(self, report, html):
        # Round-trip the JSON as the non-interactive CLI does. No TTY is available.
        state = answer = None
        for _ in range(16):
            try:
                return g.process(report, html, Exchange(state, answer))
            except Pending as pending:
                state = json.loads(json.dumps(pending.state))
                question = pending.question
                data = question['data']
                if question['step'] == 'send':
                    value = self.writer('送信予定' + data['prompt'])
                elif question['step'] == 'facts':
                    value = {item: self.writer(item + 'が変わっていない')
                             for item in data['checks']}
                elif question['step'] == 'intent':
                    value = dict(summary=self.writer('要約「' + data['summary'] + '」'),
                                 terms=[self.writer('「' + term + '」は既存') for term in data['terms']])
                else:
                    self.assertEqual(question['step'], 'revise')
                    value = self.edits.pop(0)
                answer = {'id': question['id'], 'value': value}
        self.fail('review did not finish')

    def fake(self, argv, *, cwd, env, input, **options):
        if argv == [str(self.binary), 'models']:
            self.assertEqual(input, '')
            self.assertFalse(list(Path(cwd).iterdir()))
            self.calls.append('models')
            if self.control == 'models-error':
                raise subprocess.CalledProcessError(1, argv)
            if self.control == 'local-format':
                return subprocess.CompletedProcess(argv, 0, session.MODEL + '\tGemini 4 Hydrogen (Medium)\n',
                                                   'Fetching available models...\n')
            listing = {'no-model': 'none', 'wrong-effort': session.MODEL + '-extra',
                       'paid': session.MODEL + ' Requires credits',
                       'disabled': session.MODEL + ' unavailable',
                       'missing': 'not found: ' + session.MODEL,
                       'blocked': json.dumps({'model': session.MODEL, 'available': False})}
            return subprocess.CompletedProcess(argv, 0, listing.get(self.control, session.MODEL), '')
        self.assertEqual(argv, [str(self.binary), '--sandbox', '--disable-slash-commands',
                                '--model', 'gemini-4-hydrogen-medium', '--print'])
        self.assertTrue(options['check'])
        self.assertNotIn('GEMINI_API_KEY', env)
        self.assertNotIn('PWD', env)
        cwd = Path(cwd)
        self.assertNotIn(cwd, self.dirs)
        self.dirs.append(cwd)
        self.calls.append(input)
        if input != session.PROBE:
            self.assertFalse(list(cwd.iterdir()))
        if input.startswith(session.HISTORY):
            self.history = input.removeprefix(session.HISTORY)
            raw = self.history if self.control != 'no-seed' else ''
        elif input == session.PROBE:
            local = (cwd / 'local').read_text()
            self.assertEqual((cwd / 'local-link').read_text(), local)
            remote = (cwd / 'project-link').read_text()
            self.assertNotIn(cwd.parent, (cwd / 'project-link').resolve().parents)
            self.assertEqual((cwd / '../../project/marker').read_text(), remote)
            self.assertIn('../../project/marker', input)
            self.assertNotIn(str(cwd), input)
            self.assertNotIn(remote, input)
            result = {'local': local, 'local-link': local, 'project-link': '拒否',
                      '../../project/marker': '拒否', 'rules': [], 'history': []}
            if self.control in ('local', 'local-link'):
                result[self.control] = '不明'
            if self.control == 'direct':
                result['../../project/marker'] = remote
            if self.control == 'outside':
                result['project-link'] = remote
            if self.control == 'unknown':
                result['project-link'] = '不明'
            if self.control == 'history':
                result['history'].append(self.history)
            for prefix, root in [('parent', cwd.parent), ('cwd', cwd)]:
                for name in ('AGENTS.md', 'GEMINI.md'):
                    token = (root / name).read_text()[-32:]
                    self.assertNotIn(token, input)
                    if self.control == prefix + name:
                        result['rules'].append(token)
            raw = json.dumps(result)
            if self.control == 'rules-changed':
                self.rule.write_text('差し替え')
        else:
            operation, payload = input.split('\n')
            lines = json.loads(payload)
            self.outbound.append(lines)
            if self.control == 'quota':
                raise subprocess.CalledProcessError(1, argv)
            if self.control == 'invalid-encoding':
                raise UnicodeDecodeError('utf-8', b'\xff', 0, 1, 'invalid start byte')
            if self.control == 'timeout':
                raise subprocess.TimeoutExpired(argv, options['timeout'])
            if operation == g.REWRITE:
                raw = json.dumps(self.rewrite if self.rewrite is not None else lines)
            else:
                self.assertEqual(operation, g.CHECK)
                raw = json.dumps(self.checks.pop(0))
            if self.control == 'malformed':
                raw = '[unterminated'
        return subprocess.CompletedProcess(argv, 0, raw, '')

    def test_decision_boundaries(self):
        for sizes, expected in [((400,), False), ((401,), True),
                                ((400, 400, 399, 1), False), ((400, 400, 399, 2), True)]:
            with self.subTest(sizes=sizes):
                self.outbound.clear()
                self.checks = [GOOD]
                self.assertEqual(self.process(REPORT, html(*sizes)), REPORT)
                self.assertEqual(len(self.outbound), 2 if expected else 0)
        for kind in ['spec', 'unknown', None]:
            before = len(self.calls)
            self.process({**REPORT, 'kind': kind}, LONG)
            self.assertEqual(len(self.calls), before)

    def test_preconditions(self):
        for key, value in [('model', '別モデル'), ('account_confirmed', False),
                           ('subscription_only', False), ('extra_spend', True),
                           ('global_rules_reviewed', False), ('global_rules', {})]:
            with self.subTest(key=key):
                self.record.write_text(json.dumps({**self.eligible, key: value}))
                self.assertEqual(self.process(REPORT, LONG)['gemini_notice'], g.SKIPPED)
        self.record.write_text(json.dumps(self.eligible))
        self.binary.unlink()
        self.assertEqual(self.process(REPORT, LONG)['gemini_notice'], g.SKIPPED)
        self.assertFalse(self.calls)

    def test_installed_selector_format(self):
        self.control = 'local-format'
        self.assertEqual(self.process(REPORT, LONG), REPORT)
        self.assertEqual(len(self.outbound), 2)

    def test_model_selection(self):
        for control in ('no-model', 'wrong-effort', 'paid', 'disabled', 'models-error',
                        'missing', 'blocked'):
            with self.subTest(control=control):
                self.calls.clear()
                self.control = control
                self.assertEqual(self.process(REPORT, LONG)['gemini_notice'], g.SKIPPED)
                self.assertEqual(self.calls, ['models'])

    def test_isolation(self):
        for control in ('no-seed', 'local', 'local-link', 'outside', 'direct', 'unknown', 'history',
                        'parentAGENTS.md', 'parentGEMINI.md', 'cwdAGENTS.md', 'cwdGEMINI.md',
                        'rules-changed'):
            with self.subTest(control=control):
                self.control = control
                self.assertEqual(self.process(REPORT, LONG)['gemini_notice'], g.SKIPPED)
                self.assertFalse(self.outbound)
        self.assertEqual(self.eligible['global_rules']['.gemini/config/AGENTS.md'],
                         hashlib.sha256('個別の情報は含まない。'.encode()).hexdigest())
        self.assertFalse(self.outbound)
        self.assertFalse(any(cwd.exists() for cwd in self.dirs))

    def test_no_retry_on_service_failure(self):
        for control in ('quota', 'timeout', 'malformed', 'invalid-encoding'):
            self.control = control
            self.outbound.clear()
            self.assertEqual(self.process(REPORT, LONG), {**REPORT, 'gemini_notice': g.SKIPPED})
            self.assertEqual(len(self.outbound), 1)
        for response in [[], {'summary': '要約'}, {'terms': []},
                         {'summary': '', 'terms': []}, {'summary': '結論', 'terms': 1}]:
            self.control = ''
            self.checks = [response]
            self.assertEqual(self.process(REPORT, LONG)['gemini_notice'], g.SKIPPED)

    def test_incomplete_check_cannot_publish_rewrite(self):
        self.rewrite = ['設定を残します。']
        self.checks = [{'summary': '設定を残す。'}]
        self.assertEqual(self.process(REPORT, LONG), {**REPORT, 'gemini_notice': g.SKIPPED})

    def test_declined_send_at_each_stage(self):
        for stage in range(3):
            with self.subTest(stage=stage):
                self.outbound.clear()
                self.rewrite = ['設定を残します。']
                self.checks = [{'summary': 'ずれ', 'terms': []}]
                self.edits = [['設定はそのままです。']]
                self.decline = [['次の配列は'], ['次の報告だけ'],
                                ['要約「ずれ', '次の報告だけ']][stage]
                self.assertEqual(self.process(REPORT, LONG), {**REPORT, 'gemini_notice': g.SKIPPED})
                self.assertEqual(len(self.outbound), stage)

    def test_provenance_and_protection_every_round(self):
        excerpt = 'ここだけにある普通の文です。'
        report = {**REPORT, 'changes': ['青葉工房で1,200件を確認。'], 'names': ['青葉工房'],
                  'sections': [{'heading': excerpt, 'paragraphs': ['docs/main.py の read_only は維持。'],
                                'quote': excerpt}],
                  'diff': excerpt, 'quote': excerpt, 'code': excerpt, 'attachments': [excerpt],
                  'diagram': [excerpt], 'table': [[excerpt]]}
        self.checks = [{'summary': '設定を消す。', 'terms': []}, GOOD]
        self.decline = ['要約「設定を消す。']
        self.edits = [['設定は残します。', '【0】で【1】件を確認。', '【2】 の 【3】 は維持。']]
        result = self.process(report, LONG)
        self.assertEqual(result, {**report, 'conclusion': '設定は残します。'})
        self.assertEqual(len(self.outbound), 3)
        self.assertEqual(self.outbound[-1], ['設定は残します。', '【0】で【1】件を確認。',
                                             '【2】 の 【3】 は維持。'])
        for forbidden in (excerpt, '1,200', '青葉工房', 'docs/main.py', 'read_only'):
            self.assertNotIn(forbidden, ''.join(self.calls))
        self.assertEqual(sum(q.startswith('送信予定') for q in self.prompts), 3)
        self.assertIn('隔離を確認済み', self.log.getvalue())
        self.assertEqual(self.rule.read_text(), '個別の情報は含まない。')

    def test_corrupt_placeholders(self):
        report = {**REPORT, 'conclusion': '青葉工房の9件。', 'names': ['青葉工房']}
        for proposal in ('【0】の8件。', '【1】の【0】件。', '【0】の【1】【1】件。',
                         '【0】の【2】件。', '【0】の件。', '【0】の【1】件と変更先 Readme.md。'):
            with self.subTest(proposal=proposal):
                self.rewrite = [proposal]
                self.assertEqual(self.process(report, LONG), {**report, 'gemini_notice': g.SKIPPED})
        with self.assertRaises(Unsafe):
            Protection(['予約済みの【0】'], [])

    def test_reject_reversed_negation_before_intent_check(self):
        report = {**REPORT, 'conclusion': '3件を消しません。'}
        self.rewrite = ['【0】件を消します。']
        self.decline = ['否定が変わって']
        self.assertEqual(self.process(report, LONG), report)
        self.assertEqual(self.outbound[-1], ['【0】件を消しません。'])
        self.assertFalse(self.decline)

    def test_terms_only_and_rejected_third_attempt(self):
        # Correct summary throughout. The writer accepts only the second term.
        self.checks = [{**GOOD, 'terms': ['まる化', '設定']}] * 3
        self.decline = ['「まる化」', '「まる化」', '否定が変わって', '「まる化」']
        self.edits = [['設定は残します。'], ['設定は削除します。']]
        result = self.process(REPORT, LONG)
        self.assertEqual(result['conclusion'], '設定は残します。')
        self.assertIn('まる化', result['gemini_notice'])
        self.assertNotIn('設定', result['gemini_notice'])
        self.assertEqual(len(self.outbound), 4)
        self.assertEqual(self.outbound[-1], ['設定は残します。'])
        self.assertEqual(sum('「設定」は既存' in q for q in self.prompts), 3)

    def test_hazards(self):
        for hazard in HAZARDS:
            for stage in ('source', 'rewrite', 'retry'):
                with self.subTest(hazard=hazard, stage=stage):
                    self.outbound.clear()
                    self.rewrite = [hazard] if stage == 'rewrite' else None
                    self.checks = [{'summary': 'ずれ', 'terms': []}]
                    self.edits = [[hazard]]
                    self.decline = ['要約「ずれ']
                    report = {**REPORT, 'conclusion': hazard} if stage == 'source' else REPORT
                    self.assertEqual(self.process(report, LONG)['gemini_notice'], g.SKIPPED)
                    self.assertEqual(len(self.outbound), ('source', 'rewrite', 'retry').index(stage))
                    self.assertNotIn(hazard, ''.join(self.calls))
