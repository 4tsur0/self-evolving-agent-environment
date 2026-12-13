"""Time bound a single CLI invocation and its process group."""
import os
from pathlib import Path
import signal
import subprocess
import sys


def run(command, marker, seconds=600):
    with subprocess.Popen(command, start_new_session=True) as child:
        try:
            return child.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            marker.write_text("timeout\n")
            return 124


if __name__ == "__main__":
    sys.exit(run(sys.argv[2:], Path(sys.argv[1])))
