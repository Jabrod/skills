"""Runs the same tests with the fix and without it, for the prove-the-fix skill.

python prove.py --test "npm test -- cart" [--base HEAD] [--tests path/to/new_test.py ...]

It never changes the project's own files. The version without the fix is built in a folder named .prove-fix
inside the project, so that installed packages are still found, and that folder is removed at the end.
Python 3.9 or newer, and git. Nothing to install.
"""
import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

IS_TEST = re.compile(r"(^|/)(tests?|__tests__|specs?|e2e|__snapshots__)/|(^|/)(test_[^/]+|conftest)\.py$|[._-](test|spec)s?\.[a-z]+$|_test\.(go|py|rb)$|Tests?\.(java|kt|cs|swift)$", re.I)
COPY = ".prove-fix"


def stop(message):
    sys.exit("PROBLEM  " + message)


def git(root, *args, raw=False):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if done.returncode:
        stop(done.stderr.decode("utf-8", "replace").strip() or "git failed")
    return done.stdout if raw else done.stdout.decode("utf-8", "replace")


def run(command, folder, extra=None):
    env = {**os.environ, "CI": "1", "PYTHONDONTWRITEBYTECODE": "1", **(extra or {})}
    try:
        done = subprocess.run(command, shell=True, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    except subprocess.TimeoutExpired:
        stop("the tests took more than 10 minutes. Give a command that runs fewer of them.")
    return done.returncode, done.stdout.decode("utf-8", "replace")


def tail(text, lines=18):
    return "\n".join("    " + line for line in text.strip().splitlines()[-lines:])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    options = argparse.ArgumentParser()
    options.add_argument("--test", required=True, help="the command that runs the tests")
    options.add_argument("--base", default="HEAD", help="the version before the fix")
    options.add_argument("--tests", nargs="*", default=[], help="test files, if their names don't show it")
    given = options.parse_args()

    here = Path.cwd().resolve()
    root = Path(git(here, "rev-parse", "--show-toplevel").strip()).resolve()
    git(root, "rev-parse", "--verify", given.base + "^{commit}")
    changed = [name for name in git(root, "diff", "--name-only", "--no-renames", "-z", given.base).split("\0") if name]
    changed += [name for name in git(root, "ls-files", "-o", "--exclude-standard", "-z").split("\0") if name and not name.startswith(COPY + "/")]
    named = {(here / name).resolve().relative_to(root).as_posix() for name in given.tests if root in (here / name).resolve().parents}
    tests = [name for name in changed if name in named or IS_TEST.search(name)]
    code = [name for name in changed if name not in tests]
    if not code:
        stop(f"nothing but tests changed since {given.base}. If the fix is already committed, pass --base with the version before it.")
    if not tests:
        print("NOTE  no test changed with this fix, so the tests that were already there are used.\n")

    print("The fix:   " + ", ".join(code[:12]) + (f" and {len(code) - 12} more" if len(code) > 12 else ""))
    print("The tests: " + (", ".join(tests[:12]) or "unchanged"))

    copy = root / COPY
    if copy.exists():
        stop(f"{copy} already exists. Look inside, and remove it if it was left over.")
    with_fix, first = run(given.test, here)
    try:
        copy.mkdir()
        with tarfile.open(fileobj=io.BytesIO(git(root, "archive", "--format=tar", given.base, raw=True))) as archive:
            try:
                archive.extractall(copy, filter="data")
            except TypeError:
                archive.extractall(copy)
        for name in tests:
            target = copy / name
            if (root / name).is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / name, target)
            elif target.is_file():
                target.unlink()
        paths = os.pathsep.join(str(path) for path in (copy, copy / "src") if path.is_dir())
        inside = copy / here.relative_to(root)
        inside.mkdir(parents=True, exist_ok=True)
        without_fix, second = run(given.test, inside, {"PYTHONPATH": paths + os.pathsep + os.environ.get("PYTHONPATH", "")})
    finally:
        shutil.rmtree(copy, ignore_errors=True)
        if copy.exists():
            print(f"NOTE  {copy} could not be removed. Delete it by hand.")

    print(f"\nWITH THE FIX: {'pass' if with_fix == 0 else 'FAIL'}\n{tail(first, 8 if with_fix == 0 else 18)}")
    print(f"\nWITHOUT THE FIX: {'pass' if without_fix == 0 else 'fail'}\n{tail(second)}")
    if with_fix:
        print("\nNOT FIXED. The tests fail with the fix in place.")
    elif without_fix == 0:
        print("\nNOT PROVEN. The tests pass without the fix too, so they don't check it.")
    else:
        if re.search(r"skipped[= ]*[1-9]|[1-9]\d* skipped", first, re.I):
            print("\nNOTE  some tests were skipped. A skipped test proves nothing.")
        print("\nLOOKS PROVEN. The tests fail without the fix and pass with it.")
        print("Read the failure above: it must be the bug itself, not a missing file, package or setting.")


if __name__ == "__main__":
    main()
