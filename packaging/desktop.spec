import sys
from pathlib import Path
from runpy import run_path
from PyInstaller.utils.hooks import collect_data_files

root = Path(SPECPATH).parent
package = root / "fiji_automated_analysis"
assets = package / "assets"
version = run_path(str(package / "__init__.py"))["__version__"]
a = Analysis([str(root / "packaging" / "desktop.py")], pathex=[str(root)],
             datas=[(str(package / "macros_lib" / "*.ijm"), "fiji_automated_analysis/macros_lib"),
                    (str(assets / "savvykit.png"), "fiji_automated_analysis/assets"),
                    (str(root / "LICENSE"), ".")] + collect_data_files("certifi"))
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="FijiAutomatedBaseAnalysis",
          console=False, upx=False, icon=str(assets / "savvykit.ico") if sys.platform == "win32" else None)
coll = COLLECT(exe, a.binaries, a.datas, name="FijiAutomatedBaseAnalysis", upx=False)
if sys.platform == "darwin":
    app = BUNDLE(coll, name="Fiji Automated Base Analysis.app",
                 icon=str(assets / "savvykit.icns"), bundle_identifier="org.savvykit.faba",
                 info_plist={"CFBundleShortVersionString": version, "CFBundleVersion": version,
                             "NSHighResolutionCapable": True})
