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


    # --- AC1 ---------------------------------------------------------------------------------

    def test_detached_run_is_listed_privately_and_unlisted_when_it_ends(self):
        real = self.root / 'real'
        real.mkdir()
        alias = self.root / 'alias'
        alias.symlink_to(real)
        go, command = self.gate()
        d = alias / 'run'
        before = time.time()
        d, entry = self.launch('--title', '登録の確認', d=d, command=command)
        live = d / 'live.lock'
        for path, mode in ((self.state, 0o700), (self.state / 'active', 0o700),
                           (self.entry_path(d), 0o600), (live, 0o600), (self.state / 'sweep.log', 0o600)):
            st = os.lstat(path)
            self.assertEqual((stat.S_IMODE(st.st_mode), st.st_uid), (mode, os.getuid()), path)
        self.assertEqual(set(entry), {'run_dir', 'run_id', 'generation', 'title', 'command', 'started_at', 'to',
                                      'no_notify', 'wrapper_pid', 'monitor_pid'})
        self.assertEqual(entry['run_dir'], os.path.realpath(real / 'run'))
        self.assertEqual(self.entry_path(d).name,
                         hashlib.sha256(os.fsencode(entry['run_dir'])).hexdigest()[:32] + '.json')
        self.assertEqual(live.read_text().strip(), entry['generation'])
        self.assertEqual(len(entry['generation']), 32)
        self.assertEqual((entry['run_id'], entry['title'], entry['command'], entry['to'], entry['no_notify']),
                         ('run', '登録の確認', 'sh', 'lead', False))
        self.assertEqual(self.started(d)['wrapper_pid'], entry['wrapper_pid'])
        self.assertIn(f"--monitor {entry['wrapper_pid']} ", command_line(entry['monitor_pid']))
        from datetime import datetime
        self.assertGreaterEqual(datetime.fromisoformat(entry['started_at']).timestamp(), before - 1)
        self.assert_ends_normally(d, go)

    def test_entry_left_by_a_run_that_could_not_unlist_goes_with_the_next_sweep(self):
        go, command = self.gate()
        d, entry = self.launch('--no-notify', command=command)
        self.settle()
        held = os.open(self.state / 'active' / '.lock', os.O_RDWR)
        try:
            fcntl.flock(held, fcntl.LOCK_EX)
            go.touch()
            self.assertTrue(json.loads(self.wait_for(d / 'completion.json'))['ok'])
            # The wrapper and the monitor give up on the busy registry after 2 s and exit.
            self.wait_gone(entry['wrapper_pid'], timeout=10)
            self.wait_gone(entry['monitor_pid'], timeout=10)
            self.assertTrue(self.entry_path(d).exists())
        finally:
            os.close(held)
        self.trigger()
        self.assertFalse(self.entry_path(d).exists())
        self.assertIn(f'the run has completion.json: {os.path.realpath(d)}', self.sweep_log())

    def test_launch_waits_at_most_half_a_second_for_a_busy_registry(self):
        (self.state / 'active').mkdir(parents=True, mode=0o700)
        self.state.chmod(0o700)
        held = os.open(self.state / 'active' / '.lock', os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(held, fcntl.LOCK_EX)
            d = self.fresh()
            start = time.monotonic()
            p = run('--detach', '--no-notify', '--dir', str(d), '--', 'true', env=self.env())
            took = time.monotonic() - start
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertLess(took, 2.0)
            self.assertEqual(len(p.stderr.splitlines()), 1, p.stderr)
            self.assertIn('registry busy', p.stderr)
            self.assertTrue(json.loads(self.wait_for(d / 'completion.json'))['ok'])
            self.assertFalse(self.entry_path(d).exists())
        finally:
            os.close(held)

    def test_state_folder_that_is_not_private_is_left_alone(self):
        target = self.root / 'target'
        target.mkdir(mode=0o700)
        def loose(state):
            state.mkdir(mode=0o700)
            state.chmod(0o755)
        def loose_active(state):
            (state / 'active').mkdir(parents=True, mode=0o700)
            state.chmod(0o700)
            (state / 'active').chmod(0o755)
        def link(state):
            state.symlink_to(target)
        for name, make in (('mode', loose), ('active-mode', loose_active), ('link', link)):
            with self.subTest(name):
                state = self.root / f'state-{name}'
                make(state)
                listing = sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*') if 'state-' in str(p) or 'target' in str(p))
                modes = {p: stat.S_IMODE(os.lstat(p).st_mode) for p in (state, state / 'active') if os.path.lexists(p)}
                env = self.env(RUN_NOTIFY_STATE_DIR=str(state))
                d = self.fresh()
                p = run('--detach', '--no-notify', '--dir', str(d), '--', 'true', env=env)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(len(p.stderr.splitlines()), 1, p.stderr)
                self.assertIn('warning', p.stderr)
                self.assertTrue(json.loads(self.wait_for(d / 'completion.json'))['ok'])
                f = self.fresh('fg')
                p = run('--no-notify', '--dir', str(f), '--', 'true', env=env)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(len(p.stderr.splitlines()), 1, p.stderr)
                self.assertTrue(json.loads((f / 'completion.json').read_text())['ok'])
                time.sleep(0.3)  # time for a sweep, had one been started
                self.assertEqual(sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*') if 'state-' in str(p) or 'target' in str(p)), listing)
                self.assertEqual({p: stat.S_IMODE(os.lstat(p).st_mode) for p in modes}, modes)

    def test_default_state_folders(self):
        xdg = self.root / 'xdg'
        home = self.root / 'home'
        cases = (({'XDG_STATE_HOME': str(xdg)}, xdg / 'run-notify'),
                 ({'XDG_STATE_HOME': None, 'HOME': str(home)}, home / '.local' / 'state' / 'run-notify'))
        for extra, state in cases:
            with self.subTest(state=str(state)):
                self.states.append(state)
                go, command = self.gate()
                env = self.env(RUN_NOTIFY_STATE_DIR=None, **extra)
                d = self.fresh()
                p = run('--detach', '--no-notify', '--dir', str(d), '--', *command, env=env)
                self.assertEqual(p.returncode, 0, p.stderr)
                entry = self.entry(d, state)
                self.stop_later(entry)
                self.assertEqual(stat.S_IMODE(os.lstat(state).st_mode), 0o700)
                go.touch()
                self.wait_for(d / 'completion.json')
                self.wait_gone(entry['wrapper_pid'])
                self.assertFalse(self.entry_path(d, state).exists())
        self.assertFalse((self.state).exists())

    def test_sweep_log_is_rotated_above_one_mebibyte(self):
        (self.state / 'active').mkdir(parents=True, mode=0o700)
        self.state.chmod(0o700)
        log = self.state / 'sweep.log'
        old = b'x' * (1 << 20) + b'\n'
        log.write_bytes(old)
        log.chmod(0o600)
        self.trigger()
        self.assertEqual((self.state / 'sweep.log.1').read_bytes(), old)
        self.assertLess(log.stat().st_size, 4096)
        self.assertEqual(stat.S_IMODE(log.stat().st_mode), 0o600)

    # --- AC3 ---------------------------------------------------------------------------------

    def test_sweep_keeps_runs_while_the_wrapper_or_the_monitor_lives(self):
        go, command = self.gate()
        a, ea = self.launch('--no-notify', command=command)  # wrapper lives
        b, eb = self.launch('--no-notify', env=self.env(RUN_NOTIFY_MONITOR_INTERVAL='60'))  # monitor lives
        self.started(a)
        self.started(b)
        self.settle()
        os.kill(ea['monitor_pid'], signal.SIGKILL)
        os.kill(eb['wrapper_pid'], signal.SIGKILL)
        self.wait_gone(ea['monitor_pid'])
        self.wait_gone(eb['wrapper_pid'])
        self.trigger()
        self.assert_open(a)
        self.assert_open(b)
        os.kill(eb['monitor_pid'], signal.SIGKILL)
        self.wait_gone(eb['monitor_pid'])
        self.trigger()
        self.assertEqual(self.completion(b)['abnormal'], SWEPT)
        self.assert_open(a)
        self.assert_ends_normally(a, go)

    def test_sweep_keeps_runs_it_cannot_judge(self):
        (a, _, _), (b, _, _) = self.dead_runs(2, '--no-notify')
        (a / 'live.lock').unlink()
        (b / 'live.lock').chmod(0)
        self.addCleanup((b / 'live.lock').chmod, 0o600)
        self.trigger()
        self.assert_open(a)
        self.assert_open(b)
        self.assertEqual(self.sweep_log().count('cannot open live.lock'), 2, self.sweep_log())

    def test_sweep_only_unlists_a_run_that_has_completion_json(self):
        d, entry, _ = self.dead_run('--show', '--title', 'T')
        done = d / 'completion.json'
        done.write_text('{"ok": true, "exit_code": 0}\n')
        before_stat, before = os.stat(done), len(self.calls())
        self.trigger()
        self.assertFalse(self.entry_path(d).exists())
        self.assertEqual(done.read_text(), '{"ok": true, "exit_code": 0}\n')
        self.assertEqual(os.stat(done).st_mtime_ns, before_stat.st_mtime_ns)
        self.assertTrue((d / 'running.json').exists())
        self.assertEqual(self.calls(before), [])

    def test_sweep_spares_a_new_run_in_a_reused_folder(self):
        d, old, rec = self.dead_run('--no-notify')
        stale = self.entry_path(d).read_bytes()
        os.kill(rec['command_pid'], signal.SIGKILL)
        shutil.rmtree(d)
        go, command = self.gate()
        d, new = self.launch('--no-notify', d=d, command=command)
        self.started(d)
        self.settle()
        self.assertNotEqual(new['generation'], old['generation'])
        self.entry_path(d).write_bytes(stale)  # the registry still lists the earlier run
        self.trigger()
        self.assertFalse((d / 'completion.json').exists())
        self.assertFalse(self.entry_path(d).exists())
        self.assertIn('the run folder now belongs to a newer run', self.sweep_log())
        go.touch()
        rec = json.loads(self.wait_for(d / 'completion.json'))
        self.assertTrue(rec['ok'])
        self.assertNotIn('swept_at', rec)

    def test_sweep_spares_a_folder_recreated_after_it_opened_live_lock(self):
        d, old, rec = self.dead_run('--no-notify')
        os.kill(rec['command_pid'], signal.SIGKILL)
        hook = self.root / 'hook'
        hook.mkdir()
        (hook / 'opened.wait').touch()
        run('--no-notify', '--dir', str(self.fresh('fg')), '--', 'true',
            env=self.env('other', RUN_NOTIFY_TEST_HOOK=str(hook)))
        self.wait_for(hook / 'opened.reached')
        # While the sweep holds the old live.lock open, the folder is replaced by a new live run.
        shutil.rmtree(d)
        go, command = self.gate()
        d, new = self.launch('--no-notify', d=d, command=command)
        self.started(d)
        (hook / 'opened.go').touch()
        self.settle()
        self.assertFalse((d / 'completion.json').exists())
        self.assertTrue((d / 'running.json').exists())
        self.assertEqual(self.entry(d)['generation'], new['generation'])
        self.assertIn('live.lock was replaced while checking', self.sweep_log())
        self.assert_ends_normally(d, go)

    def test_simultaneous_sweeps_close_a_run_once(self):
        d, _, _ = self.dead_run('--show', '--title', 'T')
        before = len(self.calls())
        env = full_env(self.env('other'))
        sweeps = [subprocess.Popen([sys.executable, str(SCRIPT), '--sweep'], env=env,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for _ in range(4)]
        for p in sweeps:
            self.assertEqual(p.wait(timeout=30), 0)
        self.assertEqual(self.completion(d)['abnormal'], SWEPT)
        calls = self.calls(before)
        self.assertEqual(len(self.of_kind(calls, 'orchestration', 'task-update')), 1, calls)
        self.assertEqual(len(self.of_kind(calls, 'orchestration', 'send')), 1, calls)
        self.assertFalse(self.entry_path(d).exists())

    def test_sweep_waits_for_a_sweep_that_is_closing_and_recovers_when_it_was_killed(self):
        d, _, _ = self.dead_run('--show', '--title', 'T')
        before = len(self.calls())
        hook = self.root / 'hook'
        hook.mkdir()
        (hook / 'locked.wait').touch()
        first = subprocess.Popen([sys.executable, str(SCRIPT), '--sweep'], start_new_session=True,
                                 env=full_env(self.env('other', RUN_NOTIFY_TEST_HOOK=str(hook))),
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: first.poll() is None and first.kill())
        self.wait_for(hook / 'locked.reached')
        # Another sweep while the first holds live.lock exclusively leaves the run alone.
        second = subprocess.Popen([sys.executable, str(SCRIPT), '--sweep'], env=full_env(self.env('other')),
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertEqual(second.wait(timeout=30), 0)
        self.assert_open(d)
        # The first sweep dies half way, leaving its pid file and a half-written temp record.
        first.kill()
        first.wait()
        self.assertTrue((self.state / f'sweep-{first.pid}.pid').exists())
        (d / 'completion.tmp').write_text('{"partial": ')
        self.trigger()
        rec = self.completion(d)
        self.assertEqual(rec['abnormal'], SWEPT)
        self.assertFalse((d / 'completion.tmp').exists())
        self.assertFalse((self.state / f'sweep-{first.pid}.pid').exists())
        calls = self.calls(before)
        self.assertEqual(len(self.of_kind(calls, 'orchestration', 'task-update')), 1, calls)
        self.assertEqual(len(self.of_kind(calls, 'orchestration', 'send')), 1, calls)

    def test_sweep_right_after_the_monitor_closed_the_run_changes_nothing(self):
        d, entry = self.launch('--title', 'T', env=self.env('lead', FAKE_SLEEP='send=1'))
        self.started(d)
        self.settle()
        os.kill(entry['wrapper_pid'], signal.SIGKILL)
        # The monitor writes completion.json, then spends 1 s on its handoff while sweeps run.
        first = self.wait_for(d / 'completion.json')
        for _ in range(3):
            self.trigger()
        self.wait_gone(entry['monitor_pid'], timeout=10)
        self.trigger()
        rec = self.completion(d)
        self.assertEqual(rec['abnormal'], 'wrapper exited without completion (killed?)')
        self.assertNotIn('swept_at', rec)
        self.assertTrue(rec['notify']['sent'])
        self.assertEqual(json.loads(first)['started_at'], rec['started_at'])
        self.assertEqual(len(self.of_kind(self.calls(), 'orchestration', 'send')), 1)
        self.assertFalse(self.entry_path(d).exists())

    def test_run_inside_a_detached_run_sweeps_but_spares_its_parent(self):
        start = self.root / 'start'
        go = self.root / 'go-parent'
        inner = self.fresh('inner')
        script = (f'while [ ! -e {shlex.quote(str(start))} ]; do sleep 0.02; done; '
                  f'"$0" {shlex.quote(str(SCRIPT))} --no-notify --dir {shlex.quote(str(inner))} -- true; '
                  f'while [ ! -e {shlex.quote(str(go))} ]; do sleep 0.02; done')
        parent, _ = self.launch('--no-notify', command=['sh', '-c', script, sys.executable])
        self.started(parent)
        dead, _, _ = self.dead_run('--no-notify')
        start.touch()  # the parent's command now runs run-notify, whose sweep is the only one after the deaths
        self.wait_for(inner / 'completion.json')
        self.wait_for(dead / 'completion.json', timeout=10)
        self.settle()
        self.assertEqual(self.completion(dead)['abnormal'], SWEPT)
        self.assert_open(parent)
        self.assert_ends_normally(parent, go)

    def test_live_runs_from_another_copy_or_link_or_time_zone_are_spared(self):
        copy = self.root / 'copy' / 'run-notify'
        copy.parent.mkdir()
        shutil.copy2(SCRIPT, copy)
        link = self.root / 'link-run-notify'
        link.symlink_to(SCRIPT)
        go, command = self.gate()
        a, _ = self.launch('--no-notify', command=command, script=copy, env=self.env(TZ='UTC'))
        b, _ = self.launch('--no-notify', command=command, script=link, env=self.env(TZ='America/Los_Angeles'))
        self.started(a)
        self.started(b)
        dead, _, _ = self.dead_run('--no-notify', env=self.env(TZ='UTC'))
        self.trigger(env=self.env('other', TZ='Asia/Tokyo'))
        self.trigger(env=self.env('other', TZ='Pacific/Kiritimati'), script=copy)
        self.assertEqual(self.completion(dead)['abnormal'], SWEPT)
        self.assert_open(a)
        self.assert_open(b)
        self.assert_ends_normally(a, go)
        self.assert_ends_normally(b, go)

    def test_pids_in_the_entry_do_not_decide(self):
        go, command = self.gate()
        live, _ = self.launch('--no-notify', command=command)
        self.started(live)
        dead, _, _ = self.dead_run('--no-notify')
        gone = subprocess.Popen(['true'])
        gone.wait()
        self.rewrite_entry(dead, wrapper_pid=os.getpid(), monitor_pid=os.getpid())  # live, unrelated
        self.rewrite_entry(live, wrapper_pid=gone.pid, monitor_pid=gone.pid)        # gone
        self.trigger()
        self.assertEqual(self.completion(dead)['abnormal'], SWEPT)
        self.assert_open(live)
        self.assert_ends_normally(live, go)

    # --- AC4 ---------------------------------------------------------------------------------

    def test_refused_task_update_reaches_the_original_launcher_with_a_runnable_command(self):
        odd = self.root / "run dir 'quoted' 日本語"
        d, _, _ = self.dead_run('--show', '--title', 'T', dirs={0: odd})
        before = len(self.calls())
        self.trigger(env=self.env('other', FAKE_FAIL='task-update'))
        rec = self.completion(d)
        task = rec['orca_task']
        self.assertEqual((task['status'], task['task'], task['run']), ('failed', 'task_t', 'run_t'))
        self.assertIn('consumer_fenced', task['error'])
        self.assertTrue(rec['notify']['sent'])
        calls = self.calls(before)
        self.assertEqual([c['args'][:2] for c in calls],
                         [['orchestration', 'task-update'], ['orchestration', 'send']])
        self.assertEqual({c['terminal'] for c in calls}, {'other'})
        self.assertFalse(any(a in c['args'] for c in calls for a in ('--from', 'run-use', '--terminal')))
        send = calls[1]['args']
        self.assertEqual(send[send.index('--to') + 1], 'lead')
        body = send[send.index('--body') + 1]
        for text in ('task_t', 'run_t', 'consumer_fenced', f'{os.path.realpath(d)}/completion.json'):
            self.assertIn(text, body)
        expected = ['orca', 'orchestration', 'task-update', '--id', 'task_t', '--run', 'run_t', '--status', 'failed',
                    '--result', f'異常終了（{SWEPT}）。記録: {os.path.realpath(d)}/completion.json']
        self.assertEqual(shlex.split(body.split(CLOSE_HINT, 1)[1]), expected)
        self.assertEqual(shlex.split(task['command']), expected)
        update = calls[0]['args']
        self.assertEqual(update[:-1], expected[1:])  # the command repeats the update that was refused

    def test_failed_handoff_is_recorded_and_the_close_command_logged(self):
        d, _, _ = self.dead_run('--show', '--title', 'T')
        self.trigger(env=self.env('other', FAKE_FAIL='task-update,send'))
        rec = self.completion(d)
        self.assertEqual((rec['notify']['sent'], rec['notify']['exit_code']), (False, 1))
        self.assertIn('consumer_fenced', rec['notify']['error'])
        self.assertIn(rec['orca_task']['command'], self.sweep_log())

    def test_no_notify_run_with_a_refused_task_update_logs_the_close_command(self):
        d, _, _ = self.dead_run('--show', '--no-notify', '--title', 'T')
        before = len(self.calls())
        self.trigger(env=self.env('other', FAKE_FAIL='task-update'))
        rec = self.completion(d)
        self.assertNotIn('notify', rec)
        self.assertEqual(self.of_kind(self.calls(before), 'orchestration', 'send'), [])
        self.assertIn(f"to close it run: {rec['orca_task']['command']}", self.sweep_log())

    def test_stalled_orca_in_a_sweep_delays_no_run(self):
        self.overrun_expected = True
        d, _, _ = self.dead_run('--show', '--title', 'T')
        before = len(self.calls())
        env = self.env('other', FAKE_SLEEP='task-update=60')
        def timed(*args):
            start = time.monotonic()
            p = run(*args, env=env)
            self.assertEqual(p.returncode, 0, p.stderr)
            return time.monotonic() - start
        took = [timed('--no-notify', '--dir', str(self.fresh('fg')), '--', 'true')]
        deadline = time.monotonic() + 10
        while not self.of_kind(self.calls(before), 'orchestration', 'task-update'):
            self.assertLess(time.monotonic(), deadline, 'the sweep never called orca')
            time.sleep(0.05)
        # The sweep is now stuck in Orca; new runs neither wait for it nor for each other's sweeps.
        later = self.fresh()
        took.append(timed('--detach', '--no-notify', '--dir', str(later), '--', 'true'))
        took.append(timed('--no-notify', '--dir', str(self.fresh('fg')), '--', 'true'))
        self.assertLess(max(took), 2.0, took)
        self.assertTrue(json.loads(self.wait_for(later / 'completion.json'))['ok'])
        # The record was closed before Orca was asked; only the Orca result is still pending.
        pending = self.completion(d)
        self.assertEqual(pending['abnormal'], SWEPT)
        self.assertNotIn('orca_task', pending)
        # Orca's usual 30 s limit ends the call; the record keeps the error and the handoff the command.
        rec = json.loads(self.wait_for(d / 'completion.json', lambda t: 'notify' in json.loads(t), timeout=45))
        self.assertIn('timed out', rec['orca_task']['error'])
        send = self.of_kind(self.calls(before), 'orchestration', 'send')[0]
        self.assertIn(rec['orca_task']['command'], send[send.index('--body') + 1])

    # --- AC5 ---------------------------------------------------------------------------------

    def test_sweep_cleans_only_the_registry_and_never_follows_links(self):
        (closable, _, _), (linked, linked_entry, _), (lock_linked, ll_entry, _), (gone, _, gone_rec) = \
            self.dead_runs(4, '--no-notify')
        active = self.state / 'active'
        outside = self.root / 'outside'
        outside.mkdir()
        secret = outside / 'secret.json'
        secret.write_text('{"keep": true}\n')
        def put(name, data):
            (active / name).write_bytes(data)
            (active / name).chmod(0o600)
        # a broken entry, and one whose name does not match its run folder
        put('0' * 32 + '.json', b'{not json')
        put('1' * 32 + '.json', json.dumps({'run_dir': str(closable), 'generation': 'x'}).encode())
        # an entry that is a link to a file outside the registry
        (active / ('2' * 32 + '.json')).symlink_to(secret)
        # a run listed through a link to its folder (its own entry removed)
        self.entry_path(linked).unlink()
        alias = self.root / 'alias-of-run'
        alias.symlink_to(linked)
        put(hashlib.sha256(os.fsencode(str(alias))).hexdigest()[:32] + '.json',
            json.dumps({**linked_entry, 'run_dir': str(alias)}).encode())
        # a run whose live.lock is a link to an outside file with the right mark
        outside_lock = outside / 'lock'
        outside_lock.write_text(ll_entry['generation'] + '\n')
        (lock_linked / 'live.lock').unlink()
        (lock_linked / 'live.lock').symlink_to(outside_lock)
        # a run whose folder is gone
        os.kill(gone_rec['command_pid'], signal.SIGKILL)
        shutil.rmtree(gone)
        # files that are not entries, temp files old and new, a pid file of a sweep that died
        put('notes.txt', b'keep')
        put(entry_name(closable) + '.bak', b'keep')
        put('.old.tmp', b'{}')
        os.utime(active / '.old.tmp', (time.time() - 7200,) * 2)
        put('.new.tmp', b'{}')
        dead_pid = subprocess.Popen(['true'])
        dead_pid.wait()
        (self.state / f'sweep-{dead_pid.pid}.pid').write_text(f'{dead_pid.pid}\n')
        outside_before = {p: (p.read_bytes(), os.lstat(p).st_mtime_ns) for p in (secret, outside_lock)}
        linked_before = sorted(p.name for p in linked.iterdir())
        self.trigger()
        self.assertEqual(self.completion(closable)['abnormal'], SWEPT)
        self.assertEqual(sorted(p.name for p in active.iterdir()),
                         sorted(['.lock', '.new.tmp', 'notes.txt', entry_name(closable) + '.bak']))
        self.assertEqual({p: (p.read_bytes(), os.lstat(p).st_mtime_ns) for p in outside_before}, outside_before)
        self.assertEqual(sorted(p.name for p in linked.iterdir()), linked_before)
        self.assertFalse((lock_linked / 'completion.json').exists())
        self.assertFalse(gone.exists())
        self.assertFalse((self.state / f'sweep-{dead_pid.pid}.pid').exists())
        log = self.sweep_log()
        for why in ('broken entry', 'the entry is not a regular file', 'the run folder is a link or not a folder',
                    'live.lock is a link', 'the run folder is gone', 'removed left-over temp file .old.tmp'):
            self.assertIn(why, log)

if __name__ == '__main__':
    unittest.main()
