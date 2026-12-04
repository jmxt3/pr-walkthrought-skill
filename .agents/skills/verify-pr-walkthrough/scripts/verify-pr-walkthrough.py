#!/usr/bin/env python3
"""Run unit tests, formal beat invariants, and the skill validator for PR Demo Walkthrough.

  python3 .agents/skills/verify-pr-walkthrough/scripts/verify-pr-walkthrough.py [--help]
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.dont_write_bytecode = True

CHECKS = (
    ("unit-tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]),
    ("formal-invariants", [sys.executable, ".agents/skills/verify-beats-formal/scripts/verify-beats-invariants.py"]),
    ("skill-validator", [sys.executable, "tools/validate.py"]),
)


def main():
    ap = argparse.ArgumentParser(description="Run PR Demo Walkthrough unit tests, formal invariants, and validator.")
    ap.parse_args()
    for name, cmd in CHECKS:
        proc = subprocess.run(cmd, cwd=ROOT)
        if proc.returncode != 0:
            print(f"FAIL {name} (exit {proc.returncode})", file=sys.stderr)
            sys.exit(proc.returncode)
        print(f"PASS {name}")


if __name__ == "__main__":
    main()
