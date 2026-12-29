"""Install Deeptech First Principles, then run its offline examples."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL = "deeptech-first-principles"
GUIDES = ("deep-tech", "pre-seed", "round", "sectors", "check-claim", "trace-provenance", "risk-inversion")
EXAMPLES = (
    ("case.json", "a.json", "b.json", "c.json"),
    ("deep-tech.json", "deep-tech-answer.json"),
    ("pre-seed.json", "pre-seed-answer.json"),
    ("round.json", "round-answer.json"),
)


def install(destination):
    destination = destination.resolve()
    legacy = destination / "second-read"
    if (legacy / "SKILL.md").is_file():
        raise ValueError(f"Move {legacy} outside the skills directory before installing. No files changed.")

    dest = destination / SKILL
    source_dir = ROOT / "skills" / SKILL
    script = Path("scripts/review.py")
    files = {Path(name): source_dir / name for name in ("SKILL.md", "agents/openai.yaml", script)}
    for name in GUIDES:
        guide = Path("references", f"{name}.md")
        files[guide] = source_dir / guide
    files[Path("LICENSE")] = ROOT / "LICENSE"
    for case in EXAMPLES:
        for name in case:
            files[Path("examples", name)] = ROOT / "examples" / name

    # Check every destination before writing. Never replace a local edit.
    pending = {}
    for relative, source in files.items():
        target = dest / relative
        if target.resolve() != target:
            raise ValueError(f"Linked destination, leaving it alone: {target}")
        for parent in relative.parents:
            folder = dest / parent
            if folder.exists() and not folder.is_dir():
                raise ValueError(f"Expected a directory: {folder}")
        data = source.read_bytes()
        if target.exists():
            if not target.is_file() or target.read_bytes() != data:
                raise ValueError(f"Different file already exists: {target}")
        else:
            pending[target] = data
    for target, data in pending.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as out:
            out.write(data)

    print(f"Installed {SKILL} in {destination} ({len(pending)} new files)", flush=True)
    examples = dest / "examples"
    for case in EXAMPLES:
        subprocess.run([sys.executable, "-I", dest / script, *(examples / n for n in case)],
                       check=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="skills directory for your assistant")
    args = parser.parse_args()
    try:
        install(args.destination.expanduser())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")
