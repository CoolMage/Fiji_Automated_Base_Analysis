"""Entry point for the standalone desktop application."""
import sys
import tkinter as tk

from fiji_automated_analysis.core_processor import ProcessingOptions
from fiji_automated_analysis.gui import FijiProcessorGUI
from fiji_automated_analysis.macros_lib import MACROS_LIB
from fiji_automated_analysis.utils.general.fiji_utils import validate_fiji_path

if __name__ == "__main__":
    root = tk.Tk()
    app = FijiProcessorGUI(root)
    if sys.argv[1:] == ["--check-install"]:
        root.withdraw()
        if not MACROS_LIB["measure_mip_rois_per_channel"]:
            raise RuntimeError("Bundled ROI measurement macro is missing.")
        app._sync_macro_options(ProcessingOptions.from_macro(MACROS_LIB["save_mip"], "save_mip"))
        if not app._macro_options.save_processed_files or app.processed_folder_var.get() != "MIP":
            raise RuntimeError("The MIP macro did not enable image saving.")
        if sys.platform == "win32" and validate_fiji_path(sys.executable):
            raise RuntimeError("The desktop app was incorrectly accepted as Fiji.")
        root.update_idletasks()
        root.destroy()
    else:
        root.mainloop()
