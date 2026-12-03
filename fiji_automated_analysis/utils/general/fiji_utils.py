"""Cross-platform utilities for finding Fiji or ImageJ installations."""

import os
import stat
import sys
import platform
import shutil
import fnmatch
from pathlib import Path
from typing import Iterable, Optional, List

from fiji_automated_analysis.config import DEFAULT_FIJI_PATHS


WINDOWS_EXECUTABLE_SUFFIXES = {".exe", ".bat", ".cmd"}
UNIX_SEARCH_MAX_DEPTH = 6


def _macos_fiji_fallback_names() -> List[str]:
    """Return Fiji launcher names in preferred order for modern macOS installs."""

    return [
        "fiji-macos-arm64",
        "fiji-macos-x64",
        "fiji",
        "ImageJ-macosx",
    ]


def _platform_launcher_names(system: str) -> List[str]:
    """Return Fiji launchers first, followed by common ImageJ launchers."""

    if system == "darwin":
        return _macos_fiji_fallback_names() + [
            "ImageJ",
            "JavaApplicationStub",
        ]
    if system == "windows":
        return [
            "fiji-windows-x64.exe",
            "fiji-windows-arm64.exe",
            "fiji-windows-x86.exe",
            "fiji-windows-x32.exe",
            "fiji-win64.exe",
            "fiji-win32.exe",
            "fiji.exe",
            "ImageJ-win64.exe",
            "ImageJ-win32.exe",
            "ImageJ.exe",
            "imagej.exe",
        ]
    return [
        "fiji-linux-x64",
        "fiji-linux-arm64",
        "fiji-linux-x32",
        "fiji-linux64",
        "fiji-linux32",
        "fiji-linux",
        "fiji",
        "ImageJ-linux64",
        "ImageJ-linux32",
        "ImageJ-linux",
        "imagej",
        "ImageJ",
        "imagej1",
    ]


def _platform_launcher_globs(system: str) -> List[str]:
    """Return bounded filename globs for versioned launchers such as AppImages."""

    if system == "windows":
        return []
    if system == "darwin":
        return []
    return [
        "Fiji*.AppImage",
        "fiji*.AppImage",
        "ImageJ*.AppImage",
        "imagej*.AppImage",
        "Fiji*.appimage",
        "fiji*.appimage",
        "ImageJ*.appimage",
        "imagej*.appimage",
    ]


def _launcher_relative_paths(system: str) -> List[Path]:
    """Return launcher locations relative to an installation or parent directory."""

    names = _platform_launcher_names(system)
    relative_paths: list[Path] = [Path(name) for name in names]

    if system == "darwin":
        relative_paths.extend(
            [
                Path("Contents") / "MacOS" / name
                for name in names
            ]
        )
        relative_paths.extend(
            [
                Path("Fiji.app") / "Contents" / "MacOS" / name
                for name in _macos_fiji_fallback_names()
            ]
        )
        relative_paths.extend(
            [
                Path("Fiji.app") / "Fiji.app" / "Contents" / "MacOS" / name
                for name in _macos_fiji_fallback_names()
            ]
        )
        relative_paths.extend(
            [
                Path("ImageJ.app") / "Contents" / "MacOS" / name
                for name in ("ImageJ", "ImageJ-macosx", "JavaApplicationStub")
            ]
        )
    elif system == "windows":
        relative_paths.extend(Path("Fiji.app") / name for name in names)
        relative_paths.extend(Path("Fiji") / name for name in names)
        relative_paths.extend(Path("ImageJ") / name for name in names)
    else:
        relative_paths.extend(Path("Fiji.app") / name for name in names)
        relative_paths.extend(Path("fiji") / name for name in names)
        relative_paths.extend(Path("ImageJ") / name for name in names)
        relative_paths.extend(Path("imagej") / name for name in names)

    unique_paths: list[Path] = []
    seen: set[str] = set()
    for relative_path in relative_paths:
        key = (
            relative_path.as_posix().lower()
            if system == "windows"
            else relative_path.as_posix()
        )
        if key not in seen:
            seen.add(key)
            unique_paths.append(relative_path)
    return unique_paths


