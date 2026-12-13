"""Prepare fixed inputs and compare the complete file tree after a run."""
import hashlib
import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys

CLICK = "934813e4d421071a1b3db3973c02fe2721359a6e"


def snapshot(root):
    files = {}
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        mode = path.lstat().st_mode
        digest = hashlib.sha256(path.read_bytes()).hexdigest() if stat.S_ISREG(mode) else ""
        files[name] = [mode, digest]
    return files


def prepare(case, out, scratch):
    work = out / "work"
    shutil.copytree(case / "starter", work, dirs_exist_ok=True)
    lines = (case / "task.md").read_text().splitlines(True)
    (work / "task.md").write_text("".join(x for x in lines if not x.startswith("`starter/`")))
    config = json.loads((case / "case.json").read_text())
    if config.get("click"):
        git = ["git", "-C", str(scratch / "click")]
        sources = subprocess.check_output(git + ["ls-tree", "-r", "--name-only", CLICK,
                                                  "src/click", "docs", "LICENSE.txt"], text=True)
        for name in sources.splitlines():
            if name.endswith((".py", ".rst", "LICENSE.txt")) and name != "docs/conf.py":
                target = work / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(subprocess.check_output(git + ["show", f"{CLICK}:{name}"]))
    if config.get("git"):
        subprocess.run(["git", "init", "-q", "--template=", str(work)], check=True)
    (out / "before.json").write_text(json.dumps(snapshot(work), sort_keys=True))


def changes(case, out):
    before = json.loads((out / "before.json").read_text())
    after = snapshot(out / "work")
    allowed = json.loads((case / "case.json").read_text())["outputs"]
    return sorted(k for k in before.keys() | after.keys()
                  if before.get(k) != after.get(k)
                  and (k not in allowed or k not in after or not stat.S_ISREG(after[k][0])))


if __name__ == "__main__":
    action, folder, output, scratch = sys.argv[1:]
    if action == "prepare":
        prepare(Path(folder), Path(output), Path(scratch))
    else:
        print(" ".join(map(ascii, changes(Path(folder), Path(output)))))
