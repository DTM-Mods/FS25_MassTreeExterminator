"""Runs every offline test of Mass Tree Exterminator (Lua 5.1 through python lupa) and the translation check.

Each test is its own script (tests/run_*.py, plus tools/check_l10n.py); a failing check makes that script exit
non-zero. The check messages name the requirement IDs of docs/specs they check. Used by the CI (build.yml
test-command) and by hand.

Usage: python tests/run_all.py
"""
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the repo

TEST_DIR = Path(__file__).resolve().parent
MOD_DIR = TEST_DIR.parent

SCRIPTS = sorted(p for p in TEST_DIR.glob("run_*.py") if p.name != "run_all.py") + [MOD_DIR / "tools" / "check_l10n.py"]


def main():
    failed = []
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for script in SCRIPTS:
        result = subprocess.run([sys.executable, str(script)], cwd=MOD_DIR, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", env=env)
        status = "ok" if result.returncode == 0 else "FAILED"
        print(f"{status:6} {script.relative_to(MOD_DIR).as_posix()}")
        if result.returncode != 0:
            failed.append(script)
            print(result.stdout[-3000:])
            print(result.stderr[-3000:])
    if failed:
        print(f"{len(failed)} of {len(SCRIPTS)} failed")
        return 1
    print(f"all {len(SCRIPTS)} passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
