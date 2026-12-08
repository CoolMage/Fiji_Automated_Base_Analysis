// Measure threshold-positive area over the full image field.
//
// Use this macro for signal-positive area or area-fraction measurements when
// no anatomical ROI is used.
// Inputs: one Bio-Formats-readable image and a locked threshold range.
// Outputs: one Results CSV row for the selected channel.
// Limitations: thresholds must be calibrated once per acquisition/staining
// batch and should not be tuned per image or group.
//
// Method: Apply the intensity limits to the selected channel and measure the threshold-positive field area.
//
// --- Editable parameters ---
// Batch summary: off = per-image tables only; combined = pool rows.
// slice, animal or both also add the corresponding mean tables.
// @faba summary = combined
targetChannelPosition = 2; // Source channel, numbered from 1.
projectBeforeMeasure = false; // Project Z before measuring area.
projectionMethod = "Max Intensity"; // ImageJ Z Project method, e.g. Max Intensity or Average Intensity.
thresholdLow = 500; // Inclusive lower intensity limit for the mask or measurement.
thresholdHigh = 65535; // Inclusive upper intensity limit for the mask or measurement.
measurementsOptions = "area mean standard min max integrated median area_fraction limit redirect=None decimal=3"; // ImageJ Set Measurements options for the output table.
batchModeEnabled = true; // Suppress image-window updates during processing.
closeAllWhenDone = true; // Close image windows at the end of the macro.
quitWhenDone = true; // Exit the Fiji process after the export.

// --- Runner paths and labels ---
inputPath = "{img_path_fiji}";
resultsPath = "{out_csv}";
documentLabel = "{file_stem_raw}";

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

if (continueProcessing) {
    selectWindow(channelTitles[targetChannelPosition - 1]);
    if (projectBeforeMeasure) {
        run("Z Project...", "projection=[" + projectionMethod + "]");
    }
    channelTitle = getTitle();
    setThreshold(thresholdLow, thresholdHigh);
    run("Set Measurements...", measurementsOptions);
    run("Select None");

    before = nResults;
    run("Measure");
    after = nResults;

    for (r = before; r < after; r++) {
        setResult("Channel", r, channelTitle);
        setResult("Document", r, documentLabel);
        setResult("Scope", r, "ThresholdedFullImage");
        setResult("ThresholdLow", r, thresholdLow);
        setResult("ThresholdHigh", r, thresholdHigh);
    }
    updateResults();

    if (resultsPath == "" || resultsPath == "null") {
        print("WARN: resultsPath is empty; measurements were not written to disk.");
    } else {
        saveAs("Results", resultsPath);
    }
}

if (closeAllWhenDone) run("Close All");
if (quitWhenDone) run("Quit");
