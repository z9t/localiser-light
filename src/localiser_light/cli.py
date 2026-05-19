from __future__ import annotations

import argparse
import json
import shutil
import sys
from importlib import resources
from pathlib import Path

from .engine import SUPPORTED_REGIONS, analyse, detect_region, regionalise


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Dependency-free AU/US/UK/CA English localiser lite.")
    p.add_argument("text", nargs="*", help="Text to process. If omitted, stdin is read.")
    p.add_argument("--region", default="au", choices=SUPPORTED_REGIONS, help="Target region for rewrite.")
    p.add_argument("--density", default="light", choices=["none", "light"], help="Kept for compatibility; lite is always conservative.")
    p.add_argument("--detect", action="store_true", help="Detect regional textual evidence instead of rewriting.")
    p.add_argument("--regions", default="au,us,uk,ca", help="Comma-separated regions for --detect.")
    p.add_argument("--analyse", "--analyze", action="store_true", help="Show non-baseline terms and detection evidence.")
    p.add_argument("--json", action="store_true", help="Emit JSON.")
    p.add_argument("--output", "-o", help="Write output to file.")

    return p


def build_install_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Install the bundled localiser-light agent skill.")
    p.add_argument("install-skill", nargs="?", help=argparse.SUPPRESS)
    p.add_argument("--all", action="store_true", help="Install to Hermes, Claude, and Codex default skill dirs.")
    p.add_argument("--agents", default="", help="Comma-separated agents: hermes,claude,codex.")
    p.add_argument("--target", action="append", default=[], help="Explicit skill root dir to install into. Can be repeated.")
    p.add_argument("--force", action="store_true", help="Overwrite existing localiser-light skill dirs.")
    return p


def read_text(parts: list[str]) -> str:
    if parts:
        return " ".join(parts)
    return sys.stdin.read()


def emit(payload: str, output: str | None) -> int:
    if output:
        Path(output).write_text(payload, encoding="utf-8")
    else:
        print(payload)
    return 0


def default_skill_roots(agents: list[str]) -> list[Path]:
    home = Path.home()
    roots: list[Path] = []
    for agent in agents:
        if agent == "hermes":
            roots.append(home / ".hermes" / "skills")
        elif agent == "claude":
            roots.append(home / ".claude" / "skills")
        elif agent == "codex":
            roots.append(home / ".codex" / "skills")
        else:
            raise ValueError(f"Unknown agent {agent!r}; expected hermes, claude, codex")
    return roots


def install_skill(args: argparse.Namespace) -> int:
    agents = [a.strip().lower() for a in args.agents.split(",") if a.strip()]
    if args.all:
        agents = ["hermes", "claude", "codex"]
    roots = default_skill_roots(agents) + [Path(t).expanduser() for t in args.target]
    if not roots:
        roots = default_skill_roots(["hermes"])
    skill_text = resources.files("localiser_light").joinpath("SKILL.md").read_text(encoding="utf-8")
    installed: list[str] = []
    for root in roots:
        dest = root / "localiser-light"
        if dest.exists() and args.force:
            shutil.rmtree(dest)
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "SKILL.md").write_text(skill_text, encoding="utf-8")
        installed.append(str(dest))
    print("\n".join(installed))
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "install-skill":
        args = build_install_parser().parse_args(argv)
        return install_skill(args)

    parser = build_parser()
    args = parser.parse_args(argv)

    text = read_text(args.text)
    regions = [r.strip() for r in args.regions.split(",") if r.strip()]
    if args.detect:
        payload = detect_region(text, regions=regions)
        rendered = json.dumps(payload, ensure_ascii=False, indent=2) if args.json else render_detection(payload)
    elif args.analyse:
        payload = analyse(text)
        rendered = json.dumps(payload, ensure_ascii=False, indent=2) if args.json else render_analysis(payload)
    else:
        result = regionalise(text, region=args.region, density=args.density)
        rendered = json.dumps(result.as_dict(), ensure_ascii=False, indent=2) if args.json else result.text
    return emit(rendered, args.output)


def render_detection(payload: dict) -> str:
    lines = [f"confidence: {payload['confidence']}"]
    for cand in payload["candidates"]:
        lines.append(f"{cand['region']}: {cand['score']}")
        for ev in cand["evidence"]:
            lines.append(f"  - {ev['marker']} (+{ev['weight']})")
    return "\n".join(lines)


def render_analysis(payload: dict) -> str:
    lines = ["non-baseline terms:"]
    for item in payload["non_baseline"]:
        lines.append(f"- {item['term']} x{item['count']}")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
