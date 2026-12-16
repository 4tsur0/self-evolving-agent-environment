"""Opt-in macOS check. Serve synthetic data on loopback, never answer a review."""

import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.request import build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parents[2]
VIEWER = shutil.which("plannotator")
PAYLOAD = '<img src="https://example.invalid/pixel" onerror="unexpected()">'
FAKE = "private@example.invalid"
SECRET = "SYNTHETIC_NEVER_VISIBLE"


def run(folder, kind):
    with socket.socket() as check:
        check.bind(("127.0.0.1", 0))
        port = check.getsockname()[1]
    assert port > 19441
    home = folder / "home"
    home.mkdir()
    project = folder / "project"
    project.mkdir()
    task = project / "specs" / "demo"
    task.mkdir(parents=True)
    (project / ".gitignore").write_text("/specs/*/reports/\n")
    fake_path = folder / "plannotator"
    launch = folder / "launch.json"
    # Pass through to the installed binary. Log the exact arguments, not file contents.
    fake_path.write_text(f"""#!{sys.executable}
import json,os,sys
from pathlib import Path
Path({str(launch)!r}).write_text(json.dumps(dict(pid=os.getpid(), args=sys.argv[1:],
    names=sorted(p.name for p in Path.cwd().iterdir()), remote=os.environ.get('PLANNOTATOR_REMOTE'))))
os.execv({VIEWER!r},[{VIEWER!r},*sys.argv[1:],'--browser','none'])
""")
    fake_path.chmod(0o700)
    env = {**os.environ, "HOME": str(home), "PATH": str(folder) + os.pathsep + os.environ["PATH"],
           "PLANNOTATOR_REMOTE": "0", "PLANNOTATOR_PORT": str(port), "PLANNOTATOR_BROWSER": "none",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "PLANNOTATOR_SHARE_URL": "http://127.0.0.1:9", "PLANNOTATOR_PASTE_URL": "http://127.0.0.1:9",
           "PLANNOTATOR_GUIDE_SHARE_URL": "http://127.0.0.1:9"}

    def git(*args):
        return subprocess.check_output(["git", "-c", "user.name=Trial", "-c",
                                        "user.email=trial@example.invalid", *args],
                                       cwd=project, env=env).decode().strip()

    git("init", "-q", "-b", "main")
    git("add", ".")
    git("commit", "-qm", "start")
    request = dict(kind=kind, signals=["beyond"], conclusion="配送の手順を確認してください。 " + FAKE,
                   title="配送 " + FAKE, quotes=[PAYLOAD], changes=["変更 " + FAKE])
    if kind == "spec":
        (task / "spec.html").write_text("<h2>結論</h2><p>配送時間を選びます。</p>")
        (task / "agreement.md").write_text(FAKE + "\n" + PAYLOAD + "\nAPI_KEY=" + SECRET)
    else:
        request["base"] = git("rev-parse", "HEAD")
        (project / (FAKE + ".txt")).write_text(PAYLOAD + "\nAPI_KEY=" + SECRET)
        git("add", ".")
        git("commit", "-qm", "example")
    data = folder / "request.json"
    data.write_text(json.dumps(request))
    command = [sys.executable, "-I", str(ROOT / "scripts/review_html"), "show", "demo", "--input", data]
    proc = subprocess.Popen(command, env=env, cwd=project, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    server = None
    try:
        for _ in range(120):
            if proc.poll() is not None:
                raise RuntimeError(f"viewer exited {proc.returncode}: {proc.stderr.read()[:200]!r}")
            if launch.exists() and launch.stat().st_size:
                started = json.loads(launch.read_text())
                server = started["pid"]
                assert os.getpgid(server) == proc.pid
                state = subprocess.run(["lsof", "-nP", "-a", "-p", str(server), "-iTCP", "-sTCP:LISTEN"],
                                       capture_output=True, text=True)
                if state.returncode == 0:
                    break
            time.sleep(.1)
        else:
            raise RuntimeError("listener not found")
        lines = state.stdout.splitlines()[1:]
        assert len(lines) == 1 and f"127.0.0.1:{port} (LISTEN)" in lines[0], lines
        assert started["remote"] == "0" and started["args"][0] == "annotate"
        expected = ["agreement.html", "report.html", "spec.html"] if kind == "spec" else ["report.html"]
        assert started["names"] == expected and "review" not in started["args"]
        with build_opener(ProxyHandler({})).open(f"http://127.0.0.1:{port}/api/plan", timeout=4) as response:
            plan = json.load(response)
        visible = json.dumps(plan, ensure_ascii=False)
        assert plan.get("sharingEnabled") is False
        if kind == "spec":
            assert plan["mode"] == "annotate-bundle"
            assert sorted(Path(item["path"]).name for item in plan["bundle"]) == expected
            for item in plan["bundle"]:
                assert item["renderAs"] == "html"
                doc = Path(item["path"])
                assert doc.parent.name.startswith("review-")
                visible += doc.read_text()
        else:
            assert plan["mode"] == "annotate", plan["mode"]
        assert "［伏せ字］" in visible and "&lt;img" in visible and "<img" not in visible
        assert FAKE not in visible and SECRET not in visible
        print(kind, f"127.0.0.1:{port}", expected, "masked and inert", flush=True)
    finally:
        # Never stop a listener by name or port. Only our private process group.
        if proc.poll() is None:
            if server and os.getpgid(server) == proc.pid:
                os.kill(server, signal.SIGTERM)
            else:
                os.killpg(proc.pid, signal.SIGTERM)
        try:
            out, err = proc.communicate(timeout=8)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.communicate()
            raise
    assert proc.returncode == 1 and json.loads(out)["status"] == "未回答", (out, err[:200])
    saved = [p for p in (task / "reports").rglob("*") if p.is_file()]
    assert len(saved) == (3 if kind == "spec" else 2)
    for file in saved:
        content = str(file) + file.read_text()
        assert FAKE not in content and SECRET not in content and "<img" not in content
    print(kind, "private files", len(saved), "no approval", flush=True)


if __name__ == "__main__":
    if VIEWER is None or sys.platform != "darwin":
        raise SystemExit("Requires macOS with Plannotator and lsof.")
    for kind in ("spec", "implementation"):
        with TemporaryDirectory() as tmp:
            run(Path(tmp).resolve(), kind)
