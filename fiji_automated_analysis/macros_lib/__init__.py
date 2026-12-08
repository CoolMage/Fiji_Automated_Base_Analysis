from __future__ import annotations

import re

from collections.abc import Iterable, Iterator, MutableMapping
from dataclasses import dataclass
from pathlib import Path
from textwrap import dedent


@dataclass(frozen=True)
class MacroGuiProfile:
    """Recommended GUI settings for a bundled macro template."""

    apply_roi_templates: bool | None = None
    save_processed_images: bool | None = None
    save_measurement_csv: bool | None = None
    generate_measurement_summary: bool | None = None
    secondary_filter: str | None = None
    processed_suffix: str | None = None
    measurements_folder: str | None = None
    processed_folder: str | None = None
    measurement_prefix: str | None = None
    note: str = ""


class MacroLibrary(MutableMapping[str, str]):
    """Alias-aware registry for bundled Fiji macro templates.

    Only canonical macro names are exposed through iteration and ``keys()`` so
    the GUI and other selectors stay clean. Legacy names remain available as
    aliases for backward compatibility.
    """

    def __init__(self) -> None:
        self._macros: dict[str, str] = {}
        self._aliases: dict[str, str] = {}
        self._alias_overrides: dict[str, tuple[str, str]] = {}
        self._profiles: dict[str, MacroGuiProfile] = {}

    def add(
        self,
        name: str,
        code: str,
        aliases: Iterable[str] = (),
        profile: MacroGuiProfile | None = None,
    ) -> None:
        self._macros[name] = dedent(code).strip() + "\n"
        for alias in aliases:
            if alias != name:
                self._aliases[alias] = name
        if profile is not None:
            self._profiles[name] = profile

    def add_from_file(
        self,
        name: str,
        filename: str,
        aliases: Iterable[str] = (),
        profile: MacroGuiProfile | None = None,
    ) -> None:
        self.add(name, _load_macro_file(filename), aliases=aliases, profile=profile)

    def add_preset_alias(self, alias: str, target: str, setting: str, value: str) -> None:
        """Keep a previous library name available with its original export mode."""
        self._aliases[alias] = target
        self._alias_overrides[alias] = (setting, value)

    def resolve_name(self, name: str) -> str:
        return self._aliases.get(name, name)

    @property
    def aliases(self) -> dict[str, str]:
        return dict(self._aliases)

    def get_profile(self, key: str) -> MacroGuiProfile | None:
        return self._profiles.get(self.resolve_name(key))

    def __getitem__(self, key: str) -> str:
        code = self._macros[self.resolve_name(key)]
        if key in self._alias_overrides:
            setting, value = self._alias_overrides[key]
            code, count = re.subn(rf"(?m)^({re.escape(setting)}[ \t]*=[ \t]*)[^;\n]+;",
                                  lambda m: f"{m[1]}{value};", code, count=1)
            if not count:
                raise ValueError(f"Missing {setting} in the macro header for {key}")
        return code

    def __setitem__(self, key: str, value: str) -> None:
        self.add(key, value)

    def __delitem__(self, key: str) -> None:
        resolved = self.resolve_name(key)
        if key in self._aliases:
            self._alias_overrides.pop(key, None)
            del self._aliases[key]
            return

        del self._macros[resolved]
        for alias, target in self._aliases.items():
            if target == resolved:
                self._alias_overrides.pop(alias, None)
        self._aliases = {
            alias: target for alias, target in self._aliases.items() if target != resolved
        }

    def __iter__(self) -> Iterator[str]:
        return iter(self._macros)

    def __len__(self) -> int:
        return len(self._macros)

    def __contains__(self, key: object) -> bool:
        if not isinstance(key, str):
            return False
        return self.resolve_name(key) in self._macros

    def get(self, key: str, default: str | None = None) -> str | None:
        return self[key] if key in self else default


def _load_macro_file(name: str) -> str:
    path = Path(__file__).with_name(name)
    return path.read_text(encoding="utf-8")


MACROS_LIB = MacroLibrary()

