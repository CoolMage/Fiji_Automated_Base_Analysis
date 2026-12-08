"""Numerical integration test. Set FIJI_TEST_LAUNCHER to run with local Fiji."""
import os

import pytest

from fiji_automated_analysis.core_processor import CoreProcessor
from fiji_automated_analysis.macros_lib import MACROS_LIB


@pytest.mark.skipif(not os.environ.get("FIJI_TEST_LAUNCHER"), reason="requires local Fiji")
def test_auto_depth_projects_only_the_retained_interval(tmp_path):
    np = pytest.importorskip("numpy")
    tifffile = pytest.importorskip("tifffile")
    inputs = []
    for levels in ([20, 90, 30], [0, 10, 90, 1, 80, 5]):
        depth = len(levels)
        source = np.empty((2, depth, 2, 8, 8), dtype=np.uint16)
        for t in range(2):
            for z, level in enumerate(levels):
                for c in range(2):
                    source[t, z, c] = level * (c + 1) + t
                    # A unique peak in each plane reveals excluded and interior slices.
                    source[t, z, c, z, c] = 1000 + t + c + z
        tifffile.imwrite(tmp_path / f"sample{depth}.tif", source, ome=True,
                         metadata={"axes": "TZCYX"}, photometric="minisblack")
        inputs.append(source)

    processor = CoreProcessor(os.environ["FIJI_TEST_LAUNCHER"])
    macro = MACROS_LIB["save_mip"].replace("z-depth = off", "z-depth = auto")
    result = processor.process_documents(str(tmp_path), "sample", macro, verbose=False)
    assert result["success"], result
    for source, start in zip(inputs, (0, 2)):
        depth = source.shape[1]
        path = tmp_path / "Processed_Files" / f"sample{depth}_processed.tif"
        with tifffile.TiffFile(path) as output:
            assert output.series[0].axes == "TCYX"
            assert output.series[0].dtype == source.dtype
            assert np.array_equal(output.asarray(), source[:, start:start+3].max(axis=1))
            assert f"MIP source Z: {start+1}-{start+3} of {depth}" in output.imagej_metadata["Info"]
