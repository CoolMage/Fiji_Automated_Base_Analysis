// Project a fluorescence stack along Z for each channel and time point.
// Inputs: one Bio-Formats-readable image per matched file.
// Outputs: a multichannel TIFF or one TIFF per channel. Each records its source Z range.
// Method: take the pixel-wise maximum over the same contiguous interval for every
// channel and frame. With trimming enabled, average plane intensity over time,
// combine the channel profiles and repeatedly remove the weaker end slice.
// A single-Z image passes through with its time points intact.
// --- Editable parameters ---
// Common Z depth: off = full stack, auto = shortest matched stack,
// or enter a positive number (e.g. 3). The runner checks every input first.
// @faba z-depth = off
// Equal weight per channel after scaling its Z profile to [0,1].
// Set false to compare raw mean intensities in the source intensity units.
balanceChannels = true;
// false: one TIFF containing all channels. true: one TIFF per channel (_C1, _C2, ...).
saveChannelsSeparately = false;

// --- Runner paths and labels ---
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
info = getMetadata("Info") + "\nMIP source Z: " + first + "-" + last + " of " + slices;

// An explicit ProcessingOptions instance may leave the output path empty.
if (output == "") {
    folder = "{img_dir_fiji_slash}Processed_Files";
    if (!File.isDirectory(folder)) File.makeDirectory(folder);
    folder += "/MIP";
    if (!File.isDirectory(folder)) File.makeDirectory(folder);
    output = folder + "/{file_stem_raw}_MIP.tif";
}
base = substring(output, 0, lengthOf(output) - 4);
if (saveChannelsSeparately) {
    if (bitDepth == 24) run("Make Composite");
    projectionID = getImageID();
    getDimensions(w, h, channels, projectedZ, frames);
    // Reserve a common basename for the whole set on repeated exports.
    setBase = base;
    for (i = 2; channelFilesExist(setBase, channels); i++)
        setBase = base + "_" + i;
    for (c = 1; c <= channels; c++) {
        selectImage(projectionID);
        if (channels > 1)
            run("Duplicate...", "title=Channel duplicate channels=" + c + " slices=1 frames=1-" + frames);
        setMetadata("Info", info + "\nSource channel: " + c);
        saveAs("Tiff", setBase + "_C" + c + ".tif");
        if (channels > 1) close();
    }
} else {
    for (i = 2; File.exists(output); i++)
        output = base + "_" + i + ".tif";
    setMetadata("Info", info);
    saveAs("Tiff", output);
}
run("Close All");
run("Quit");

function channelFilesExist(prefix, count) {
    for (index = 1; index <= count; index++)
        if (File.exists(prefix + "_C" + index + ".tif")) return true;
    return false;
}
