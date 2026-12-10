"""Resolve android/wheel_packages.txt against upstream pins."""

import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_FILES = (
    "requirements.txt",
    "requirements_all.txt",
    "homeassistant/package_constraints.txt",
)
PIN = re.compile(r"([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?==([^\s;#]+)")


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def upstream_pins() -> dict[str, str]:
    pins: dict[str, str] = {}
    for rel in UPSTREAM_FILES:
        for line in (ROOT / rel).read_text().splitlines():
            if m := PIN.match(line.strip()):
                pins.setdefault(norm(m[1]), m[2])
    return pins


def resolve() -> list[tuple[str, str, bool]]:
    upstream = upstream_pins()
    out = []
    missing = []
    for raw in (Path(__file__).parent / "wheel_packages.txt").read_text().splitlines():
        tokens = raw.split("#")[0].split()
        if not tokens:
            continue
        name, _, pinned = tokens[0].partition("==")
        theirs = upstream.get(norm(name))
        version = pinned or theirs
        if not version:
            missing.append(name)
            continue
        if pinned and theirs and pinned != theirs:
            print(
                f"::warning::{name} pinned to {pinned}, upstream has {theirs}",
                file=sys.stderr,
            )
        out.append((name, version, "optional" in tokens[1:]))
    if missing:
        sys.exit(
            f"::error::No pin for {', '.join(missing)}: add name==version to wheel_packages.txt"
        )
    return out


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    entries = resolve()
    if cmd == "matrix":
        print(json.dumps({"pkg": [f"{n}=={v}" for n, v, _ in entries]}))
    elif cmd == "check" and len(sys.argv) == 3:
        found = [p.name.lower() for p in Path(sys.argv[2]).glob("*android*.whl")]
        absent = [
            (n, opt)
            for n, _, opt in entries
            if not any(f.startswith(norm(n).replace("-", "_") + "-") for f in found)
        ]
        for name, optional in absent:
            level = "warning" if optional else "error"
            print(f"::{level}::No Android wheel for {name}")
        if any(not optional for _, optional in absent):
            sys.exit(1)
    else:
        sys.exit("usage: wheels.py matrix | check <wheel dir>")


if __name__ == "__main__":
    main()