MACROS_LIB.add_from_file(
    "inspect_image_metadata",
    "inspect_image_metadata.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=False,
        save_processed_images=False,
        save_measurement_csv=True,
        generate_measurement_summary=False,
        processed_suffix="metadata",
        measurements_folder="Metadata_QC",
        processed_folder="Processed_Files",
        measurement_prefix="image_metadata_summary",
        note="Writes image dimensions, calibration, bit depth, and whole-stack intensity metadata for QC.",
    ),
)
MACROS_LIB.add_from_file(
    "split_channels_to_folder",
    "split_channels_to_folder.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=False,
        save_processed_images=True,
        save_measurement_csv=False,
        generate_measurement_summary=False,
        processed_suffix="channels",
        measurements_folder="Measurements",
        processed_folder="Split_Channels",
        measurement_prefix="measurements_summary",
        note="Splits every channel into a per-image folder of TIFF files without measurements.",
    ),
)
MACROS_LIB.add_from_file(
    "save_mip", "save_mip.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=False, save_processed_images=True, save_measurement_csv=False,
        generate_measurement_summary=False, processed_suffix="MIP", processed_folder="MIP",
        note="Choose combined or per-channel TIFFs with saveChannelsSeparately. Set z-depth to trim weak edge slices.",
    ),
)