def _candidate_priority(path: str, original_index: int) -> tuple[int, int]:
    """Rank Fiji installations before generic Fiji launchers and ImageJ."""

    candidate = Path(path).expanduser()
    try:
        comparison_path = str(candidate.resolve()).lower()
    except OSError:
        comparison_path = str(candidate).lower()

    if platform.system().lower() in {"windows", "linux"}:
        machine = platform.machine().lower()
        launcher = candidate.stem.lower()
        if ((machine in {"amd64", "x86_64"} and launcher.endswith("-arm64")) or
                (machine in {"arm64", "aarch64"} and launcher.endswith("-x64"))):
            return (3, original_index)

    if "fiji" in comparison_path:
        return (0, original_index)

    fiji_launcher_names = {
        "fiji",
        "fiji.exe",
        "fiji-win64.exe",
        "fiji-win32.exe",
        "fiji-linux64",
        "fiji-linux32",
        "fiji-linux",
        "fiji-macos-arm64",
        "fiji-macos-x64",
        "imagej-linux64",
        "imagej-linux32",
        "imagej-linux",
        "imagej-win64.exe",
        "imagej-win32.exe",
    }
    if candidate.name.lower() in fiji_launcher_names:
        return (1, original_index)
    return (2, original_index)


def _path_key(path: str) -> str:
    """Return a stable key for deduplicating candidate paths."""

    candidate = Path(path).expanduser()
    try:
        resolved = str(candidate.resolve())
    except OSError:
        resolved = os.path.abspath(str(candidate))
    if platform.system().lower() == "windows":
        return os.path.normcase(resolved)
    return resolved


def _select_executable_file(paths: Iterable[str]) -> Optional[str]:
    """Choose an executable file candidate while preserving Fiji preference."""

    candidates: list[tuple[tuple[int, int], str]] = []
    seen: set[str] = set()
    for index, raw_path in enumerate(paths):
        if not raw_path:
            continue
        path = str(Path(os.path.expandvars(raw_path)).expanduser())
        if not _looks_executable_file(path):
            continue
        normalized_key = _path_key(path)
        if normalized_key in seen:
            continue
        seen.add(normalized_key)

        candidates.append((_candidate_priority(path, index), path))

    if not candidates:
        return None

    return min(candidates, key=lambda item: item[0])[1]


def _directory_launcher_candidates(directory: Path, system: str) -> List[str]:
    """Return launcher candidates under a known installation or parent directory."""

    candidates: list[str] = [
        str(directory / relative_path)
        for relative_path in _launcher_relative_paths(system)
    ]

    for pattern in _platform_launcher_globs(system):
        try:
            candidates.extend(str(path) for path in directory.glob(pattern))
        except OSError:
            continue

    return candidates


def _resolve_launcher_from_path(raw_path: str) -> Optional[str]:
    """Resolve either an executable path or an installation directory to a launcher."""

    if not raw_path:
        return None

    system = platform.system().lower()
    expanded_path = os.path.expandvars(raw_path.strip().strip('"'))
    path = Path(expanded_path).expanduser()

    if not path.exists() and any(char in path.name for char in "*?[]"):
        parent = path.parent
        try:
            matches = [str(candidate) for candidate in parent.glob(path.name)]
        except OSError:
            matches = []
        return _select_executable_file(matches)

    if path.is_file():
        return str(path) if _looks_executable_file(str(path)) else None

    if not path.is_dir():
        return None

    return _select_executable_file(_directory_launcher_candidates(path, system))


def _select_existing_executable(paths: Iterable[str]) -> Optional[str]:
    """Choose an executable candidate while accepting files or install roots."""

    candidates: list[str] = []
    for raw_path in paths:
        selected = _resolve_launcher_from_path(raw_path)
        if selected:
            candidates.append(selected)

    selected = _select_executable_file(candidates)
    return normalize_fiji_path(selected) if selected else None


