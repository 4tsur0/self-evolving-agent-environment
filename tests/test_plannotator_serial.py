import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'plannotator-serial'


class PlannotatorSerialTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        bin_dir = self.root / 'bin'
        bin_dir.mkdir()
        # A fake review: records when it was open, then stays open until its release file appears.
        fake = bin_dir / 'plannotator'
        fake.write_text('#!/bin/sh\n'
                        'echo "open $2" >> "$LOG"\n'
                        'while [ ! -f "$RELEASE.$2" ]; do sleep 0.05; done\n'
                        'echo "close $2" >> "$LOG"\n'
                        'echo "{\\"decision\\":\\"approved\\"}"\n')
        fake.chmod(0o755)
        self.log = self.root / 'log'
        self.env = {**os.environ, 'HOME': str(self.root), 'PATH': f"{bin_dir}:{os.environ['PATH']}",
                    'LOG': str(self.log), 'RELEASE': str(self.root / 'release')}

    def start(self, name):
        return subprocess.Popen([sys.executable, str(SCRIPT), 'annotate', name, '--gate'], env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def lines(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def wait_until(self, check):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if check():
                return
            time.sleep(0.05)
        self.fail(f'timed out; log: {self.lines()}')

    def release(self, name):
        (self.root / f'release.{name}').touch()

    def test_second_review_waits_for_the_first(self):
        first = self.start('a.html')
        self.wait_until(lambda: self.lines() == ['open a.html'])
        second = self.start('b.html')
        time.sleep(0.5)
        self.assertEqual(self.lines(), ['open a.html'])  # never two screens at once
        self.release('b.html')  # even if b would be answered first, it must not open early
        self.release('a.html')
        out, _ = first.communicate(timeout=5)
        self.assertEqual(first.returncode, 0)
        self.assertIn('approved', out)
        _, err = second.communicate(timeout=5)
        self.assertEqual(second.returncode, 0)
        self.assertIn('待機中', err)
        self.assertIn('a.html', err)
        self.assertEqual(self.lines(), ['open a.html', 'close a.html', 'open b.html', 'close b.html'])

    def test_lock_is_released_when_the_review_is_killed(self):
        first = self.start('a.html')
        self.wait_until(lambda: self.lines() == ['open a.html'])
        second = self.start('b.html')
        time.sleep(0.3)
        first.kill()
        first.communicate(timeout=5)
        self.wait_until(lambda: 'open b.html' in self.lines())
        self.release('b.html')
        second.communicate(timeout=5)
        self.assertEqual(second.returncode, 0)

    def test_other_commands_do_not_wait(self):
        first = self.start('a.html')
        self.wait_until(lambda: self.lines() == ['open a.html'])
        (self.root / 'r.x').touch()
        other = subprocess.run([sys.executable, str(SCRIPT), 'sessions', 'x'], env={**self.env, 'RELEASE': str(self.root / 'r')},
                               capture_output=True, text=True, timeout=5, input='')
        self.release('a.html')
        first.communicate(timeout=5)
        self.assertNotIn('待機中', other.stderr)


if __name__ == '__main__':
    unittest.main()
