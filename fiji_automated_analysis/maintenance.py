"""Manage the application files of a portable source installation."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from contextlib import contextmanager
from importlib.metadata import distribution, PackageNotFoundError
from pathlib import Path, PureWindowsPath
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from . import __version__

REPOSITORY = "CoolMage/Fiji_Automated_Base_Analysis"
ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "application-files.json"
ROOT_FILES = {
    "Start_GUI_Windows.cmd", "gui.py", "main.py", "config.py", "core_processor.py",
    "run_gui.sh", "run_gui.bat", "run_analysis.sh", "run_analysis.bat",
    "requirements.txt", "setup.py",
}
FOLDERS = {
    "fiji_automated_analysis": {".py", ".ijm", ".md"},
    "utils": {".py"}, "scripts": {".bat", ".sh", ".py"},
}


def version_number(tag):
    if not isinstance(tag, str) or not re.fullmatch(r"v?\d+\.\d+\.\d+", tag):
        raise ValueError(f"Unrecognized release version: {tag}")
    return tuple(map(int, tag.lstrip("v").split(".")))


def latest_update():
    request = Request(f"https://api.github.com/repos/{REPOSITORY}/releases/latest",
                      headers={"User-Agent": "Fiji-Automated-Base-Analysis"})
    try:
        if getattr(sys, "frozen", False):
            from .native_install import open_url
            connection = open_url(request.full_url)
        else:
            connection = urlopen(request, timeout=20)
        with connection as response:
            release = json.load(response)
            tag = release["tag_name"]
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    if version_number(tag) <= version_number(__version__):
        return None
    if getattr(sys, "frozen", False):
        from .native_install import asset_name
        if asset_name(tag) not in [asset["name"] for asset in release.get("assets", [])]:
            raise ValueError("The new release has no installer for this computer yet.")
    return tag


def managed_name(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_./-]+", name):
        return False
    parts = name.split("/")
    if any(not part or part.startswith(".") or part.endswith(".")
           or PureWindowsPath(part).is_reserved() for part in parts):
        return False
    return name == "fiji_automated_analysis/assets/savvykit.png" or name in ROOT_FILES or (
        len(parts) > 1 and Path(name).suffix in FOLDERS.get(parts[0], set())
    )


def checksum(data):
    # All managed files are text. Windows Git checkouts may use CRLF.
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def read_manifest(data, expected):
    record = json.loads(data)
    if version_number(record["version"]) != version_number(expected):
        raise ValueError("The application manifest and version do not match.")
    files = record["files"]
    if not isinstance(files, dict) or not {"gui.py", "main.py", "requirements.txt"} <= files.keys():
        raise ValueError("Incomplete application manifest.")
    if len({name.casefold() for name in files}) != len(files):
        raise ValueError("Conflicting paths in application manifest.")
    for name, digest in files.items():
        if not managed_name(name) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError(f"Invalid application manifest entry: {name}")
    return files


def local_path(root, name):
    path = root / name
    if path.resolve() != path or path.is_symlink():
        raise ValueError(f"Refusing to modify a linked path: {path}")
    if path.exists() and not path.is_file():
        raise ValueError(f"Expected an application file at {path}")
    return path


@contextmanager
def install_lock(root):
    # An OS lock is released even when an instance exits unexpectedly.
    key = hashlib.sha256(os.fsencode(root)).hexdigest()
    with (Path(tempfile.gettempdir()) / f"faba-{key}.lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Another instance is changing this installation.") from exc
        yield


def stage_release(archive, stage, tag):
    with zipfile.ZipFile(archive) as source:
        manifests = [n for n in source.namelist() if n.count("/") == 1 and n.endswith("/" + MANIFEST)]
        if len(manifests) != 1:
            raise ValueError("This release has no unique application manifest.")
        prefix = manifests[0].split("/")[0] + "/"
        raw = source.read(manifests[0])
        files = read_manifest(raw, tag)
        for name, digest in files.items():
            data = source.read(prefix + name)
            if checksum(data) != digest:
                raise ValueError(f"Release checksum mismatch: {name}")
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            if name.endswith(".sh"):
                target.chmod(0o755)
        (stage / MANIFEST).write_bytes(raw)
        return files


def planned_changes(root, old, new, uninstall):
    changed = []
    skipped = []
    for name in sorted(old.keys() | new.keys()):
        path = local_path(root, name)
        current = checksum(path.read_bytes()) if path.exists() else None
        if name in old and not uninstall and current == new.get(name):
            continue
        if current is not None and current != old.get(name):
            if uninstall:
                skipped.append(name)
                continue
            raise ValueError(f"Update stopped to preserve a local file: {path}")
        if current is not None or name in new:
            changed.append(name)
    return changed + [MANIFEST], skipped


def change_files(root, stage, changed, new, uninstall):
    backup = stage / "backup"
    moved = []
    installed = []
    try:
        for name in changed:
            dest = local_path(root, name)
            if dest.exists():
                saved = backup / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                os.replace(dest, saved)
                moved.append(name)
            if not uninstall and (name in new or name == MANIFEST):
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.replace(stage / name, dest)
                installed.append(name)
    except BaseException:
        for name in reversed(installed):
            (root / name).unlink()
        for name in reversed(moved):
            os.replace(backup / name, root / name)
        raise


def packaged_install(root):
    try:
        package = distribution("fiji-automated-analysis")
    except PackageNotFoundError:
        return False
    return (any(str(f).endswith(".dist-info/RECORD") for f in package.files or ())
            and Path(package.locate_file("fiji_automated_analysis")).resolve() ==
            root / "fiji_automated_analysis")


def git_command(root, *args):
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors="replace").strip() or "Git operation failed.")
    return result.stdout


def maintain(tag=None, *, root=ROOT):
    """Apply a complete release or uninstall owned files, preserving user files."""
    root = root.resolve()
    if tag is not None and version_number(tag) <= version_number(__version__):
        raise ValueError("Select a newer release.")
    if getattr(sys, "frozen", False):
        from .native_install import change
        with install_lock(Path(sys.executable).resolve()):
            change(tag)
        return []
    with install_lock(root):
        manifest = local_path(root, MANIFEST)
        url = f"https://codeload.github.com/{REPOSITORY}/zip/refs/tags/{tag}"
        if not manifest.is_file() and packaged_install(root):
            args = (["uninstall", "--yes", "fiji-automated-analysis"] if tag is None
                    else ["install", "--upgrade", url])
            subprocess.run([sys.executable, "-m", "pip", *args], check=True)
            return []
        if not manifest.is_file():
            raise ValueError("Application file manifest missing. Open the GUI from the project folder.")
        old = read_manifest(manifest.read_bytes(), __version__)
        modified = set()
        checkout = (root / ".git").exists()
        if checkout:
            modified = {os.fsdecode(n) for n in
                        git_command(root, "diff", "--name-only", "-z", "HEAD").split(b"\0") if n}
            if tag and modified:
                raise ValueError("Commit or stash local changes before updating this Git checkout.")
        with tempfile.TemporaryDirectory(prefix=".faba-", dir=root) as work:
            stage = Path(work)
            if tag is None:
                owned = {n: h for n, h in old.items() if n not in modified}
                changed, kept = planned_changes(root, owned, {}, True)
                change_files(root, stage, changed, {}, True)
                return sorted(set(kept) | (modified & old.keys()))
            archive = stage / "release.zip"
            with urlopen(url, timeout=60) as response, archive.open("wb") as target:
                shutil.copyfileobj(response, target)
            new = stage_release(archive, stage, tag)
            if checkout:
                git_command(root, "fetch", "--no-tags", f"https://github.com/{REPOSITORY}.git",
                            f"refs/tags/{tag}")
                # git merge also protects untracked files that would be overwritten.
                candidate = git_command(root, "rev-parse", "FETCH_HEAD^{commit}").decode().strip()
                git_command(root, "merge-base", "--is-ancestor", "HEAD", candidate)
                if git_command(root, "show", f"{candidate}:{MANIFEST}") != (stage / MANIFEST).read_bytes():
                    raise ValueError("Release changed during update. Check for updates again.")
            else:
                changed, _ = planned_changes(root, old, new, False)
            if new["requirements.txt"] != old["requirements.txt"]:
                subprocess.run([sys.executable, "-m", "pip", "install", "-r",
                                str(stage / "requirements.txt")], check=True)
            if checkout:
                git_command(root, "merge", "--ff-only", candidate)
            else:
                change_files(root, stage, changed, new, False)
            return []
