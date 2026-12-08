// Create and save a threshold mask for one selected channel.
//
// Use this macro as a segmentation QC artifact before running quantitative
// thresholded-area or particle workflows.
// Inputs: one Bio-Formats-readable image and a locked threshold range.
// Outputs: one binary mask TIFF; optionally one Results CSV with mask occupancy.
// Limitations: the mask is only as valid as the fixed threshold and optional
// preprocessing parameters.
//
// Method: Select the channel, optionally project and filter it, then binarize the threshold range.
//
// --- Editable parameters ---
// Batch summary: off = per-image tables only; combined = pool rows.
// slice, animal or both also add the corresponding mean tables.
// @faba summary = off
targetChannelPosition = 2; // Source channel, numbered from 1.
projectBeforeMask = true; // Project Z before creating the mask.
projectionMethod = "Max Intensity"; // ImageJ Z Project method, e.g. Max Intensity or Average Intensity.
rollingBallRadiusPixels = 0; // Background subtraction radius in pixels. Set 0 to skip.
blurSigma = 0; // Gaussian blur sigma in pixels. Set 0 to skip.
thresholdLow = 500; // Inclusive lower intensity limit for the mask or measurement.
thresholdHigh = 65535; // Inclusive upper intensity limit for the mask or measurement.
maskBlackBackground = false; // ImageJ BlackBackground setting for mask conversion.
maskSuffix = "_threshold_mask"; // Filename suffix for this export.
saveMaskSummary = false; // Write a per-image CSV with mask occupancy.
batchModeEnabled = true; // Suppress image-window updates during processing.
closeAllWhenDone = true; // Close image windows at the end of the macro.
quitWhenDone = true; // Exit the Fiji process after the export.

// --- Runner paths and labels ---
inputPath = "{img_path_fiji}";
outputDir = "{output_dir_fiji_slash}";
fallbackOutputDir = "{img_dir_fiji_slash}";
resultsPath = "{out_csv}";
documentLabel = "{file_stem_raw}";
outputStem = "{file_stem}";

continueProcessing = true;

// --- Open image and select channel ---
if (batchModeEnabled) setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);
run("Split Channels");
channelTitles = getList("image.titles");

if (channelTitles.length < targetChannelPosition) {
    print("WARN: requested channel index is out of range.");
    continueProcessing = false;
}

// --- Build binary mask ---
if (continueProcessing) {
    if (outputDir == "" || outputDir == "null" || outputDir == "/") outputDir = fallbackOutputDir;
    if (!File.exists(outputDir)) File.makeDirectory(outputDir);

    selectWindow(channelTitles[targetChannelPosition - 1]);
    if (projectBeforeMask) run("Z Project...", "projection=[" + projectionMethod + "]");
    channelTitle = getTitle();

    if (rollingBallRadiusPixels > 0) {
        run("Subtract Background...", "rolling=" + rollingBallRadiusPixels);
    }
    if (blurSigma > 0) {
        run("Gaussian Blur...", "sigma=" + blurSigma);
    }

    setThreshold(thresholdLow, thresholdHigh);
    setOption("BlackBackground", maskBlackBackground);
    run("Convert to Mask");
    run("Grays");
    rename(outputStem + maskSuffix);
    saveAs("Tiff", outputDir + outputStem + maskSuffix + ".tif");

    if (saveMaskSummary && resultsPath != "" && resultsPath != "null") {
        Stack.getStatistics(voxelCount, maskMean, maskMin, maskMax, maskStdDev);
        positiveVoxels = voxelCount * maskMean / 255.0;
        run("Clear Results");
        row = 0;
        setResult("Document", row, documentLabel);
        setResult("Channel", row, channelTitle);
        setResult("Scope", row, "ThresholdMask");
        setResult("ThresholdLow", row, thresholdLow);
        setResult("ThresholdHigh", row, thresholdHigh);
        setResult("VoxelCount", row, voxelCount);
        setResult("PositiveVoxels", row, positiveVoxels);
        setResult("PositiveFraction", row, positiveVoxels / voxelCount);
        updateResults();
        saveAs("Results", resultsPath);
    }
}

if (closeAllWhenDone) run("Close All");
if (quitWhenDone) run("Quit");
