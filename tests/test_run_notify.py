import fcntl
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'run-notify'
SWEPT = 'wrapper and monitor exited without completion (closed by a later run-notify)'
CLOSE_HINT = '閉じるには次のコマンドを実行してください:\n'


def full_env(env=None):
    e = dict(os.environ)
    e.pop('ORCA_TERMINAL_HANDLE', None)
    e.pop('ORCA_AGENT_SESSION_ID', None)
    for key, value in (env or {}).items():
        if value is None:
            e.pop(key, None)
        else:
            e[key] = value
    return e


def run(*args, env=None, script=SCRIPT):
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True,
                          env=full_env(env), timeout=60)


def is_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def listed_sweeps(state):
    pids = []
    for path in Path(state).glob('sweep-*.pid'):
        digits = path.name[len('sweep-'):-len('.pid')]
        if digits.isdigit():
            pids.append(int(digits))
    return pids


def command_line(pid):
    return subprocess.run(['ps', '-o', 'command=', '-p', str(pid)], capture_output=True, text=True).stdout


def settle(state, timeout=15):
    """Wait for the sweeps listed in this state folder only; stop those that overrun. Returns the stopped PIDs."""
    deadline = time.monotonic() + timeout
    while True:
        running = [pid for pid in listed_sweeps(state) if is_alive(pid)]
        if not running or time.monotonic() >= deadline:
            break
        time.sleep(0.02)
    stopped = []
    for pid in running:
        if '--sweep' in command_line(pid):
            try:
                os.killpg(pid, signal.SIGKILL)  # the sweep leads its own session, with any orca call it runs
                stopped.append(pid)
            except ProcessLookupError:
                pass
    return stopped


def entry_name(run_dir):
    return hashlib.sha256(os.fsencode(os.path.realpath(run_dir))).hexdigest()[:32] + '.json'


class IsolatedState(unittest.TestCase):
    """Each test gets its own state folder, so the real ~/.local/state/run-notify is never used."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.state = self.home / 'state'
        self.states = [self.state]
        self.overrun_expected = False
        patch = mock.patch.dict(os.environ, {'RUN_NOTIFY_STATE_DIR': str(self.state)})
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(self.settle_all)

    def settle_all(self):
        for state in self.states:
            stopped = settle(state)
            if stopped and not self.overrun_expected:
                self.fail(f'sweeps were still running at the end of the test: {stopped}')

    def settle(self, timeout=15):
        stopped = settle(self.state, timeout)
        self.assertEqual(stopped, [], 'a sweep overran')

    def wait_for(self, path, ready=lambda text: True, timeout=5):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if path.exists():
                text = path.read_text()
                if ready(text):
                    return text
            time.sleep(0.02)
        self.fail(f'timed out waiting for {path.name}, files: {sorted(p.name for p in path.parent.iterdir())}')

    def wait_gone(self, pid, timeout=5):
        deadline = time.monotonic() + timeout
        while is_alive(pid):
            if time.monotonic() >= deadline:
                self.fail(f'process {pid} is still running')
            time.sleep(0.02)


class RunNotifyTest(IsolatedState):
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


    def show_env(self, root, fail=''):
        # A fake orca that answers the --show calls and logs every call.
        fake = root / 'orca'
        fake.write_text("""#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
with open(os.environ['ORCA_LOG'], 'a') as f:
    f.write(json.dumps(a) + '\\n')
fail = os.environ.get('FAKE_FAIL', '')
key = ' '.join(a[:2])
if fail and fail in key:
    print(json.dumps({'ok': False, 'error': {'code': 'x'}})); sys.exit(1)
if key == 'orchestration run-current' and os.environ.get('FAKE_NO_RUN'):
    print(json.dumps({'ok': False, 'error': {'code': 'no_run'}})); sys.exit(1)
res = {'orchestration run-current': {'runId': 'run_t'},
       'orchestration run-create': {'runId': 'run_new'},
       'orchestration task-create': {'taskId': 'task_t', 'status': 'ready'},
       'terminal create': {'terminal': {'handle': 'term_view'}}}.get(key, {})