MACROS_LIB.add_preset_alias(
    "create_mip_per_channel", "save_mip",
    "saveChannelsSeparately", "true",
)
MACROS_LIB.add_from_file(
    "create_rgb_mip",
    "create_rgb_mip.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=False,
        save_processed_images=True,
        save_measurement_csv=False,
        generate_measurement_summary=False,
        processed_suffix="rgb_mip",
        measurements_folder="Measurements",
        processed_folder="Processed_Files",
        measurement_prefix="measurements_summary",
        note="Creates a configurable RGB/composite MIP and separate color-channel QC TIFFs.",
    ),
)
MACROS_LIB.add_from_file(
    "export_channel_mip_with_display_range",
    "export_channel_mip_with_display_range.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=False,
        save_processed_images=True,
        save_measurement_csv=False,
        generate_measurement_summary=False,
        processed_suffix="display_range",
        measurements_folder="Measurements",
        processed_folder="Processed_Files",
        measurement_prefix="measurements_summary",
        note="Exports one selected-channel MIP with a fixed display range for standardized QC.",
    ),
)
MACROS_LIB.add_from_file(
    "measure_full_image_per_channel",
    "measure_full_image_per_channel.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=False,
        save_processed_images=False,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="processed",
        measurements_folder="Measurements",
        processed_folder="Processed_Files",
        measurement_prefix="measurements_summary",
        note="Measures every channel over the full image without projection or ROI loading.",
    ),
)
MACROS_LIB.add_from_file(
    "measure_mip_full_image_per_channel",
    "measure_mip_full_image_per_channel.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=False,
        save_processed_images=True,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="processed",
        measurements_folder="Measurements",
        processed_folder="Processed_Files",
        measurement_prefix="measurements_summary",
        note="Builds a MIP, optionally saves it, and measures every channel over the full image.",
    ),
)
MACROS_LIB.add_from_file(
    "measure_rois_per_channel",
    "measure_rois_per_channel.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=True,
        save_processed_images=False,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="processed",
        measurements_folder="Measurements",
        processed_folder="Processed_Files",
        measurement_prefix="measurements_summary",
        note="Loads matching ROI files and measures every ROI in every channel without projection.",
    ),
)
MACROS_LIB.add_from_file(
    "measure_mip_rois_per_channel",
    "measure_mip_rois_per_channel.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=True,
        save_processed_images=False,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="processed",
        measurements_folder="Measurements",
        processed_folder="Processed_Files",
        measurement_prefix="measurements_summary",
        note="Builds a MIP, loads matching ROI files, and measures every ROI in every channel.",
    ),
)
MACROS_LIB.add_from_file(
    "measure_channel_mip_in_rois",
    "measure_channel_mip_in_rois.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=True,
        save_processed_images=False,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="processed",
        measurements_folder="Measurements",
        processed_folder="Processed_Files",
        measurement_prefix="measurements_summary",
        note="Builds a selected-channel MIP and measures matching ROIs in that channel.",
    ),
)
MACROS_LIB.add_from_file(
    "measure_thresholded_area_full_image",
    "measure_thresholded_area_full_image.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=False,
        save_processed_images=False,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="processed",
        measurements_folder="Measurements",
        processed_folder="Processed_Files",
        measurement_prefix="measurements_summary",
        note="Measures threshold-positive area and area fraction over the full image field.",
    ),
)
MACROS_LIB.add_from_file(
    "measure_thresholded_area_in_rois",
    "measure_thresholded_area_in_rois.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=True,
        save_processed_images=False,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="processed",
        measurements_folder="Measurements",
        processed_folder="Processed_Files",
        measurement_prefix="measurements_summary",
        note="Builds a selected-channel MIP and measures threshold-positive area inside matching ROIs.",
    ),
)
MACROS_LIB.add_from_file(
    "create_threshold_mask",
    "create_threshold_mask.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=False,
        save_processed_images=True,
        save_measurement_csv=False,
        generate_measurement_summary=False,
        processed_suffix="threshold_mask",
        measurements_folder="Measurements",
        processed_folder="Threshold_Masks",
        measurement_prefix="measurements_summary",
        note="Creates a selected-channel binary threshold mask for segmentation QC.",
    ),
)
MACROS_LIB.add_from_file(
    "detect_particles_full_image",
    "detect_particles_full_image.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=False,
        save_processed_images=True,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="particles",
        measurements_folder="Particle_Measurements",
        processed_folder="Particle_QC",
        measurement_prefix="particle_measurements_summary",
        note="Detects thresholded particles over the full image, saves masks/ROIs, and exports particle measurements.",
    ),
)
MACROS_LIB.add_from_file(
    "detect_particles_in_roi",
    "detect_particles_in_roi.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=True,
        save_processed_images=True,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="particles",
        measurements_folder="Particle_Measurements",
        processed_folder="Particle_QC",
        measurement_prefix="particle_measurements_summary",
        note="Restricts particle detection to a matching parent ROI and exports parent/particle measurements.",
    ),
)
MACROS_LIB.add_from_file(
    "measure_thresholded_area_and_particles_in_roi",
    "measure_thresholded_area_and_particles_in_roi.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=True,
        save_processed_images=True,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="particles",
        measurements_folder="Particle_Measurements",
        processed_folder="Particle_QC",
        measurement_prefix="thresholded_area_particle_summary",
        note="Exports thresholded ROI area fraction, cropped QC images, masks, particle ROIs, and particle measurements.",
    ),
)
MACROS_LIB.add_from_file(
    "measure_3d_mask_overlap",
    "measure_3d_mask_overlap.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=True,
        save_processed_images=True,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="mask_overlap",
        measurements_folder="Mask_Overlap_Measurements",
        processed_folder="Mask_Overlap_QC",
        measurement_prefix="mask_overlap_summary",
        note="Measures voxel-level overlap for two or three thresholded 3D channel masks.",
    ),
)
MACROS_LIB.add_from_file(
    "measure_local_enrichment_around_mask",
    "measure_local_enrichment_around_mask.ijm",
    profile=MacroGuiProfile(
        apply_roi_templates=True,
        save_processed_images=True,
        save_measurement_csv=True,
        generate_measurement_summary=True,
        processed_suffix="local_enrichment",
        measurements_folder="Local_Enrichment_Measurements",
        processed_folder="Local_Enrichment_QC",
        measurement_prefix="local_enrichment_summary",
        note="Measures secondary-channel intensity enrichment inside a primary mask versus a local ring.",
    ),
)

MACROS_LIB.add_from_file(
    "measure_z_intensity_profile", "measure_z_intensity_profile.ijm",
    profile=MacroGuiProfile(
        save_measurement_csv=True, generate_measurement_summary=False,
        measurements_folder="Z_Profiles", processed_suffix="z_profile",
        note="Exports mean, minimum and maximum intensity per channel, Z slice and time point.",
    ),
)
MACROS_LIB.add_from_file(
    "export_selected_channel_stack", "export_selected_channel_stack.ijm",
    profile=MacroGuiProfile(
        save_processed_images=True, processed_folder="Channel_Stacks", processed_suffix="channel",
        note="Exports one channel to TIFF with all original Z slices and time points.",
    ),
)

MACRO_ALIASES = MACROS_LIB.aliases

__all__ = ["MACROS_LIB", "MACRO_ALIASES", "MacroGuiProfile", "MacroLibrary"]
