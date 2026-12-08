// Export raw whole-plane intensities for each channel, Z slice and time point.
// Inputs: one Bio-Formats-readable image or stack.
// Outputs: one CSV with mean, minimum and maximum intensity per channel, Z and time point.
// Method: Measure all pixels of each C/Z/T plane in raw intensity units, then write one row per plane.
//
// --- Editable parameters ---
// Batch summary: off = per-image tables only; combined = pool rows.
// slice, animal or both also add the corresponding mean tables.
// @faba summary = off

// --- Runner paths and labels ---
inputPath = "{img_path_fiji}";
resultsPath = "{out_csv}";

setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);
run("Select None");
getDimensions(w, h, channels, slices, frames);
run("Clear Results");
for (t = 1; t <= frames; t++) {
    for (z = 1; z <= slices; z++) {
        for (c = 1; c <= channels; c++) {
            Stack.setPosition(c, z, t);
            getRawStatistics(count, intensity, low, high);
            row = nResults;
            setResult("Document", row, "{file_stem_raw}");
            setResult("T", row, t);
            setResult("Z", row, z);
            setResult("Channel", row, c);
            setResult("Mean", row, intensity);
            setResult("Min", row, low);
            setResult("Max", row, high);
        }
    }
}
saveAs("Results", resultsPath);
run("Close All");
run("Quit");
