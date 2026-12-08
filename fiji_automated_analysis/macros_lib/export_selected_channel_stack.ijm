// Export a single channel as TIFF, retaining Z slices, frames and pixel values.
// --- Editable parameters ---
sourceChannel = 1; // One-based channel index.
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
