"""Entry point for the standalone desktop application."""
import sys
import tkinter as tk

from fiji_automated_analysis.gui import FijiProcessorGUI
from fiji_automated_analysis.macros_lib import MACROS_LIB

if __name__ == "__main__":
    root = tk.Tk()
    app = FijiProcessorGUI(root)
    if sys.argv[1:] == ["--check-install"]:
        root.withdraw()
        if not MACROS_LIB["measure_mip_rois_per_channel"]:
            raise RuntimeError("Bundled ROI measurement macro is missing.")
        root.update_idletasks()
        root.destroy()
    else:
        root.mainloop()
