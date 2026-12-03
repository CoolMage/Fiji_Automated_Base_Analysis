import io
import hashlib
import json

import pytest

from fiji_automated_analysis import native_install as native


def test_native_installer_names(monkeypatch):
    monkeypatch.setattr(native.sys, "platform", "win32")
    assert native.asset_name("v1.2.0") == "Fiji-Automated-Base-Analysis-1.2.0-Setup-x64.exe"
    monkeypatch.setattr(native.sys, "platform", "darwin")
    monkeypatch.setattr(native.platform, "machine", lambda: "arm64")
    assert native.asset_name("v1.2.0") == "Fiji-Automated-Base-Analysis-1.2.0-macOS-arm64.dmg"


@pytest.mark.parametrize("valid", [True, False])
def test_native_download_requires_matching_release_digest(tmp_path, monkeypatch, valid):
    monkeypatch.setattr(native.sys, "platform", "win32")
    tag = "v1.2.0"
    name = native.asset_name(tag)
    content = b"installer"
    url = f"https://github.com/{native.REPO}/releases/download/{tag}/{name}"
    digest = hashlib.sha256(content if valid else b"corrupt").hexdigest()
    data = {"tag_name": tag, "draft": False, "prerelease": False,
            "assets": [{"name": name, "browser_download_url": url,
                        "size": len(content), "digest": "sha256:" + digest}]}
    monkeypatch.setattr(native, "open_url", lambda link:
                        io.BytesIO(content if link == url else json.dumps(data).encode()))
    if valid:
        assert native.download(tag, tmp_path).read_bytes() == content
    else:
        with pytest.raises(ValueError, match="verification failed"):
            native.download(tag, tmp_path)
