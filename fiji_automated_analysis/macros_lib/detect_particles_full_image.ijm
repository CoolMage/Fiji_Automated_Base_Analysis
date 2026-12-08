// Detect thresholded particles over the full image field and measure them.
//
// Use this macro for object or puncta analysis when no anatomical ROI is used
// and segmentation settings have been locked for the acquisition batch.
// Inputs: one Bio-Formats-readable image and fixed threshold/particle settings.
// Outputs: threshold mask TIFF, optional particle ROI zip, and particle Results CSV.
// Limitations: particle rows are object-level QC/traceability rows unless the
// biological design justifies particles as the statistical unit.
//
// Method: Threshold the selected channel and measure connected particles passing the size and shape filters.
//
// --- Editable parameters ---
// Batch summary: off = per-image tables only; combined = pool rows.
// slice, animal or both also add the corresponding mean tables.
// @faba summary = combined
targetChannelPosition = 2; // Source channel, numbered from 1.
projectBeforeDetection = true; // Project Z before detecting particles.
projectionMethod = "Max Intensity"; // ImageJ Z Project method, e.g. Max Intensity or Average Intensity.
rollingBallRadiusPixels = 0; // Background subtraction radius in pixels. Set 0 to skip.
blurSigma = 2; // Gaussian blur sigma in pixels. Set 0 to skip.
thresholdLow = 500; // Inclusive lower intensity limit for the mask or measurement.
thresholdHigh = 65535; // Inclusive upper intensity limit for the mask or measurement.
particleSize = "25-Infinity"; // Accepted particle area range in squared image calibration units.
particleCircularity = "0.00-1.00"; // Accepted circularity range, from 0 to 1.
measurementsOptions = "area mean standard min max integrated median perimeter feret shape redirect=None decimal=3"; // ImageJ Set Measurements options for the output table.
saveThresholdMask = true; // Export the thresholded mask as TIFF.
saveParticleRois = true; // Export the detected particle outlines as an ROI ZIP.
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

// --- Open image and select the source channel ---
if (batchModeEnabled) setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);
run("Split Channels");
channelTitles = getList("image.titles");

if (channelTitles.length < targetChannelPosition) {
    print("WARN: requested channel index is out of range.");
    continueProcessing = false;
}

if (continueProcessing) {
    if (outputDir == "" || outputDir == "null" || outputDir == "/") outputDir = fallbackOutputDir;
    if (!File.exists(outputDir)) File.makeDirectory(outputDir);

    selectWindow(channelTitles[targetChannelPosition - 1]);
    if (projectBeforeDetection) run("Z Project...", "projection=[" + projectionMethod + "]");
    sourceTitle = getTitle();
    sourceImageId = getImageID();

    run("Duplicate...", "title=[" + outputStem + "_particle_mask]");
    maskTitle = getTitle();
    maskImageId = getImageID();
}

// --- Segment particles from the mask image ---
if (continueProcessing) {
    selectImage(maskImageId);
    if (rollingBallRadiusPixels > 0) {
        run("Subtract Background...", "rolling=" + rollingBallRadiusPixels);
    }
    if (blurSigma > 0) {
        run("Gaussian Blur...", "sigma=" + blurSigma);
    }
    setThreshold(thresholdLow, thresholdHigh);
    setOption("BlackBackground", false);
    run("Convert to Mask");
    run("Grays");

    if (saveThresholdMask) {
        saveAs("Tiff", outputDir + outputStem + "_particle_mask.tif");
    }

    roiManager("Reset");
    run("Analyze Particles...", "size=" + particleSize + " circularity=" + particleCircularity + " show=Nothing add");
    particleCount = roiManager("count");

    if (saveParticleRois && particleCount > 0) {
        roiManager("Select All");
        roiManager("Save", outputDir + "RoiSet_" + outputStem + "_particles.zip");
    }
}

// --- Measure detected particles on the source channel ---
if (continueProcessing) {
    run("Clear Results");
    selectImage(sourceImageId);
    run("Set Measurements...", measurementsOptions);

    for (j = 0; j < particleCount; j++) {
        roiManager("Select", j);
        before = nResults;
        run("Measure");
        after = nResults;

        for (r = before; r < after; r++) {
            setResult("Channel", r, sourceTitle);
            setResult("Document", r, documentLabel);
            setResult("ParticleROI", r, "Particle_" + (j + 1));
            setResult("Scope", r, "DetectedParticleFullImage");
            setResult("ThresholdLow", r, thresholdLow);
            setResult("ThresholdHigh", r, thresholdHigh);
        }
        updateResults();
    }

    if (resultsPath == "" || resultsPath == "null") {
        print("WARN: resultsPath is empty; particle measurements were not written to disk.");
    } else {
        saveAs("Results", resultsPath);
    }
}

if (closeAllWhenDone) run("Close All");
if (quitWhenDone) run("Quit");
