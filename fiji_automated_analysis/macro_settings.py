"""Read the batch settings in an ImageJ macro header."""

import re
from dataclasses import dataclass

# Keep quoted strings intact when removing IJM comments (paths can contain //).
_TOKENS = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*[\s\S]*?\*/')
_IMAGE_PATHS = {
    "out_tiff", "out_image", "OUT", "output_path", "output_path_native",
    "output_path_fiji", "output_dir_native", "output_dir_fiji", "output_dir_fiji_slash",
}
_CSV_PATHS = {
    "CSV", "out_csv", "measurements_path", "measurements_path_native",
    "measurements_path_fiji", "measurements_dir_native", "measurements_dir_fiji",
    "measurements_dir_fiji_slash",
}
_ROI_PATHS = {
    "roi_manager_open_block", "roi_manager_open_native_block", "roi_paths",
    "roi_paths_native", "roi_paths_joined", "roi_paths_native_joined",
}


@dataclass(frozen=True)
class MacroSettings:
    images: bool
    csv: bool
    roi: bool
    summary: str
    z_depth: str

    @classmethod
    def from_code(cls, code: str) -> "MacroSettings":
        header = {}
        for line in code.lstrip("\ufeff").splitlines():
            line = line.strip()
            if not line:
                continue
            if not line.startswith("//"):
                break
            if line.startswith("// @faba "):
                key, sep, value = line[9:].partition("=")
                key, value = key.strip(), value.strip().lower()
                if not sep or key not in {"summary", "z-depth"} or key in header:
                    raise ValueError(f"Invalid or duplicate macro setting: {line}")
                header[key] = value

        summary = header.get("summary", "off")
        if summary not in {"off", "combined", "slice", "animal", "both"}:
            raise ValueError("Macro summary must be off, combined, slice, animal, or both.")
        depth = header.get("z-depth", "off")
        if depth not in {"off", "auto"} and not re.fullmatch(r"[1-9][0-9]*", depth):
            raise ValueError("Macro z-depth must be off, auto, or a positive integer.")

        source = _TOKENS.sub(lambda m: m[0] if m[0].startswith('"') else "", code)
        paths = set(re.findall(r"(?<!\{)\{(\w+)\}(?!\})", source))
        return cls(bool(paths & _IMAGE_PATHS), bool(paths & _CSV_PATHS),
                   bool(paths & _ROI_PATHS), summary, depth)
