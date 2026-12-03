// Restrict channel 2 to a matching ROI, detect thresholded particles, and measure both the parent ROI and particle ROIs.
//
// --- Editable parameters ---
inputPath = "{img_path_fiji}";
imageDir = "{img_dir_fiji_slash}";
outputDir = "{output_dir_fiji_slash}";
resultsPath = "{out_csv}";
documentLabel = "{document_name_raw}";
normalizedDocumentLabel = "{document_name}";
documentFilename = "{document_filename_raw}";
targetChannelPosition = 2;
projectionMethod = "Max Intensity";
blurSigma = 2;
thresholdLow = 500;
thresholdHigh = 65535;
particleSize = "25-Infinity";
particleCircularity = "0.00-1.00";
roiMeasurementsOptions = "area mean min max std perimeter feret shape redirect=None decimal=3";
saveThresholdMask = true;
saveParticleRois = true;
batchModeEnabled = true;
closeAllWhenDone = true;
quitWhenDone = true;

continueProcessing = true;

// --- Open image and build MIP ---
if (batchModeEnabled) setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);
originalTitle = getTitle();
run("Z Project...", "projection=[" + projectionMethod + "]");
maxTitle = getTitle();

selectWindow(originalTitle);
run("Close");

selectWindow(maxTitle);
run("Split Channels");
imgList = getList("image.titles");
if (imgList.length < targetChannelPosition) {
    print("WARN: Requested channel index is out of range.");
    continueProcessing = false;
}

if (continueProcessing) {
    selectWindow(imgList[targetChannelPosition - 1]);
    channelTitle = getTitle();
    run("Duplicate...", "title=[C2_mask.tif]");
    maskTitle = getTitle();
}

// --- Load matching ROI(s) ---
if (continueProcessing) {
    roiManager("Reset");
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
    print("WARN: No ROIs loaded; particle analysis was skipped.");
    continueProcessing = false;
}

if (continueProcessing) {
    // --- Restrict mask to the first ROI ---
    selectWindow(maskTitle);
    roiManager("Select", 0);
    run("Clear Outside");

    // --- Measure the parent ROI on the original channel ---
    selectWindow(channelTitle);
    run("Set Measurements...", roiMeasurementsOptions);
    roiManager("Select", 0);
    before = nResults;
    run("Measure");
    after = nResults;
    for (r = before; r < after; r++) {
        setResult("Channel", r, channelTitle);
        setResult("Document", r, documentLabel);
        setResult("ROI", r, "ROI_Mask");
        setResult("Scope", r, "ParentROI");
    }

    // --- Detect particles inside the restricted mask ---
    roiManager("Reset");
    selectWindow(maskTitle);
    run("Gaussian Blur...", "sigma=" + blurSigma);
    setThreshold(thresholdLow, thresholdHigh);
    setOption("BlackBackground", false);
    run("Convert to Mask");

    if (saveThresholdMask) {
        saveAs("Tiff", outputDir + documentLabel + "_C2_threshold_mask.tif");
    }

    run("Analyze Particles...", "size=" + particleSize + " circularity=" + particleCircularity + " show=Nothing add");

    if (saveParticleRois && roiManager("count") > 0) {
        roiManager("Select All");
        roiManager("Save", outputDir + "RoiSet_" + documentLabel + "_particles.zip");
    }

    // --- Measure every detected particle on the source channel ---
    selectWindow(channelTitle);
    run("Set Measurements...", roiMeasurementsOptions);
    roiTotal = roiManager("count");
    for (j = 0; j < roiTotal; j++) {
        roiManager("Select", j);
        before = nResults;
        run("Measure");
        after = nResults;
        for (r = before; r < after; r++) {
            setResult("Channel", r, channelTitle);
            setResult("Document", r, documentLabel);
            setResult("ROI", r, "ROI_" + (j + 1));
            setResult("Scope", r, "DetectedParticle");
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
