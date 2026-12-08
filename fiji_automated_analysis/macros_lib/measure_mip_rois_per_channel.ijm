// Create a projection, then measure every loaded or matching ROI in every channel.
//
// Use this macro as the default ROI workflow for multichannel Z stacks when
// 2D anatomical ROIs should be applied to a projected image.
// Inputs: one Bio-Formats-readable image stack and optional ROI files.
// Outputs: one Results CSV with one projected row per channel and ROI.
// Limitations: MIP collapses Z structure; use 3D mask macros for voxel overlap.
//
// Method: Project Z and apply every matched ROI to each projected channel.
//
// --- Editable parameters ---
// Batch summary: off = per-image tables only; combined = pool rows.
// slice, animal or both also add the corresponding mean tables.
// @faba summary = combined
projectionMethod = "Max Intensity"; // ImageJ Z Project method, e.g. Max Intensity or Average Intensity.
measurementsOptions = "area mean standard min max integrated median area_fraction perimeter feret shape redirect=None decimal=3"; // ImageJ Set Measurements options for the output table.
saveMipImage = false; // Also write the projection used for the measurements.
batchModeEnabled = true; // Suppress image-window updates during processing.
closeAllWhenDone = true; // Close image windows at the end of the macro.
quitWhenDone = true; // Exit the Fiji process after the export.

// --- Runner paths and labels ---
inputPath = "{img_path_fiji}";
imageDir = "{img_dir_fiji_slash}";
outputDir = "{output_dir_fiji_slash}";
resultsPath = "{out_csv}";
documentLabel = "{file_stem_raw}";
normalizedDocumentLabel = "{file_stem}";
documentFilename = "{document_filename_raw}";
explicitRoiList = "{roi_paths_joined}";
mipPath = outputDir + "{file_stem}" + "_MIP.tif";

continueProcessing = true;

// --- Open image and build projection ---
if (batchModeEnabled) setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);
originalTitle = getTitle();
run("Z Project...", "projection=[" + projectionMethod + "]");
projectionTitle = getTitle();
selectWindow(originalTitle);
run("Close");
selectWindow(projectionTitle);
rename("{file_stem}_MIP");
if (saveMipImage) saveAs("Tiff", mipPath);

// --- Load matching ROI files ---
roiManager("Reset");
if (explicitRoiList != "") {
{roi_manager_open_block}
} else {
    roiZipRaw = imageDir + documentLabel + ".zip";
    roiRoiRaw = imageDir + documentLabel + ".roi";
    roiZipRoiSetRaw = imageDir + "RoiSet_" + documentLabel + ".zip";
    roiZipNormalized = imageDir + normalizedDocumentLabel + ".zip";
    roiRoiNormalized = imageDir + normalizedDocumentLabel + ".roi";
    roiZipRoiSetNormalized = imageDir + "RoiSet_" + normalizedDocumentLabel + ".zip";
    roiRoiWithExtension = imageDir + documentFilename + ".roi";

    if (File.exists(roiZipRaw)) {
        roiManager("Open", roiZipRaw);
    } else if (File.exists(roiRoiRaw)) {
        roiManager("Open", roiRoiRaw);
    } else if (File.exists(roiZipRoiSetRaw)) {
        roiManager("Open", roiZipRoiSetRaw);
    } else if (File.exists(roiZipNormalized)) {
        roiManager("Open", roiZipNormalized);
    } else if (File.exists(roiRoiNormalized)) {
        roiManager("Open", roiRoiNormalized);
    } else if (File.exists(roiZipRoiSetNormalized)) {
        roiManager("Open", roiZipRoiSetNormalized);
    } else if (File.exists(roiRoiWithExtension)) {
        roiManager("Open", roiRoiWithExtension);
    } else {
        print("WARN: ROI file not found for image: " + documentLabel);
        continueProcessing = false;
    }
}

if (continueProcessing && roiManager("count") == 0) {
    print("WARN: no ROIs loaded; measurements were not written.");
    continueProcessing = false;
}

// --- Split projected channels and measure every ROI ---
if (continueProcessing) {
    run("Select None");
    getDimensions(width, height, channels, slices, frames);
    if (channels > 1 || bitDepth == 24) run("Split Channels");
    channelTitles = getList("image.titles");
    run("Set Measurements...", measurementsOptions);

    for (i = 0; i < channelTitles.length; i++) {
        selectWindow(channelTitles[i]);
        channelTitle = getTitle();
        roiCount = roiManager("count");

        for (j = 0; j < roiCount; j++) {
            roiManager("Select", j);
            roiName = call("ij.plugin.frame.RoiManager.getName", j);
            if (roiName == "" || roiName == "null") roiName = "ROI_" + (j + 1);

            before = nResults;
            run("Measure");
            after = nResults;

            for (r = before; r < after; r++) {
                setResult("Channel", r, channelTitle);
                setResult("Document", r, documentLabel);
                setResult("ROI", r, roiName);
                setResult("Scope", r, "MatchingROIAfterMIP");
            }
            updateResults();
        }
    }

    if (resultsPath == "" || resultsPath == "null") {
        print("WARN: resultsPath is empty; measurements were not written to disk.");
    } else {
        saveAs("Results", resultsPath);
    }
}

if (closeAllWhenDone) run("Close All");
if (quitWhenDone) run("Quit");
