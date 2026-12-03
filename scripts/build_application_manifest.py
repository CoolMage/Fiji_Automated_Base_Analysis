"""Refresh the portable installation inventory from Git's release file list."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fiji_automated_analysis import __version__
from fiji_automated_analysis.maintenance import MANIFEST, checksum, managed_name


def build():
    inventory = subprocess.check_output(
        ["git", "-C", str(ROOT), "ls-files", "-z"], encoding="utf-8"
    ).split("\0")
    files = {name: checksum((ROOT / name).read_bytes())
             for name in sorted(inventory) if managed_name(name)}
    contents = json.dumps({"version": __version__, "files": files}, indent=2) + "\n"
    (ROOT / MANIFEST).write_text(contents, encoding="utf-8")


if __name__ == "__main__":
    build()
