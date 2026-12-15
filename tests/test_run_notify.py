import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'run-notify'


def run(*args, env=None):
    e = dict(os.environ)
    e.pop('ORCA_TERMINAL_HANDLE', None)
    e.pop('ORCA_AGENT_SESSION_ID', None)
    e.update(env or {})
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=e, timeout=60)


class RunNotifyTest(unittest.TestCase):
    def test_foreground_records_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / 'run'
            p = run('--no-notify', '--dir', str(d), '--', 'sh', '-c', 'echo hi; exit 7')
            self.assertEqual(p.returncode, 7)
            rec = json.loads((d / 'completion.json').read_text())
            self.assertEqual((rec['exit_code'], rec['ok']), (7, False))
            self.assertEqual((d / 'stdout.txt').read_text(), 'hi\n')

    def test_detach_writes_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / 'run'
            p = run('--detach', '--no-notify', '--dir', str(d), '--', 'sh', '-c', 'echo hi')
            self.assertEqual(p.returncode, 0, p.stderr)
            done = d / 'completion.json'
            for _ in range(100):
                if done.exists():
                    break
                time.sleep(0.1)
            self.assertTrue(done.exists(), sorted(x.name for x in d.iterdir()))
            rec = json.loads(done.read_text())
            self.assertEqual((rec['exit_code'], rec['ok']), (0, True))

    def test_codex_status_from_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / 'run'
            fake = Path(tmp) / 'codex'
            fake.write_text('#!/bin/sh\necho \'{"type":"turn.failed"}\'\n')
            fake.chmod(0o755)
            run('--no-notify', '--dir', str(d), '--', str(fake))
            rec = json.loads((d / 'completion.json').read_text())
            self.assertEqual(rec['harness_status']['detail'], 'turn.failed')
            self.assertFalse(rec['ok'])

    def test_chat_session_notifies_own_session(self):
        # Orca chat sessions (Codex/Claude in a chat tab) have no terminal handle;
        # the run must wake the chat through its Orca session id.
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / 'run'
            bindir = Path(tmp) / 'bin'
            bindir.mkdir()
            log = Path(tmp) / 'orca-args.txt'
            fake = bindir / 'orca'
            fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "' + str(log) + '"\necho \'{"ok":true}\'\n')
            fake.chmod(0o755)
            env = {'ORCA_AGENT_SESSION_ID': 'sess-123', 'PATH': f"{bindir}:{os.environ['PATH']}"}
            p = run('--dir', str(d), '--', 'sh', '-c', 'true', env=env)
            self.assertEqual(p.returncode, 0, p.stderr)
            rec = json.loads((d / 'completion.json').read_text())
            self.assertTrue(rec['notify']['sent'], rec['notify'])
            args = log.read_text().splitlines()
            self.assertEqual(args[args.index('--to') + 1], 'orca_session_id:sess-123')
            self.assertEqual(args[args.index('--type') + 1], 'handoff')

    def test_no_orca_context_does_not_notify(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / 'run'
            run('--dir', str(d), '--', 'true')
            rec = json.loads((d / 'completion.json').read_text())
            self.assertFalse(rec['notify']['sent'])


if __name__ == '__main__':
    unittest.main()