print(json.dumps({'ok': True, 'result': res}))
""")
        fake.chmod(0o755)
        return {'PATH': f"{root}:{os.environ['PATH']}", 'ORCA_LOG': str(root / 'calls'),
                'ORCA_TERMINAL_HANDLE': 'lead', 'RUN_NOTIFY_MONITOR_INTERVAL': '0.05', 'FAKE_FAIL': fail}

    def calls(self, root):
        path = root / 'calls'
        return [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []

    def test_show_creates_dispatched_task_and_closes_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = self.show_env(root)
            d = root / 'run'
            p = run('--detach', '--show', '--title', 'コールドリード', '--dir', str(d), '--', 'sh', '-c', 'exit 3', env=env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(json.loads(p.stdout)['orca']['task'], 'task_t')
            rec = json.loads(self.wait_for(d / 'completion.json', lambda t: 'orca_task' in json.loads(t)))
            self.assertEqual(rec['orca_task'], {'status': 'failed', 'error': None})
            calls = self.calls(root)
            kinds = [' '.join(c[:2]) for c in calls]
            self.assertEqual(kinds[:4], ['orchestration run-current', 'orchestration task-create',
                                         'terminal create', 'orchestration dispatch'])
            create = calls[1]
            self.assertEqual(create[create.index('--task-title') + 1], 'コールドリード')
            term = calls[2]
            self.assertEqual(term[term.index('--title') + 1], 'コールドリード')
            self.assertIn('--view', term[term.index('--command') + 1])
            dispatch = calls[3]
            self.assertEqual(dispatch[dispatch.index('--to') + 1], 'term_view')
            update = [c for c in calls if c[:2] == ['orchestration', 'task-update']]
            self.assertEqual(len(update), 1)
            self.assertEqual(update[0][update[0].index('--status') + 1], 'failed')
            self.assertEqual(update[0][update[0].index('--id') + 1], 'task_t')

    def test_show_failure_does_not_stop_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = self.show_env(root, fail='task-create')
            d = root / 'run'
            p = run('--detach', '--show', '--dir', str(d), '--', 'true', env=env)
            self.assertEqual(p.returncode, 0, p.stderr)
            rec = json.loads(self.wait_for(d / 'completion.json', lambda t: 'notify' in json.loads(t)))
            self.assertTrue(rec['ok'])
            self.assertIsNone(rec.get('orca_task'))
            info = json.loads((d / 'show.json').read_text())
            self.assertIsNone(info['task'])
            self.assertEqual(info['terminal'], 'term_view')
            self.assertFalse(any(c[:2] == ['orchestration', 'task-update'] for c in self.calls(root)))

    def test_view_follows_codex_events_until_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / 'stdout.txt').write_text(
                '{"type":"item.started","item":{"type":"command_execution","command":"ls specs"}}\n'
                '{"type":"item.completed","item":{"type":"agent_message","text":"- id: C1\\n  severity: note"}}\n'
                '{"type":"turn.completed"}\n')
            (d / 'stderr.txt').write_text('')
            (d / 'completion.json').write_text(json.dumps({'ok': True, 'exit_code': 0}))
            p = run('--view', str(d), '--', 'codex')
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn('$ ls specs', p.stdout)
            self.assertIn('💬 - id: C1 severity: note', p.stdout)
            self.assertIn('完了: 終了値 0', p.stdout)

    def test_show_binds_a_run_when_none_is_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = self.show_env(root)
            env.pop('ORCA_TERMINAL_HANDLE')
            env.update(ORCA_AGENT_SESSION_ID='chat-session', FAKE_NO_RUN='1')
            d = root / 'run'
            p = run('--detach', '--show', '--dir', str(d), '--', 'true', env=env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(json.loads(p.stdout)['orca']['run'], 'run_new')
            self.wait_for(d / 'completion.json', lambda t: 'orca_task' in json.loads(t))
            kinds = [' '.join(c[:2]) for c in self.calls(root)]
            self.assertEqual(kinds[:3], ['orchestration run-current', 'orchestration run-create',
                                         'orchestration task-create'])

    def test_view_closes_only_its_own_tab(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = self.show_env(root)
            env['RUN_NOTIFY_VIEW_LINGER'] = '0'
            d = root / 'run'
            d.mkdir()
            (d / 'completion.json').write_text(json.dumps({'ok': True, 'exit_code': 0}))
            (d / 'show.json').write_text(json.dumps({'terminal': 'term_view'}))
            run('--view', str(d), '--', 'codex', env={**env, 'ORCA_TERMINAL_HANDLE': 'other'})
            self.assertEqual(self.calls(root), [])
            run('--view', str(d), '--', 'codex', env={**env, 'ORCA_TERMINAL_HANDLE': 'term_view'})
            self.assertEqual(self.calls(root), [['terminal', 'close', '--terminal', 'term_view', '--json']])

    def test_show_requires_detach(self):
        p = run('--show', '--', 'true')
        self.assertEqual(p.returncode, 2)


FAKE_ORCA = """#!/usr/bin/env python3
import json, os, sys, time
a = sys.argv[1:]
key = ' '.join(a[:2])
with open(os.environ['ORCA_LOG'], 'a') as f:
    f.write(json.dumps({'args': a, 'terminal': os.environ.get('ORCA_TERMINAL_HANDLE')}) + '\\n')
for rule in filter(None, os.environ.get('FAKE_SLEEP', '').split(',')):
    name, seconds = rule.split('=')
    if name in key:
        time.sleep(float(seconds))
