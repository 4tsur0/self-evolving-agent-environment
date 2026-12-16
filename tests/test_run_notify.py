import json
import os
from pathlib import Path
import signal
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
    def detached(self, *command):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        fake = root / 'orca'
        fake.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$ORCA_LOG"\n')
        fake.chmod(0o755)
        env = {'PATH': f"{root}:{os.environ['PATH']}", 'ORCA_LOG': str(root / 'handoffs'),
               'ORCA_TERMINAL_HANDLE': 'test-terminal', 'RUN_NOTIFY_MONITOR_INTERVAL': '0.05'}
        d = root / 'run'
        p = run('--detach', '--dir', str(d), '--', *command, env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        return d

    def wait_for(self, path, ready=lambda text: True):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if path.exists():
                text = path.read_text()
                if ready(text):
                    return text
            time.sleep(0.02)
        self.fail(f'timed out waiting for {path.name}, files: {sorted(p.name for p in path.parent.iterdir())}')

    def sleeping_run(self):
        # Obtain both PIDs independently of running.json, even on pre-monitor versions.
        d = self.detached('sh', '-c', 'echo "$PPID $$"; exec sleep 60')
        pids = self.wait_for(d / 'stdout.txt', lambda text: text.endswith('\n'))
        wrapper, command = map(int, pids.split())
        self.assertEqual(os.getpgid(command), wrapper)
        self.assertNotEqual(wrapper, os.getpgrp())
        return d, wrapper, command

    def completion_with_handoff(self, d, mark):
        text = self.wait_for(d / 'completion.json', lambda text: 'notify' in json.loads(text))
        rec = json.loads(text)
        self.assertTrue(rec['notify']['sent'], rec)
        time.sleep(0.2)  # Allow several monitor polls after the wrapper exits.
        calls = (d.parent / 'handoffs').read_text().splitlines()
        self.assertEqual(len(calls), 1, calls)
        self.assertIn('--to test-terminal --type handoff', calls[0])
        self.assertIn('単発実行の' + mark, calls[0])
        self.assertFalse((d / 'running.json').exists())
        return rec

    def test_detached_group_killed(self):
        d, wrapper, command = self.sleeping_run()
        os.killpg(wrapper, signal.SIGKILL)
        rec = self.completion_with_handoff(d, '異常終了')
        self.assertFalse(rec['ok'])
        self.assertIsNone(rec['exit_code'])
        self.assertIn('wrapper exited without completion', rec['abnormal'])
        self.assertEqual(rec['command_pid'], command)
        self.assertIn('command_alive', rec)

    def test_detached_wrapper_sigterm(self):
        d, wrapper, command = self.sleeping_run()
        running = json.loads(self.wait_for(d / 'running.json', lambda s: json.loads(s).get('command_pid')))
        self.assertEqual((running['wrapper_pid'], running['command_pid']), (wrapper, command))
        os.kill(wrapper, signal.SIGTERM)
        rec = self.completion_with_handoff(d, '異常終了')
        self.assertEqual(rec['signal'], 'SIGTERM')
        self.assertEqual(rec['exit_code'], -signal.SIGTERM)
        self.assertFalse(rec['ok'])
        with self.assertRaises(ProcessLookupError):
            os.kill(command, 0)

    def test_detached_normal_single_handoff(self):
        d = self.detached('sleep', '0.2')
        rec = self.completion_with_handoff(d, '完了')
        self.assertTrue(rec['ok'])
        self.assertEqual(rec['exit_code'], 0)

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