def _looks_executable_file(path: str) -> bool:
    """Return whether a path is a launchable executable for the current OS."""

    try:
        info = os.stat(path)
    except OSError:
        return False
    if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
        return False
    if platform.system().lower() == "windows":
        candidate = Path(path)
        # The analysis installer and desktop app also start with "Fiji".
        # Accept only Fiji/ImageJ launcher basenames, including named batch wrappers.
        known = {Path(name).stem.lower() for name in _platform_launcher_names("windows")}
        return candidate.suffix.lower() in WINDOWS_EXECUTABLE_SUFFIXES and candidate.stem.lower() in known
    if Path(path).name == "JavaApplicationStub":
        if not any(parent.name.lower() in {"fiji.app", "imagej.app"} for parent in Path(path).parents):
            return False
    return os.access(path, os.X_OK)


def _find_named_executables(
    roots: List[str],
    names: List[str],
    patterns: Optional[List[str]] = None,
    max_depth: int = UNIX_SEARCH_MAX_DEPTH,
) -> List[str]:
    """Find matching executable files under Unix roots with a bounded walk."""

    existing_roots = [root for root in roots if os.path.isdir(root)]
    if not existing_roots:
        return []

    matches: list[str] = []
    seen: set[str] = set()
    windows = platform.system().lower() == "windows"
    name_set = {name.casefold() if windows else name for name in names}
    glob_patterns = patterns or []
    pruned_dirs = {
        ".cache",
        ".conda",
        ".git",
        ".hg",
        ".npm",
        ".venv",
        "__pycache__",
        "node_modules",
        "site-packages",
    }

    is_junction = getattr(os.path, "isjunction", lambda _: False)

    for raw_root in existing_roots:
        root = Path(raw_root)
        try:
            root = root.resolve()
        except OSError:
            continue

        for current_root, dirs, files in os.walk(root):
            current_path = Path(current_root)
            try:
                depth = len(current_path.relative_to(root).parts)
            except ValueError:
                depth = max_depth

            if depth >= max_depth:
                dirs[:] = []
            else:
                dirs[:] = [
                    name
                    for name in dirs
                    if name not in pruned_dirs and not name.endswith(".egg-info")
                    and not (windows and os.path.islink(current_path / name))
                    and not (windows and is_junction(current_path / name))
                ]

            for filename in files:
                if (filename.casefold() if windows else filename) not in name_set and not any(
                    fnmatch.fnmatchcase(filename, pattern) for pattern in glob_patterns
                ):
                    continue

                candidate = str(current_path / filename)
                key = _path_key(candidate)
                if key in seen or not _looks_executable_file(candidate):
                    continue
                seen.add(key)
                matches.append(candidate)

    return matches


def _dedupe_search_roots(roots: Iterable[str]) -> List[str]:
    """Deduplicate search roots while preserving priority order."""

    deduped: list[str] = []
    seen: set[str] = set()
    for raw_root in roots:
        if not raw_root:
            continue

        root = Path(os.path.expandvars(raw_root)).expanduser()
        try:
            key = str(root.resolve())
        except OSError:
            key = os.path.abspath(str(root))

        if platform.system().lower() == "windows":
            key = os.path.normcase(key)

        if key in seen:
            continue

        seen.add(key)
        deduped.append(str(root))
    return deduped


def _xdg_user_dir(name: str) -> Optional[str]:
    """Return an XDG user directory path such as DOCUMENTS when configured."""

    config_path = Path.home() / ".config" / "user-dirs.dirs"
    try:
        lines = config_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None

    key = f"XDG_{name}_DIR="
    for line in lines:
        stripped = line.strip()
        if not stripped.startswith(key):
            continue

        value = stripped[len(key):].strip().strip('"')
        if not value:
            return None
        return value.replace("$HOME", str(Path.home()))
    return None


def _contextual_search_roots() -> List[str]:
    """Return cwd ancestors so sibling installs near the project are found."""

    try:
        cwd = Path.cwd().resolve()
    except OSError:
        cwd = Path.cwd()

    try:
        home = Path.home().resolve()
    except OSError:
        home = Path.home()

    roots: list[str] = []
    for path in (cwd, *cwd.parents):
        if path == home or path == Path(path.anchor):
            break
        roots.append(str(path))
        if path.parent == path:
            break

    return _dedupe_search_roots(roots)


