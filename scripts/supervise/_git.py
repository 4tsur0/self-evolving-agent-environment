"""Small Git helpers shared by the supervision CLIs."""
import os
import subprocess
import sys


def git(*args, data=None):
    result = subprocess.run(["git", "--literal-pathspecs", *args], input=data,
                            capture_output=True, check=True)
    return result.stdout.decode("utf-8", "surrogateescape")


def enter_repo(path="."):
    os.chdir(path)
    os.chdir(git("rev-parse", "--show-toplevel").removesuffix("\n"))


def commit(rev):
    return git("rev-parse", "--verify", "--end-of-options", rev + "^{commit}").strip()


def run(main):
    try:
        return main()
    except subprocess.CalledProcessError as error:
        print(error.stderr.decode(errors="replace").strip() or str(error), file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
    return 2
