#!/usr/bin/env python3
"""One-shot installer for localiser-light.

Usage:
  python3 -c "$(curl -fsSL https://raw.githubusercontent.com/z9t/localiser-light/main/install.py)"
  python3 -c "$(curl -fsSL https://raw.githubusercontent.com/z9t/localiser-light/main/install.py)" -- --agents hermes,claude,codex
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

REPO = "git+https://github.com/z9t/localiser-light.git"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Install localiser-light package and agent skill.")
    p.add_argument("--agents", default="hermes,claude,codex", help="Comma-separated agents for skill install.")
    p.add_argument("--no-skill", action="store_true", help="Only install the Python package/CLI.")
    p.add_argument("--user", action="store_true", default=True, help="Use pip --user install. Default: true.")
    args = p.parse_args(argv)

    pip_cmd = [sys.executable, "-m", "pip", "install", "--upgrade"]
    if args.user:
        pip_cmd.append("--user")
    pip_cmd.append(REPO)
    subprocess.check_call(pip_cmd)

    if not args.no_skill:
        cmd = [sys.executable, "-m", "localiser_light.cli", "install-skill", "--agents", args.agents, "--force"]
        subprocess.check_call(cmd)

    print("localiser-light installed")
    print("try: localiser-light --region au 'The sidewalk color was weird.'")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