def _common_user_search_roots() -> List[str]:
    """Return user-space roots shared by macOS and Linux discovery."""

    documents_dir = _xdg_user_dir("DOCUMENTS")
    return _dedupe_search_roots(
        [
            os.path.expanduser("~/Applications"),
            os.path.expanduser("~/Documents"),
            documents_dir or "",
            os.path.expanduser("~/Downloads"),
            os.path.expanduser("~/Desktop"),
            *_contextual_search_roots(),
        ]
    )


def _macos_search_roots() -> List[str]:
    """Return macOS locations that commonly contain Fiji or ImageJ apps."""

    return _dedupe_search_roots(["/Applications", *_common_user_search_roots()])


def _linux_search_roots() -> List[str]:
    """Return bounded Linux roots that commonly contain Fiji/ImageJ installs."""

    return _dedupe_search_roots(
        [
            "/opt",
            "/usr/local",
            "/usr/lib",
            "/usr/bin",
            "/snap/bin",
            "/var/lib/flatpak/exports/bin",
            os.path.expanduser("~/.local/bin"),
            os.path.expanduser("~/.local/share/flatpak/exports/bin"),
            *_common_user_search_roots(),
            os.path.expanduser("~/Fiji.app"),
            os.path.expanduser("~/fiji"),
            os.path.expanduser("~/ImageJ"),
            os.path.expanduser("~/imagej"),
            os.path.expanduser("~/opt"),
            os.path.expanduser("~/apps"),
        ]
    )


def _windows_drive_roots() -> List[Path]:
    """Only probe local fixed drives. Avoid network shares and empty media."""
    if sys.platform != "win32":
        return []
    import ctypes
    api = ctypes.windll.kernel32
    mask = api.GetLogicalDrives()
    drives = [Path(f"{chr(65 + n)}:/") for n in range(26) if mask & (1 << n)]
    return [drive for drive in drives if api.GetDriveTypeW(str(drive)) == 3]


def _windows_registered_launchers() -> List[str]:
    if sys.platform != "win32":
        return []
    import winreg
    paths = []
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            for name in _platform_launcher_names("windows"):
                key = rf"Software\Microsoft\Windows\CurrentVersion\App Paths\{name}"
                try:
                    with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | view) as handle:
                        value = winreg.QueryValueEx(handle, "")[0]
                    if isinstance(value, str):
                        paths.append(value)
                except OSError:
                    continue
    return paths


def _windows_search_roots() -> List[str]:
    home = Path.home()
    roots = [str(home / name) for name in ("Downloads", "Desktop", "Documents")]
    for variable in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        if folder := os.environ.get(variable):
            roots.extend(str(Path(folder) / name) for name in ("Desktop", "Documents", "Downloads"))
    for variable in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "LOCALAPPDATA"):
        if folder := os.environ.get(variable):
            roots.append(folder)
    for drive in _windows_drive_roots():
        for name in ("Tools", "Apps", "Applications", "Programs", "PortableApps", "Software"):
            roots.append(str(drive / name))
        try:
            roots.extend(str(child) for child in drive.iterdir()
                         if child.name.lower().startswith(("fiji", "imagej")) and child.is_dir())
        except OSError:
            continue
    roots.append(str(home))
    return [path for path in _dedupe_search_roots(roots) if os.path.isdir(path)]


def _macos_launcher_arch(path: Path) -> Optional[str]:
    """Infer the launcher architecture from a Fiji executable path."""

    name = path.name.lower()
    full = str(path).lower()
    if "arm64" in name or "aarch64" in full:
        return "arm64"
    if "x64" in name or "x64" in full or "x86_64" in full or "amd64" in full:
        return "x64"
    return None


def _list_macos_bundled_java_homes(fiji_root: Path) -> List[Path]:
    """Return bundled Java homes from a Fiji.app installation."""

    java_root = fiji_root / "java"
    if not java_root.exists():
        return []

    homes: list[Path] = []
    for java_bin in java_root.glob("**/Contents/Home/bin/java"):
        homes.append(java_bin.parent.parent)
    return homes


