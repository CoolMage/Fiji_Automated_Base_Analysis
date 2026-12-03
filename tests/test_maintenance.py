import io
import json
from pathlib import Path
import zipfile

import pytest

from fiji_automated_analysis import maintenance as app


def inventory(files, version):
    return json.dumps({"version": version, "files": {
        name: app.checksum(data) for name, data in files.items()}}).encode()


@pytest.fixture
def portable(tmp_path, monkeypatch):
    old = {"gui.py": b"old gui", "main.py": b"same", "requirements.txt": b"",
           "config.py": b"retired"}
    for name, data in old.items():
        (tmp_path / name).write_bytes(data)
    (tmp_path / app.MANIFEST).write_bytes(inventory(old, app.__version__))
    (tmp_path / "roi.zip").write_bytes(b"my regions")
    new = {**old, "gui.py": b"new gui", "fiji_automated_analysis/new.py": b"new module"}
    del new["config.py"]
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        for name, data in new.items():
            z.writestr("source/" + name, data)
        z.writestr("source/" + app.MANIFEST, inventory(new, "2.0.0"))
    monkeypatch.setattr(app, "urlopen", lambda *a, **k: io.BytesIO(archive.getvalue()))
    return tmp_path


def test_portable_upgrade_and_uninstall(portable, monkeypatch):
    app.maintain("v2.0.0", root=portable)
    assert (portable / "gui.py").read_bytes() == b"new gui"
    assert not (portable / "config.py").exists()
    assert (portable / "fiji_automated_analysis/new.py").exists()
    monkeypatch.setattr(app, "__version__", "2.0.0")
    (portable / "main.py").write_text("local customization")
    assert app.maintain(root=portable) == ["main.py"]
    assert (portable / "roi.zip").exists() and (portable / "main.py").exists()
    assert not (portable / "gui.py").exists()


def test_preserve_local_changes_and_collisions(portable):
    (portable / "gui.py").write_bytes(b"my edits")
    with pytest.raises(ValueError, match="preserve"):
        app.maintain("v2.0.0", root=portable)
    assert (portable / "config.py").read_bytes() == b"retired"


def test_failed_update_restores_files(portable, monkeypatch):
    original_replace = app.os.replace
    def fail(src, dest):
        if src.name == "gui.py" and src.parent.name.startswith(".faba-"):
            raise OSError("file locked")
        return original_replace(src, dest)
    monkeypatch.setattr(app.os, "replace", fail)
    with pytest.raises(OSError):
        app.maintain("v2.0.0", root=portable)
    assert (portable / "gui.py").read_bytes() == b"old gui"
    assert (portable / "config.py").read_bytes() == b"retired"
    assert not (portable / "fiji_automated_analysis/new.py").exists()
    assert json.loads((portable / app.MANIFEST).read_bytes())["version"] == app.__version__


@pytest.mark.parametrize("name", ["../gui.py", "scripts/../data.py", "scripts/CON.py",
                                  "/main.py", "roi.zip", "scripts/test.py:bad"])
def test_invalid_manifest_paths(name):
    assert not app.managed_name(name)


@pytest.mark.parametrize(("tag", "expected"), [("v1.0.9", None), ("v1.1.0", None),
                                               ("v1.10.0", "v1.10.0")])
def test_check_compares_numeric_versions(tag, expected, monkeypatch):
    monkeypatch.setattr(app, "__version__", "1.1.0")
    monkeypatch.setattr(app, "urlopen",
                        lambda *a, **k: io.BytesIO(json.dumps({"tag_name": tag}).encode()))
    assert app.latest_update() == expected
