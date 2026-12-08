# Fiji Automated Base Analysis

Batch automation for Fiji/ImageJ microscopy workflows. The program scans a
folder tree, selects images by filename keywords, optionally loads matching ROI
files, runs a complete Fiji macro or a bundled macro, and can export processed
images plus measurement summaries.

Fiji is preferred over plain ImageJ because the bundled workflows often rely on
Bio-Formats and Fiji plugins.

## Download version 1.1.3

| Platform | Installer |
| --- | --- |
| Windows x64 | [Download the Windows installer (.exe)](https://github.com/CoolMage/Fiji_Automated_Base_Analysis/releases/download/v1.1.3/Fiji-Automated-Base-Analysis-1.1.3-Setup-x64.exe) |
| macOS on Apple Silicon | [Download the macOS disk image (.dmg)](https://github.com/CoolMage/Fiji_Automated_Base_Analysis/releases/download/v1.1.3/Fiji-Automated-Base-Analysis-1.1.3-macOS-arm64.dmg) |

The installers include Python and Tk. Install [Fiji](https://fiji.sc/) separately.

For a single multichannel TIFF projection per input, select **Macro configuration →
Use bundled library macro → save_mip → Save**. The program creates the **MIP** output folder automatically. For **Fiji / ImageJ executable**, choose
the launcher inside your extracted Fiji installation, such as `fiji-windows-x64.exe`
or `ImageJ-win64.exe`. **Detect Fiji** checks common locations and offers a folder
search for portable installations. The desktop app remembers a working launcher
and validates it on the next start.

## Features

- GUI and command-line interfaces.
- Keyword-based batch selection with optional secondary filename filters.
- ROI lookup from common `.roi` and `.zip` naming patterns.
- Custom Fiji macro code, `.ijm` macro files, or bundled library macros.
- Processed image exports and per-image or combined CSV measurements.
- Optional calibrated 3D deconvolution with DeconvolutionLab2.

## Requirements

- Python 3.10 or newer.
- A local Fiji or ImageJ installation. Use Fiji unless you have a specific
  reason to use ImageJ.
- Tkinter for the GUI. It is included with most Windows/macOS Python installs;
  on Linux it may need a separate package such as `python3-tk`.
- Optional: DeconvolutionLab2 installed into Fiji when using 3D deconvolution.

## Installation

Download or copy this repository to the target computer, then open a terminal
inside the project folder. If you use Git:

```bash
git clone https://github.com/CoolMage/Fiji_Automated_Base_Analysis.git
cd Fiji_Automated_Base_Analysis
```

Install Fiji from the official [Fiji website](https://fiji.sc/) and open it
once so it can finish its first-run setup and plugin updates. If the program
cannot find Fiji automatically, pass the executable path with `--fiji-path`.

### Desktop installers

The Windows x64 setup wizard installs the GUI for the current user, adds a
Start menu shortcut, and offers a desktop shortcut. On macOS, open the DMG
for your processor and drag **Fiji Automated Base Analysis** to **Applications**.
Both desktop installers include Python, Tk, and the universal macro library.
Install Fiji separately and select it in **Required setup** on the first run.

The **Settings** window manages the installed desktop application. Windows
uses its registered Inno Setup uninstaller. On macOS, uninstall moves the
app to the Trash. The update checker selects the release installer for the
running platform and verifies its SHA-256 digest before installation.

To build a desktop installer, use Python 3.12 with Tk on the target OS and
run the following commands in the repository root:

```sh
python -m pip install "pyinstaller>=6.12,<7" certifi
python -m PyInstaller --noconfirm packaging/desktop.spec
```

On macOS, run `bash packaging/macos/make_dmg.sh`. On Windows with Inno
Setup 6 installed, pass the package version as `/DAppVersion` to ISCC
when compiling `packaging/windows/FijiAutomatedBaseAnalysis.iss`. Output
is written to `release/`. The Desktop installers workflow also builds both
packages and exercises installation and removal on a clean Windows runner.
Attach its installer artifacts to the corresponding GitHub release to make
them available in Settings.

### Running from source

### Windows

1. Install Python 3.10+ and enable "Add python.exe to PATH" during setup.
2. Install or unzip Fiji, for example under `C:\Program Files\Fiji` or
   `C:\Fiji.app`.
3. Double-click this file in Explorer:

```text
Start_GUI_Windows.cmd
```

On first launch it creates `.venv`, installs `requirements.txt`, and starts the
GUI. If something fails, the console window stays open so you can read the
error.

Manual setup is also possible:

```powershell
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python gui.py
```

You can also start it from PowerShell or Command Prompt:

```powershell
.\run_gui.bat
```

Do not run `.cmd` or `.bat` launchers with Python. If you see
`SyntaxError: invalid syntax` near `@echo off`, the file was opened by Python
instead of `cmd.exe`; double-click `Start_GUI_Windows.cmd`, use
`.\run_gui.bat` from a terminal, or run `python gui.py` directly.

Validate Fiji manually if auto-detection fails:

```powershell
python main.py --validate --fiji-path "C:\Fiji.app\ImageJ-win64.exe"
```

### macOS

1. Install Python 3.10+.
2. Copy `Fiji.app` to `/Applications`, `~/Applications`, `~/Documents`, or a
   parent/sibling folder near this project.
3. Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
chmod +x run_gui.sh run_analysis.sh
```

Start the GUI:

```bash
./run_gui.sh
```

Validate Fiji manually if needed:

```bash
python main.py --validate --fiji-path /Applications/Fiji.app/Contents/MacOS/ImageJ-macosx
```

For newer Fiji builds, the application also detects `fiji-macos-arm64` and
`fiji-macos-x64` launchers.

### Linux

1. Install Python 3.10+, venv, and Tkinter. On Debian/Ubuntu:

```bash
sudo apt install python3 python3-venv python3-tk
```

2. Install Fiji under a location such as `/opt/Fiji.app`, `/opt/fiji`,
   `~/Fiji.app`, `~/Documents/Fiji.app`, `~/Downloads/Fiji.app`, or a
   parent/sibling folder near this project.
3. Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
chmod +x run_gui.sh run_analysis.sh
```

Start the GUI:

```bash
./run_gui.sh
```

Validate Fiji manually if needed:

```bash
python main.py --validate --fiji-path ~/Fiji.app/ImageJ-linux64
```

You can also pass the Fiji installation directory itself:

```bash
python main.py --validate --fiji-path ~/Fiji.app
```

Automatic detection also checks parent directories of the project folder, so a
layout such as `~/Documents/Fiji.app` and
`~/Documents/Git_rep/Fiji_Automated_Base_Analysis` is supported.

On Linux, directory selection uses `zenity` or `kdialog` when available and
falls back to Tk's built-in file picker.

## Application settings

Open **Settings** in the main window to see the installed version. **Check for
updates** checks the latest stable GitHub release. When a newer version is
available, choose **Install update** and reopen the program when prompted.
Source ZIP installations update in place. Git checkouts use a fast-forward
merge and require local edits to be committed or stashed. A package installed
with pip is managed through its Python interpreter.

**Uninstall application** asks for confirmation and removes application files.
In a source installation, locally edited files are kept. Fiji, Python, the
virtual environment, images, ROIs, and analysis results remain on disk.

For maintainers, set the package version in `fiji_automated_analysis/__init__.py`,
stage the intended release files, run `python scripts/build_application_manifest.py`,
and include `application-files.json` in the tagged commit before publishing a
GitHub release named, for example, `v1.2.0`.

## Universal macros

Select **Choose macro → Use bundled library macro → save_mip** to export a Z projection.
Set `saveChannelsSeparately = false;` for one multichannel TIFF (default) or
`saveChannelsSeparately = true;` for individual `_C1.tif`, `_C2.tif`, …
files. Both modes use the same Z interval and preserve time points and pixel type. Edit the setting near the top of the macro before choosing **Save**.

| Macro header | Z slices included in each MIP |
| --- | --- |
| `// @faba z-depth = off` | All slices in each input. |
| `// @faba z-depth = auto` | As many as the shortest stack among the matched inputs. |
| `// @faba z-depth = 3` | Exactly three. The batch stops before writing projections if any input is shorter. |

For a common depth, the runner reads the Z size of the first Bio-Formats
series in every matched file. The macro measures each plane's raw mean
intensity across the full field and averages over time within each channel.
With `balanceChannels = true`, each varying channel's Z profile is scaled
to 0–1 before adding the profiles. Constant channels contribute zero.
Set it to `false` to use raw intensity units. The macro repeatedly removes
the weaker of the two remaining end slices. When the ends tie, it trims the
side with fewer removals, starting at the first slice on an exact tie.
The retained interval is contiguous and shared by every channel and frame.
**Image → Show Info** in the TIFF records its one-based source Z range.

Use `measure_z_intensity_profile` to export mean, minimum and maximum
intensity by channel, Z and time for inspection. Use
`export_selected_channel_stack` to save a single channel with its Z and
time dimensions intact. Set `sourceChannel` in the header to its one-based index.

Use `measure_full_image_per_channel`
for whole-field measurements or `measure_rois_per_channel` for one row per
channel and ROI. Supply a matching `.roi` file for a single region or a
matching ROI-set `.zip` for several. The corresponding projection workflows
are `measure_mip_full_image_per_channel` and `measure_mip_rois_per_channel`.
The library also includes configurable thresholding, particle analysis and 3D
mask measurements. Run `python main.py --list-macros` for the complete list.

The 14 retired presets, including LFB and Iba1/CD206/CD86, are available in
[the macro archive](history/macros). To reuse one, open its `.ijm` file in
Macro configuration or pass the path to `--macro-file`. The
[original registry and profiles](https://github.com/CoolMage/Fiji_Automated_Base_Analysis/tree/a3f62d0963c94f3d55f50972aeb6a74e46b27774/fiji_automated_analysis/macros_lib)
remain available for reproducing previous workflows.

## Verify Setup

Run these from the project folder after installation:

```bash
python main.py --validate
python main.py --list-macros
```

`--validate` reports the detected Fiji/ImageJ path, supported file extensions,
and whether DeconvolutionLab2 was found.

## GUI Usage

Launch the interface with `Start_GUI_Windows.cmd` on Windows or `./run_gui.sh`
on macOS and Linux.

The GUI defaults to 150% scaling. Override it when needed:

```bash
FIJI_GUI_SCALE=2.0 ./run_gui.sh
```

Open **Macro configuration** to choose one of the supported macro sources:

- **Full macro code** for pasted Fiji macro code.
- **Macro file** for a local `.ijm` file.
- **Library macro** for a bundled template.

All three sources support project placeholders. The GUI and CLI supply the
image paths, CSV paths and matching ROIs used by the selected code.
Configure optional exports in the editable IJM header. Measurement macros
also have a `// @faba summary = combined` or `off` line. Set it to `off`
to keep only per-image tables. Choose `slice`, `animal`, or `both` for
additional mean tables. The GUI's summary aggregation section contains the
filename patterns for those groups.

## Command Line Usage

Basic syntax:

```bash
python main.py BASE_PATH --keyword KEYWORD [options]
```

Run a bundled macro on matching files:

```bash
python main.py /data/study --keyword Control \
  --macro-library measure_mip_rois_per_channel \
  --apply-roi --save-measurements
```

Load a custom `.ijm` macro file:

```bash
python main.py /data/study --keyword Control --macro-file analysis.ijm
```

Use inline Fiji macro code:

```bash
python main.py /data/study --keyword Control \
  --macro-code 'open("{input_path}"); run("Measure"); run("Quit");'
```

List bundled macros:

```bash
python main.py --list-macros
```

If no macro option is provided, the CLI uses a minimal macro that opens the
image, runs `Measure`, closes images, and quits Fiji.

### Common Options

| Option | Purpose |
| --- | --- |
| `--keyword`, `--keywords` | Filename keyword. Repeat or comma-separate values. |
| `--secondary-filter` | Extra substring required in the filename. |
| `--macro-code` | Complete Fiji macro code. |
| `--macro-file` | Path to a complete `.ijm` macro. |
| `--macro-library` | Bundled macro name. |
| `--apply-roi` | Load matching ROI files before measurement. |
| `--roi-template` | ROI filename template using `{name}` for the image stem. |
| `--save-processed` | Create processed image output paths. |
| `--save-measurements` | Create per-document measurement CSV paths. |
| `--measurement-prefix` | Prefix for combined measurement summaries. |
| `--generate-measurement-summary` | Enable the combined summary for this run. |
| `--skip-measurement-summary` | Disable combined and aggregated summaries for this run. |
| `--fiji-path` | Explicit Fiji/ImageJ executable path. |
| `--validate` | Validate the Fiji/ImageJ setup and exit. |
| `--list-macros` | Print bundled macro names and exit. |

Run `python main.py --help` for the complete option list.

## Project Layout

```text
fiji_automated_analysis/   Main package: CLI, GUI, processor, config, utilities
fiji_automated_analysis/macros_lib/
                           Bundled Fiji macro templates and protocols
scripts/                   Full shell and batch launchers
examples/                  Sample data and example automation scripts
tests/                     Pytest test suite
```

Root files such as `main.py`, `gui.py`, `run_gui.sh`, and `run_analysis.sh`
are compatibility wrappers, so old commands still work while the implementation
lives in the package.

## Input Layout

The program recursively scans the base folder and matches supported image files
by filename. A typical study can look like this:

```text
/data/study
|-- Experiment_A
|   |-- 01_Control_MIP.tif
|   |-- 01_Control_MIP.roi
|   |-- 02_Exp_pre.tif
|   `-- 02_Exp_pre.zip
`-- Experiment_B
    |-- 03_Control_post.tif
    |-- 03_Control_post_RoiSet.zip
    `-- 04_Exp_followup.tif
```

Default ROI templates cover `image.roi`, `image.zip`, and `RoiSet_image.zip`.
Output folders such as `Measurements/`, `Processed_Files/`, and
`Deconvolved/` are ignored during recursive input scanning.

Supported input extensions include `.tif`, `.tiff`, `.ims`, `.czi`, `.nd2`,
`.vsi`, and `.mp4`.

## Macro Placeholders

Custom macro code can use placeholders that are replaced for each image:

| Placeholder | Value |
| --- | --- |
| `{img_path_fiji}`, `{input_path}` | Fiji-formatted input path. |
| `{img_path_native}` | Native OS input path. |
| `{out_tiff}`, `{output_path}` | Processed image output path. |
| `{out_csv}`, `{measurements_path}` | Measurement CSV output path. |
| `{document_name}`, `{file_stem}` | Filename without extension. |
| `{roi_manager_open_block}` | Fiji statements that open matched ROIs. |
| `{roi_paths}`, `{roi_paths_native}` | ROI path lists. |

Output placeholders automatically request their corresponding directories.
For a common-depth projection, `{batch_z_depth}` supplies the validated
number of slices, or zero when equalization is off.

## 3D Deconvolution

Deconvolution is optional preprocessing. It runs before the selected library or
custom analysis macro, so downstream MIP, thresholding, ROI measurements, and
exports use the deconvolved stack.

Install the official
[DeconvolutionLab2](https://bigwww.epfl.ch/deconvolution/deconvolutionlab2/)
plugin into the Fiji installation selected by the application. `--validate`
reports whether the plugin was detected.

Run deconvolution with one PSF TIFF Z-stack per image channel:

```bash
python main.py /data/study --keyword Control \
  --macro-library measure_mip_rois_per_channel \
  --deconvolve \
  --psf /data/psf/C1.tif \
  --psf /data/psf/C2.tif
```

The simple preset uses 3D Richardson-Lucy, 10 iterations by default, PSF
normalization to unit sum, and 32-bit float TIFF output. The program validates
that inputs and PSFs are calibrated grayscale 3D stacks with matching voxel
sizes, one PSF per channel, and no time dimension. Outputs are written to
`Deconvolved/` with a JSON manifest.

In the GUI, PSFs can come from TIFF files or from DeconvolutionLab2's
theoretical `AxialDiffractionSimulation` model. The theoretical settings are
stored in the same deconvolution manifest.

Additional CLI options:

| Option | Purpose |
| --- | --- |
| `--psf` | PSF TIFF Z-stack; repeat in `C1`, `C2`, ... order. |
| `--deconvolution-iterations` | Richardson-Lucy iterations; default is `10`. |
| `--deconvolution-folder` | Output folder; default is `Deconvolved`. |
| `--deconvolution-memory-gb` | Fiji heap for deconvolution; default is `8`. |
| `--deconvolution-timeout` | Maximum seconds per deconvolution job. |

## Troubleshooting

- If Fiji is not found, run with `--fiji-path` and quote paths containing
  spaces.
- On Windows, Fiji is often unpacked as `Fiji.app`. The executable is usually
  `Fiji.app\ImageJ-win64.exe`; select that file manually or set `FIJI_PATH` to
  its full path if auto-detection misses it.
- If the GUI does not start on Linux, install `python3-tk`.
- If directory selection is awkward on Linux, install `zenity` or `kdialog`.
- If DeconvolutionLab2 is missing, install the plugin into the same Fiji copy
  reported by `python main.py --validate`.

## Tests

For development, install test dependencies and run pytest:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```
