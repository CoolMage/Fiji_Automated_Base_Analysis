"""Core processor tests that do not require launching Fiji."""

from fiji_automated_analysis.config import FileConfig
from fiji_automated_analysis.core_processor import CoreProcessor, DocumentInfo, ProcessingOptions
from fiji_automated_analysis.utils.general.macro_builder import MacroBuilder


def test_core_types_import() -> None:
    options = ProcessingOptions()
    document = DocumentInfo(
        file_path="/tmp/image.tif",
        filename="image",
        keywords=("image",),
        matched_keyword="image",
    )

    assert options.custom_suffix == "processed"
    assert options.generate_measurement_summary is False
    assert document.matched_keyword == "image"


def test_invalid_fiji_path_is_rejected() -> None:
    try:
        CoreProcessor(fiji_path="/invalid/path/to/fiji")
    except RuntimeError as exc:
        assert "Invalid Fiji / ImageJ path" in str(exc)
    else:
        raise AssertionError("CoreProcessor accepted an invalid Fiji path")


def test_complete_macro_code_is_formatted_and_executed(
    tmp_path, monkeypatch
) -> None:
    image_path = tmp_path / "Control_sample.tif"
    image_path.write_bytes(b"test")
    captured = {}

    def fake_run_fiji_macro(_fiji_path, macro_code, **_kwargs):
        captured["macro_code"] = macro_code
        return {"success": True, "measurements": {}, "error": None}

    monkeypatch.setattr("fiji_automated_analysis.core_processor.run_fiji_macro", fake_run_fiji_macro)

    processor = CoreProcessor.__new__(CoreProcessor)
    processor.fiji_path = "/fake/fiji"
    processor.file_config = FileConfig(supported_extensions=(".tif",))
    processor.macro_builder = MacroBuilder()

    result = processor.process_documents(
        base_path=str(tmp_path),
        keyword="Control",
        macro_code='open("{input_path}");\nrun("Quit");',
        options=ProcessingOptions(generate_measurement_summary=False),
        verbose=False,
    )

    assert result["success"] is True
    assert str(image_path).replace("\\", "/") in captured["macro_code"]


def test_missing_complete_macro_code_is_rejected() -> None:
    processor = CoreProcessor.__new__(CoreProcessor)
    result = processor.process_documents(
        base_path="/tmp",
        keyword="Control",
        macro_code=None,
        verbose=False,
    )

    assert result["success"] is False
    assert result["error"] == "Complete Fiji macro code is required."


def test_macro_header_controls_outputs_for_modified_and_pasted_code():
    from fiji_automated_analysis.macros_lib import MACROS_LIB

    code = MACROS_LIB["measure_mip_rois_per_channel"].replace("summary = combined", "summary = off")
    options = ProcessingOptions.from_macro(code, "measure_mip_rois_per_channel")
    assert options.apply_roi and options.save_measurements_csv
    assert not options.generate_measurement_summary
    options = ProcessingOptions.from_macro('// {out_csv} {roi_paths}\nsaveAs("Tiff", "{out_image}");')
    assert options.save_processed_files
    assert not options.apply_roi and not options.save_measurements_csv


def test_summary_header_modes_and_invalid_depth():
    import pytest
    from fiji_automated_analysis.macro_settings import MacroSettings

    code = '// @faba summary = both\nsaveAs("Results", "{CSV}");'
    options = ProcessingOptions.from_macro(code)
    assert options.generate_measurement_summary
    assert options.generate_slice_averages and options.generate_animal_averages
    with pytest.raises(ValueError, match="positive integer"):
        MacroSettings.from_code("// @faba z-depth = 1.5")


def test_stale_optional_csv_does_not_enter_summary(tmp_path, monkeypatch):
    (tmp_path / "Control.tif").touch()
    measures = tmp_path / "Measurements"
    measures.mkdir()
    (measures / "Control_processed.csv").write_text("Mean\n88\n")
    processor = CoreProcessor.__new__(CoreProcessor)
    processor.fiji_path = "/fake/fiji"
    processor.file_config = FileConfig()
    processor.macro_builder = MacroBuilder()
    monkeypatch.setattr("fiji_automated_analysis.core_processor.run_fiji_macro",
                        lambda *args, **kwargs: {"success": True})
    result = processor.process_documents(
        str(tmp_path), "Control", '// @faba summary = combined\npath = "{out_csv}";',
        verbose=False,
    )
    assert result["success"] and not result["summary_outputs"]