def _select_macos_launcher_for_root(fiji_root: Path, current_path: Optional[Path] = None) -> Optional[Path]:
    """Pick the Fiji launcher that matches the bundled Java architecture best."""

    launcher_candidates = [
        fiji_root / "Fiji.app" / "Contents" / "MacOS" / "fiji-macos-arm64",
        fiji_root / "Fiji.app" / "Contents" / "MacOS" / "fiji-macos-x64",
        fiji_root / "Contents" / "MacOS" / "ImageJ-macosx",
        fiji_root / "fiji",
    ]
    existing_launchers = [candidate for candidate in launcher_candidates if candidate.is_file() and os.access(candidate, os.X_OK)]
    if not existing_launchers:
        return current_path if current_path and current_path.exists() else None

    java_homes = _list_macos_bundled_java_homes(fiji_root)
    java_arches = {_macos_launcher_arch(home) for home in java_homes}
    java_arches.discard(None)

    preferred_arches: List[str] = []
    if len(java_arches) == 1:
        preferred_arches = [next(iter(java_arches))]
    else:
        machine = platform.machine().lower()
        if machine in {"arm64", "aarch64"}:
            preferred_arches.append("arm64")
        elif machine in {"x86_64", "amd64"}:
            preferred_arches.append("x64")

    def _score(candidate: Path) -> tuple[int, int, int, str]:
        candidate_arch = _macos_launcher_arch(candidate)
        matches_java = 1 if candidate_arch and candidate_arch in java_arches else 0
        matches_machine = 1 if preferred_arches and candidate_arch == preferred_arches[0] else 0
        current_bonus = 1 if current_path and candidate.resolve() == current_path.resolve() else 0
        return (matches_java, matches_machine, current_bonus, str(candidate))

    return sorted(existing_launchers, key=_score, reverse=True)[0]


def normalize_fiji_path(fiji_path: str) -> str:
    """Return the best Fiji launcher path for the current installation layout."""

    if not fiji_path:
        return fiji_path

    launcher = _resolve_launcher_from_path(fiji_path)
    path = Path(launcher or os.path.expandvars(fiji_path)).expanduser()
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path

    if platform.system().lower() != "darwin":
        return str(resolved)

    root = _resolve_fiji_root(str(resolved))
    if root is None:
        return str(resolved)

    selected = _select_macos_launcher_for_root(root, resolved)
    return str(selected or resolved)


def find_fiji_in_folder(folder: str) -> Optional[str]:
    """Look in the selected folder and its unpacked installation subfolders."""
    found = _select_existing_executable([folder])
    if found:
        return found
    system = platform.system().lower()
    candidates = _find_named_executables([folder], _platform_launcher_names(system),
                                         _platform_launcher_globs(system))
    return _select_existing_executable(candidates)


def find_fiji(custom_paths: Optional[List[str]] = None) -> Optional[str]:
    """
    Find Fiji or ImageJ across different platforms, preferring Fiji.

    Args:
        custom_paths: Optional list of custom paths to search

    Returns:
        Path to a Fiji or ImageJ executable if found, otherwise None
    """
    environment_paths = [
        os.environ.get("FIJI_PATH"),
        os.environ.get("IMAGEJ_PATH"),
        os.environ.get("FIJI_EXECUTABLE"),
        os.environ.get("IMAGEJ_EXECUTABLE"),
    ]
    search_paths = environment_paths + (
        custom_paths if custom_paths is not None else DEFAULT_FIJI_PATHS
    )
    selected = _select_existing_executable(search_paths)
    if selected:
        return selected

    system = platform.system().lower()
    launcher_names = _platform_launcher_names(system)

    path_candidates = [
        path
        for name in launcher_names
        if (path := shutil.which(name)) is not None
    ]

    if system == "windows":
        path_candidates.extend(_windows_registered_launchers())
    selected = _select_existing_executable(path_candidates)
    if selected:
        return selected

    if system == "windows":
        roots = _windows_search_roots()
    elif system == "darwin":
        roots = _macos_search_roots()
    else:
        roots = _linux_search_roots()

    selected = _select_existing_executable(roots)
    if selected:
        return selected

    for root in roots:
        found = _find_named_executables([root], launcher_names, _platform_launcher_globs(system))
        selected = _select_existing_executable(found)
        if selected:
            return selected
    return None


