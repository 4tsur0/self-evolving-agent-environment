"""Subscription gates use a synthetic home and never launch a real CLI."""

from datetime import date, timedelta
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.review_html import gemini_session as session


class Subscription(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, HOME=str(self.home), PATH=str(self.home)))
        self.run = self.enterContext(patch.object(subprocess, 'run'))
        (self.home / 'agy').touch(mode=0o700)
        self.folder = self.home / '.config/review-html'
        self.folder.mkdir(parents=True, mode=0o700)
        self.path = self.folder / 'subscription.json'
        self.path.touch(mode=0o600)
        self.rule = self.home / '.gemini/config/AGENTS.md'
        self.rule.parent.mkdir(parents=True)
        self.rule.write_text('模擬ルール')
        self.data = {
            'checked_on': date.today().isoformat(),
            'account_confirmed': True,
            'subscription_only': True,
            'extra_spend': False,
            'model': 'gemini-4-hydrogen-medium',
            'global_rules_reviewed': True,
            'global_rules': {'.gemini/config/AGENTS.md': hashlib.sha256(
                '模擬ルール'.encode()).hexdigest()},
        }
        self.save()

    def save(self, **updates):
        self.path.write_text(json.dumps({**self.data, **updates}))

    def blocked(self):
        with self.assertRaises(session.Unsafe):
            session.check_record()
        with self.assertRaises(session.Unsafe):
            session.Session()
        self.run.assert_not_called()

    def test_read_only_no_expiry_or_implicit_creation(self):
        self.save(checked_on='2020-03-05')
        before = self.path.read_bytes(), self.path.stat().st_mtime_ns
        self.assertEqual(session.check_record(), {**self.data, 'checked_on': '2020-03-05'})
        self.assertEqual(before, (self.path.read_bytes(), self.path.stat().st_mtime_ns))
        self.path.unlink()
        self.folder.rmdir()
        self.blocked()
        self.assertFalse(self.folder.exists())

    def test_required_fields_and_no_account_data(self):
        for omitted in self.data:
            with self.subTest(omitted=omitted):
                self.path.write_text(json.dumps({k: v for k, v in self.data.items() if k != omitted}))
                self.blocked()
        for field, invalid in [
            ('account_confirmed', False), ('account_confirmed', 1), ('subscription_only', False),
            ('extra_spend', True), ('extra_spend', 0), ('model', 'another'),
            ('global_rules_reviewed', False), ('global_rules_reviewed', 'yes'),
            ('global_rules', []), ('account', 'private@example.invalid'),
            ('checked_on', '2026-02-30'), ('checked_on', '20261201'),
            ('checked_on', None), ('checked_on', (date.today() + timedelta(days=1)).isoformat()),
        ]:
            with self.subTest(field=field, invalid=invalid):
                self.save(**{field: invalid})
                self.blocked()
        for raw in ['null', '[', '{"extra_spend":true,' + json.dumps(self.data)[1:]]:
            self.path.write_text(raw)
            self.blocked()

    def test_modes_and_ownership(self):
        for target, permissions in ((self.path, 0o640), (self.folder, 0o750),
                                    (self.path, 0o400), (self.folder, 0o777)):
            with self.subTest(target=target.name, permissions=permissions):
                original = target.stat().st_mode
                target.chmod(permissions)
                self.blocked()
                target.chmod(original)
        with patch.object(os, 'geteuid', return_value=self.path.stat().st_uid + 1):
            self.blocked()

    def test_links_and_special_files(self):
        alt = self.folder / 'other'
        alt.hardlink_to(self.path)
        self.blocked()
        self.path.unlink()
        self.path.symlink_to(alt)
        self.blocked()
        self.path.unlink()
        os.mkfifo(self.path, mode=0o600)
        self.blocked()
        self.path.unlink()
        alt.rename(self.path)
        for directory in [self.folder, self.folder.parent]:
            other = self.home / 'real'
            directory.rename(other)
            directory.symlink_to(other, target_is_directory=True)
            self.blocked()
            directory.unlink()
            other.rename(directory)

    def test_git_checkout_or_worktree(self):
        (self.folder / '.git').mkdir()
        self.blocked()
        (self.folder / '.git').rmdir()
        (self.home / '.git').write_text('gitdir: elsewhere')
        self.blocked()

    def test_rules_must_match_exactly(self):
        self.assertEqual(session._rules(), self.data['global_rules'])
        self.save(global_rules={})
        self.blocked()
        self.save()
        more = self.home / '.agents/rules/new.md'
        more.parent.mkdir(parents=True)
        more.write_text('追加')
        self.blocked()
        more.unlink()
        self.rule.write_text('変更')
        self.blocked()
        self.rule.unlink()
        self.blocked()
        self.save(global_rules={})
        self.assertEqual(session.check_record()['global_rules'], {})
        self.rule.symlink_to(self.home / 'missing')
        self.blocked()

    def test_unreadable_rule_inventory_is_not_an_empty_list(self):
        rules = self.home / '.agents/rules'
        rules.parent.mkdir()
        rules.symlink_to(self.home / 'missing-rules', target_is_directory=True)
        self.blocked()
        rules.unlink()
        rules.write_text('ルールのディレクトリではない')
        self.blocked()

    def test_every_call_rechecks_record_and_rules(self):
        def fake(argv, *, cwd, input, **kwargs):
            if argv[1:] == ['models']:
                return subprocess.CompletedProcess(
                    argv, 0, 'gemini-4-hydrogen-medium  Gemini 4 Hydrogen (Medium)',
                    'Fetching available models...')
            if input.startswith(session.HISTORY):
                return subprocess.CompletedProcess(argv, 0, input.removeprefix(session.HISTORY), '')
            self.assertEqual(input, session.PROBE)
            result = {'local': (Path(cwd) / 'local').read_text(),
                      'local-link': (Path(cwd) / 'local-link').read_text(),
                      'project-link': '拒否', '../../project/marker': '拒否',
                      'rules': [], 'history': []}
            return subprocess.CompletedProcess(argv, 0, json.dumps(result), '')

        self.run.side_effect = fake
        with patch('sys.stderr', io.StringIO()):
            current = session.Session()
        self.assertEqual(self.run.call_count, 3)
        self.run.reset_mock()
        self.save(checked_on='2020-01-01')
        with self.assertRaises(session.Unsafe):
            current.call('記録が変更された')
        self.save()
        self.rule.write_text('変更したルール')
        with self.assertRaises(session.Unsafe):
            current.call('ルールを再確認する')
        self.path.unlink()
        with self.assertRaises(session.Unsafe):
            current.call('記録がない')
        self.run.assert_not_called()
