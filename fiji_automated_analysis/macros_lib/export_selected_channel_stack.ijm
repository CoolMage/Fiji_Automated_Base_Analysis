// Export a single channel as TIFF, retaining Z slices, frames and pixel values.
// Inputs: one Bio-Formats-readable image and a one-based channel index.
// Outputs: one single-channel TIFF containing the original Z and time dimensions.
// Method: Copy the selected channel across all Z slices and time points without projection.
//
// --- Editable parameters ---
sourceChannel = 1; // One-based channel index.

// --- Runner paths and labels ---
inputPath = "{img_path_fiji}";
outputPath = "{out_tiff}";

setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);
getDimensions(w, h, channels, slices, frames);
if (sourceChannel < 1 || sourceChannel > channels || floor(sourceChannel) != sourceChannel)
    exit("Requested channel is outside the input channel range.");
run("Select None");
if (channels > 1)
    run("Duplicate...", "title=Channel duplicate channels=" + sourceChannel + " slices=1-" + slices + " frames=1-" + frames);
saveAs("Tiff", outputPath);
run("Close All");
run("Quit");
