"""Maintenance of desktop bundles installed by Inno Setup or from the macOS DMG."""
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
from urllib.request import Request, urlopen

APP = "Fiji Automated Base Analysis"
BUNDLE_ID = "org.savvykit.faba"
WINDOWS_ID = "{B139930C-348D-43B9-B5C8-F3BE845A451A}"
REPO = "CoolMage/Fiji_Automated_Base_Analysis"


def open_url(url):
    import certifi
    return urlopen(Request(url, headers={"User-Agent": "SavvyKit-FABA"}),
                   timeout=45, context=ssl.create_default_context(cafile=certifi.where()))


def asset_name(tag):
    version = tag.removeprefix("v")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Invalid release version.")
    if sys.platform == "win32":
        suffix = "Setup-x64.exe"
    elif sys.platform == "darwin" and platform.machine() in {"arm64", "x86_64"}:
        suffix = f"macOS-{platform.machine()}.dmg"
    else:
        raise RuntimeError("Unsupported desktop platform.")
    return f"Fiji-Automated-Base-Analysis-{version}-{suffix}"


def download(tag, folder):
    name = asset_name(tag)
    with open_url(f"https://api.github.com/repos/{REPO}/releases/tags/{tag}") as response:
        release = json.load(response)
    asset = next((a for a in release["assets"] if a["name"] == name), None)
    if not asset:
        raise ValueError(f"The release has no installer for this computer: {name}")
    url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
    if release["tag_name"] != tag or release["draft"] or release["prerelease"] or asset["browser_download_url"] != url:
        raise ValueError("Unexpected release metadata.")
    expected = asset.get("digest") or ""
    if not re.fullmatch("sha256:[0-9a-f]{64}", expected):
        raise ValueError("The installer has no SHA-256 digest.")
    path = folder / name
    digest = hashlib.sha256()
    with open_url(url) as source, path.open("xb") as dest:
        while chunk := source.read(1024 * 1024):
            dest.write(chunk)
            digest.update(chunk)
    if path.stat().st_size != asset["size"] or f"sha256:{digest.hexdigest()}" != expected:
        raise ValueError("Installer verification failed.")
    return path


def location():
    exe = Path(sys.executable).resolve()
    if sys.platform == "win32":
        return exe.parent
    bundle = exe.parents[2]
    info = plistlib.loads((bundle / "Contents/Info.plist").read_bytes())
    if bundle.suffix != ".app" or info.get("CFBundleIdentifier") != BUNDLE_ID:
        raise ValueError("Unrecognized application bundle.")
    return bundle


def windows_uninstaller(target):
    import winreg
    key = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{WINDOWS_ID}_is1"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0,
                        winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as handle:
        raw = winreg.QueryValueEx(handle, "UninstallString")[0]
    uninstaller = Path(raw.strip('"')).resolve()
    if uninstaller.parent != target or not re.fullmatch(r"unins\d+\.exe", uninstaller.name, re.I):
        raise ValueError("The registered uninstaller belongs to another installation.")
    return uninstaller


def change(tag=None):
    target = location()
    if sys.platform == "win32":
        uninstaller = windows_uninstaller(target)
        if tag is None:
            subprocess.Popen([str(uninstaller)], close_fds=True)
            return
        work = Path(tempfile.mkdtemp(prefix="faba-update-"))
        try:
            installer = download(tag, work)
            subprocess.Popen([str(installer), "/NORESTART", f"/DIR={target}"], close_fds=True)
        except Exception:
            shutil.rmtree(work)
            raise
        return

    if not os.access(target.parent, os.W_OK) or "/AppTranslocation/" in str(target) or os.statvfs(target).f_flag & os.ST_RDONLY:
        raise ValueError("Copy the app to a writable Applications folder and open it there first.")
    if tag is None:
        script = """ObjC.import('Foundation'); function run(args) {
            var url = $.NSURL.fileURLWithPath(args[0]);
            var err = Ref();
            if (!$.NSFileManager.defaultManager.trashItemAtURLResultingItemURLError(url, null, err))
                throw Error(ObjC.unwrap(err[0].localizedDescription));
        }"""
        subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-e", script, str(target)], check=True)
        return
    with tempfile.TemporaryDirectory(prefix="faba-update-") as work:
        folder = Path(work)
        dmg = download(tag, folder)
        mount = folder / "mount"
        mount.mkdir()
        with tempfile.TemporaryDirectory(dir=target.parent, prefix=".faba-") as staging:
            replacement = Path(staging) / "replacement.app"
            subprocess.run(["hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", str(mount), str(dmg)], check=True)
            try:
                subprocess.run(["ditto", str(mount / (APP + ".app")), str(replacement)], check=True)
            finally:
                subprocess.run(["hdiutil", "detach", str(mount)], check=True)
            info = plistlib.loads((replacement / "Contents/Info.plist").read_bytes())
            if (info.get("CFBundleIdentifier") != BUNDLE_ID or
                    info.get("CFBundleShortVersionString") != tag.removeprefix("v")):
                raise ValueError("Unexpected application in update image.")
            subprocess.run(["codesign", "--verify", "--deep", "--strict", str(replacement)], check=True)
            previous = Path(staging) / "previous.app"
            target.rename(previous)
            try:
                replacement.rename(target)
            except OSError:
                previous.rename(target)
                raise
