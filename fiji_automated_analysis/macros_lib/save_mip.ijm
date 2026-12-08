// Save one quantitative, multichannel Z maximum-intensity projection as TIFF.
// --- Editable parameters ---
// Common Z depth: off = full stack, auto = shortest matched stack,
// or enter a positive number (e.g. 3). The runner checks every input first.
// @faba z-depth = off
// Equal weight per channel after scaling its Z profile to [0,1].
// Set false to compare raw mean intensities in the source intensity units.
balanceChannels = true;
inputPath = "{img_path_fiji}";
output = "{out_tiff}";

setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);
getDimensions(w, h, channels, slices, frames);
run("Select None");
keep = {batch_z_depth};
first = 1;
last = slices;
if (keep > slices) exit("Requested depth exceeds this image's Z depth.");
if (keep > 0 && keep < slices) {
    scores = newArray(slices);
    for (c = 1; c <= channels; c++) {
        profile = newArray(slices);
        for (z = 1; z <= slices; z++) {
            for (t = 1; t <= frames; t++) {
                Stack.setPosition(c, z, t);
                getRawStatistics(count, planeMean);
                profile[z-1] += planeMean / frames;
            }
        }
        Array.getStatistics(profile, low, high, avg, sd);
        for (z = 0; z < slices; z++) {
            if (!balanceChannels) scores[z] += profile[z];
            else if (high > low) scores[z] += (profile[z] - low) / (high - low);
        }
    }
    while (last - first + 1 > keep) {
        left = scores[first-1];
        right = scores[last-1];
        // On ties, trim the end with fewer previously discarded slices.
        if (left < right || (left == right && first-1 <= slices-last)) first++;
        else last--;
    }
}

if (slices > 1) {
    options = "start=" + first + " stop=" + last + " projection=[Max Intensity]";
    if (frames > 1) options += " all";
    run("Z Project...", options);
}
setMetadata("Info", getMetadata("Info") + "\nMIP source Z: " + first + "-" + last + " of " + slices);

// An explicit ProcessingOptions instance may leave the output path empty.
if (output == "") {
    folder = "{img_dir_fiji_slash}Processed_Files";
    if (!File.isDirectory(folder)) File.makeDirectory(folder);
    folder += "/MIP";
    if (!File.isDirectory(folder)) File.makeDirectory(folder);
    output = folder + "/{file_stem_raw}_MIP.tif";
}
base = substring(output, 0, lengthOf(output) - 4);
for (i = 2; File.exists(output); i++)
    output = base + "_" + i + ".tif";
saveAs("Tiff", output);
run("Close All");
run("Quit");