for name in filter(None, os.environ.get('FAKE_FAIL', '').split(',')):
    if name in key:
        sys.stderr.write('refused: consumer_fenced (another session holds the Run)\\n')
        print(json.dumps({'ok': False, 'error': {'code': 'consumer_fenced'}}))
        sys.exit(1)
res = {'orchestration run-current': {'runId': 'run_t'},
       'orchestration task-create': {'taskId': 'task_t', 'status': 'ready'},
       'terminal create': {'terminal': {'handle': 'term_view'}}}.get(key, {})
print(json.dumps({'ok': True, 'result': res}))
"""


def find_monitor(wrapper, run_dir):
    """The monitor's PID from ps, without the registry (so this also works on the code before the sweep)."""
    for _ in range(100):
        out = subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True).stdout
        for line in out.splitlines():
            pid, _, cmd = line.strip().partition(' ')
            if f'--monitor {wrapper} ' in cmd and f'--dir {run_dir} ' in cmd:
                return int(pid)
        time.sleep(0.02)
    raise AssertionError(f'no monitor for wrapper {wrapper}')


class SweepTest(IsolatedState):
    """A later run-notify closes detached runs whose wrapper and monitor both died."""

    def setUp(self):
        super().setUp()
        self.root = self.home
        bindir = self.root / 'bin'
        bindir.mkdir()
        fake = bindir / 'orca'
        fake.write_text(FAKE_ORCA)
        fake.chmod(0o755)
        self.base_env = {'PATH': f"{bindir}:{os.environ['PATH']}", 'ORCA_LOG': str(self.root / 'calls'),
                         'RUN_NOTIFY_MONITOR_INTERVAL': '0.05'}
        self.count = 0

    # --- helpers ---------------------------------------------------------------------------

    def env(self, terminal='lead', **extra):
        return {**self.base_env, 'ORCA_TERMINAL_HANDLE': terminal, **extra}

    def fresh(self, name='run'):
        self.count += 1
        return self.root / f'{name}{self.count}'

    def calls(self, since=0):
        path = self.root / 'calls'
        return [json.loads(l) for l in path.read_text().splitlines()][since:] if path.exists() else []

    def sweep_log(self):
        path = self.state / 'sweep.log'
        return path.read_text() if path.exists() else ''

    def entry_path(self, run_dir, state=None):
        return (state or self.state) / 'active' / entry_name(run_dir)

    def entry(self, run_dir, state=None):
        return json.loads(self.entry_path(run_dir, state).read_text())

    def rewrite_entry(self, run_dir, **changes):
        data = {**self.entry(run_dir), **changes}
        tmp = self.root / 'entry.tmp'
        tmp.write_text(json.dumps(data))
        os.replace(tmp, self.entry_path(run_dir))

    def gate(self):
        """A command that runs until its go file appears."""
        self.count += 1
        go = self.root / f'go{self.count}'
        return go, ['sh', '-c', f'while [ ! -e {shlex.quote(str(go))} ]; do sleep 0.02; done']

    def stop_later(self, entry):
        def stop():
            for pid in (entry['monitor_pid'], entry['wrapper_pid']):
                if str(self.root) in command_line(pid):
                    os.kill(pid, signal.SIGKILL)
            out = subprocess.run(['ps', '-axo', 'pgid=,command='], capture_output=True, text=True).stdout
            group = [l for l in out.splitlines() if l.split(None, 1)[0] == str(entry['wrapper_pid'])]
            if any(str(self.root) in l or 'sleep 60' in l for l in group):
                os.killpg(entry['wrapper_pid'], signal.SIGKILL)  # the command left behind
            for pid in (entry['monitor_pid'], entry['wrapper_pid']):
                self.wait_gone(pid)
        self.addCleanup(stop)

    def launch(self, *opts, d=None, env=None, command=None, script=SCRIPT, state=None):
        d = d or self.fresh()
        command = command or ['sh', '-c', 'exec sleep 60']
        p = run('--detach', *opts, '--dir', str(d), '--', *command, env=env or self.env(), script=script)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stderr, '')
        entry = self.entry(d, state)
        self.stop_later(entry)
        return d, entry

    def started(self, d):
        return json.loads(self.wait_for(d / 'running.json', lambda t: json.loads(t).get('command_pid')))

    def kill_run(self, entry):
        # The monitor first: killing the wrapper first lets the live monitor close the run itself.
        for pid in (entry['monitor_pid'], entry['wrapper_pid']):
            os.kill(pid, signal.SIGKILL)
            self.wait_gone(pid)

    def dead_runs(self, n, *opts, env=None, dirs=None):
        runs = [self.launch(*opts, env=env, d=(dirs or {}).get(i)) for i in range(n)]
        records = [self.started(d) for d, _ in runs]
        self.settle()  # the launches' own sweeps are over before anything dies
        for _, entry in runs:
            self.kill_run(entry)
        return [(d, entry, rec) for (d, entry), rec in zip(runs, records)]

    def dead_run(self, *opts, **kw):
        return self.dead_runs(1, *opts, **kw)[0]

    def trigger(self, env=None, script=SCRIPT):
        """A later top-level run (foreground); returns once its sweep is over."""
        p = run('--no-notify', '--dir', str(self.fresh('fg')), '--', 'true', env=env or self.env('other'), script=script)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stderr, '')
        self.settle()
        return p

    def completion(self, d):
        return json.loads((d / 'completion.json').read_text())

    def assert_open(self, d):
        self.assertFalse((d / 'completion.json').exists(), sorted(x.name for x in d.iterdir()))
        self.assertTrue(self.entry_path(d).exists())

    def assert_ends_normally(self, d, go):
        go.touch()
        rec = json.loads(self.wait_for(d / 'completion.json'))
        self.assertTrue(rec['ok'], rec)
        self.assertNotIn('abnormal', rec)
        self.assertNotIn('swept_at', rec)
        deadline = time.monotonic() + 5
        while self.entry_path(d).exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertFalse(self.entry_path(d).exists())

    def of_kind(self, calls, *kind):
        return [c['args'] for c in calls if c['args'][:2] == list(kind)]

    # --- AC2 (and the AC6 reproduction) ---------------------------------------------------

    def closes_after_both_die(self, d, notified):
        wrapper, command = map(int, self.wait_for(d / 'stdout.txt', lambda t: t.endswith('\n')).split())
        self.addCleanup(lambda: 'sleep 60' in command_line(command) and os.kill(command, signal.SIGKILL))
        monitor = find_monitor(wrapper, d)
        self.settle()
        for pid in (monitor, wrapper):  # the monitor first, or it would close the run itself
            os.kill(pid, signal.SIGKILL)
            self.wait_gone(pid)
        before = len(self.calls())
        self.trigger(env=self.env('other'))
        rec = json.loads(self.wait_for(d / 'completion.json', timeout=10))
        self.assertEqual(rec['abnormal'], SWEPT)
        self.assertIn('swept_at', rec)
        self.assertIs(rec['command_alive'], True)
        self.assertEqual((rec['ok'], rec['exit_code']), (False, None))
        self.assertEqual((rec['wrapper_pid'], rec['command_pid']), (wrapper, command))
        self.assertFalse((d / 'running.json').exists())
        self.assertEqual(rec['orca_task'], {'status': 'failed', 'error': None})
        calls = self.calls(before)
        update = self.of_kind(calls, 'orchestration', 'task-update')
        self.assertEqual(len(update), 1, calls)
        self.assertEqual([update[0][update[0].index(k) + 1] for k in ('--id', '--run', '--status')],
                         ['task_t', 'run_t', 'failed'])
        sends = self.of_kind(calls, 'orchestration', 'send')
        if notified:
            self.assertTrue(rec['notify']['sent'], rec['notify'])
            self.assertEqual(len(sends), 1, calls)
            self.assertEqual(sends[0][sends[0].index('--to') + 1], 'lead')
            self.assertEqual(sends[0][sends[0].index('--subject') + 1], '単発実行の異常終了: 後始末の確認')
            self.assertEqual(update, [calls[0]['args']])  # the task first, then the handoff
        else:
            self.assertNotIn('notify', rec)
            self.assertEqual(sends, [])
        # Orca is called as the sweeping session, never as the original launcher.
        self.assertEqual({c['terminal'] for c in calls}, {'other'})
        self.assertFalse(self.entry_path(d).exists())

    def test_later_run_closes_a_run_whose_wrapper_and_monitor_died(self):
        d = self.fresh()
        p = run('--detach', '--show', '--title', '後始末の確認', '--dir', str(d), '--',
                'sh', '-c', 'echo "$PPID $$"; exec sleep 60', env=self.env('lead'))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.closes_after_both_die(d, notified=True)

    def test_later_run_closes_a_dead_no_notify_run_in_the_default_folder(self):
        p = run('--detach', '--show', '--no-notify', '--title', '後始末の確認', '--',
                'sh', '-c', 'echo "$PPID $$"; exec sleep 60', env=self.env('lead', TMPDIR=str(self.root)))
        self.assertEqual(p.returncode, 0, p.stderr)
        d = Path(json.loads(p.stdout)['run_dir'])
        self.assertEqual(d.parent.parent.resolve(), self.root.resolve())
        self.closes_after_both_die(d, notified=False)


if __name__ == '__main__':
    unittest.main()
