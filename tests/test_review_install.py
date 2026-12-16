"""Execute just the documented setup and rollback inside a disposable HOME."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("review-html", "run-diff-report", "gemini-rewrite-ja", "gemini-intent-check")


class Install(unittest.TestCase):
    def test_system_python_outside_mise_project(self):
        # Agent shells on macOS may resolve python3 to Apple's Python 3.9.
        python = "/usr/bin/python3" if sys.platform == "darwin" else sys.executable
        with tempfile.TemporaryDirectory() as project:
            request = Path(project) / "input.json"
            request.write_text('{"kind":"implementation","signals":["requested"]}')
            run = subprocess.run([python, "-I", str(ROOT / "scripts/review_html"),
                                  "show", "sample", "--input", request],
                                 cwd=project, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn('"shown": false', run.stdout)

    def test_install_and_restore(self):
        doc = (ROOT / "docs/05-TOOLS-AND-MODELS.md").read_text()
        section = doc.split('<a id="review-install"></a>')[1].split('<a id="gemini-confirmation"></a>')[0]
        install, rollback = re.findall(r"```sh\n(.*?)\n```", section, re.S)
        home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        repo = home / "AI/self-evolving-agent-environment"
        repo.mkdir(parents=True)
        env = {"HOME": str(home), "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1"}
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, env=env, check=True)
        for path in ["config/global/instructions.md", *("skills/" + n + "/SKILL.md" for n in NAMES)]:
            (repo / path).parent.mkdir(parents=True)
            shutil.copyfile(ROOT / path, repo / path)
        subprocess.run(["git", "add", "."], cwd=repo, env=env, check=True)
        subprocess.run(["git", "-c", "user.name=Trial", "-c", "user.email=a@example.invalid",
                        "commit", "-qm", "synthetic"], cwd=repo, env=env, check=True)
        prior = home / ".claude/skills/review-html"
        prior.mkdir(parents=True)
        (prior / "prior").write_text("previous")
        existing = home / ".claude/CLAUDE.md"
        existing.write_text("Keep me\n<!-- review-html:start -->\nold\n<!-- review-html:end -->\nEnd\n")
        saved = existing.read_bytes()
        old_link = home / ".agents/skills/run-diff-report"
        old_link.parent.mkdir(parents=True)
        old_link.symlink_to("../missing")
        backup = subprocess.check_output(["/bin/sh", "-c", install], env=env, cwd=home, text=True).strip()
        self.assertEqual(Path(backup).parent, home)
        for owner in (".agents", ".claude"):
            for name in NAMES:
                leaf = home / owner / "skills" / name
                self.assertTrue(leaf.is_symlink())
                self.assertEqual(leaf.resolve(strict=True), repo / "skills" / name)
        other = home / ".codex/AGENTS.md"
        for file in (existing, other):
            self.assertEqual(file.read_text().count("<!-- review-html:start -->"), 1)
            self.assertIn("承認の決まりは変えない", file.read_text())
        self.assertIn("Keep me\nEnd\n", existing.read_text())
        self.assertFalse((home / ".gemini").exists())
        subprocess.run(["/bin/sh", "-c", rollback], env={**env, "backup": backup},
                       cwd=home, check=True)
        self.assertEqual(existing.read_bytes(), saved)
        self.assertFalse(other.exists())
        self.assertEqual((prior / "prior").read_text(), "previous")
        self.assertEqual(os.readlink(old_link), "../missing")
        self.assertEqual(sorted((home / ".agents/skills").iterdir()), [old_link])
        self.assertEqual(sorted((home / ".claude/skills").iterdir()), [prior])