def validate_fiji_path(fiji_path: str) -> bool:
    """Validate that the given path points to a usable Fiji or ImageJ executable.

    Validation is intentionally lightweight to avoid spawning a Fiji GUI
    process.  We rely on filesystem checks rather than executing the binary.

    Args:
        fiji_path: Path to a Fiji or ImageJ executable

    Returns:
        True if the path looks like a valid executable, False otherwise
    """

    if not fiji_path:
        return False

    fiji_path = normalize_fiji_path(fiji_path)

    try:
        file_stat = os.stat(fiji_path, follow_symlinks=True)
    except OSError:
        return False

    if not stat.S_ISREG(file_stat.st_mode):
        return False

    if file_stat.st_size <= 0:
        return False

    if not _looks_executable_file(fiji_path):
        return False

    return True


def _resolve_fiji_root(fiji_path: str) -> Optional[Path]:
    """Best-effort resolver for the Fiji installation root directory."""
    if not fiji_path:
        return None

    original_path = Path(os.path.expandvars(fiji_path)).expanduser()
    try:
        original_resolved = original_path.resolve()
    except OSError:
        original_resolved = original_path

    if original_resolved.is_dir() and (
        original_resolved.name.lower() == "fiji.app"
        or (original_resolved / "plugins").exists()
        or (original_resolved / "jars").exists()
    ):
        return original_resolved

    launcher = _resolve_launcher_from_path(fiji_path)
    path = Path(launcher or os.path.expandvars(fiji_path)).expanduser()
    try:
        path = path.resolve()
    except OSError:
        pass
    parts = [part.lower() for part in path.parts]
    if "fiji.app" in parts:
        idx = parts.index("fiji.app")
        return Path(*path.parts[: idx + 1])

    return path.parent if path.is_file() else path


def detect_ffmpeg_plugin(fiji_path: str) -> bool:
    """Check whether the Movie (FFMPEG) plugin is present in the Fiji install."""
    root = _resolve_fiji_root(fiji_path)
    if root is None or not root.exists():
        return False

    plugin_dir = root / "plugins"
    if not plugin_dir.exists():
        return False

    for candidate in (plugin_dir / "ffmpeg", plugin_dir / "FFMPEG"):
        if candidate.is_dir():
            return True

    for pattern in ("ffmpeg*.jar", "*ffmpeg*.jar"):
        if list(plugin_dir.glob(pattern)):
            return True

    jars_dir = root / "jars"
    if jars_dir.exists():
        for pattern in ("ffmpeg*.jar", "*ffmpeg*.jar"):
            if list(jars_dir.glob(pattern)):
                return True

    for binary in ("ffmpeg", "ffmpeg.exe", "ffmpeg64", "ffmpeg64.exe"):
        if (plugin_dir / "ffmpeg" / binary).exists() or (plugin_dir / binary).exists():
            return True

    return False


def find_deconvolutionlab2_plugin(fiji_path: str) -> Optional[str]:
    """Return the installed DeconvolutionLab2 JAR path, if available."""

    root = _resolve_fiji_root(fiji_path)
    if root is None or not root.exists():
        return None

    patterns = (
        "DeconvolutionLab_2*.jar",
        "DeconvolutionLab2*.jar",
        "*deconvolutionlab_2*.jar",
        "*deconvolutionlab2*.jar",
    )
    for directory in (root / "plugins", root / "jars"):
        if not directory.exists():
            continue
        for pattern in patterns:
            matches = sorted(directory.glob(pattern))
            if matches:
                return str(matches[0])
    return None


def detect_deconvolutionlab2_plugin(fiji_path: str) -> bool:
    """Check whether the DeconvolutionLab2 ImageJ plugin is installed."""

    return find_deconvolutionlab2_plugin(fiji_path) is not None


def get_platform_info() -> dict:
    """
    Get platform-specific information for debugging.

    Returns:
        Dictionary with platform information
    """
    return {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python_version": platform.python_version()
    }
