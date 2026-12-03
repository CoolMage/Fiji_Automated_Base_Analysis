// Build a channel-2 MIP, crop it to a matching ROI, measure thresholded %Area, and export full particle measurements.
//
// --- Editable parameters ---
inputPath = "{img_path_fiji}";
imageDir = "{img_dir_fiji_slash}";
outputDir = "{output_dir_fiji_slash}";
measurementsDir = "{measurements_dir_fiji_slash}";
resultsPath = "{out_csv}";
documentLabel = "{document_name_raw}";
normalizedDocumentLabel = "{document_name}";
documentFilename = "{document_filename_raw}";
areaFractionResultsPath = measurementsDir + documentLabel + "_area_fraction.csv";
particleResultsPath = resultsPath;
particleRoiZipPath = outputDir + "RoiSet_" + documentLabel + "_particles.zip";
explicitRoiList = "{roi_paths_joined}";
matchingRoiIndex = 0;
targetChannelPosition = 2;
projectionMethod = "Max Intensity";
blurSigma = 2;
thresholdLow = 300;
thresholdHigh = 65535;
particleSize = "25-Infinity";
particleCircularity = "0.00-1.00";
areaMeasurementsOptions = "area area_fraction redirect=None decimal=3";
particleMeasurementsOptions = "area mean standard min max integrated median perimeter feret shape redirect=None decimal=3";
saveCroppedMip = true;
saveThresholdMask = true;
saveParticleRois = true;
batchModeEnabled = true;
closeAllWhenDone = true;
quitWhenDone = true;

continueProcessing = true;
matchingRoiName = documentLabel;

// --- Open image and build channel-2 MIP ---
if (batchModeEnabled) setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);
run("Split Channels");
imgList = getList("image.titles");

if (imgList.length < targetChannelPosition) {
    print("WARN: Requested channel index is out of range.");
    continueProcessing = false;
}

if (continueProcessing) {
    selectWindow(imgList[targetChannelPosition - 1]);
    channelTitle = getTitle();
    run("Z Project...", "projection=[" + projectionMethod + "]");
    projectedChannelTitle = getTitle();
    projectedImageId = getImageID();
}

// --- Load matching ROI(s) ---
if (continueProcessing) {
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
}

if (continueProcessing && roiManager("count") == 0) {
    print("WARN: No ROIs loaded; measurements were not written.");
    continueProcessing = false;
}

if (continueProcessing && matchingRoiIndex >= roiManager("count")) {
    print("WARN: matchingRoiIndex is out of range.");
    continueProcessing = false;
}

if (continueProcessing) {
    roiManager("Select", matchingRoiIndex);
    matchingRoiName = call("ij.plugin.frame.RoiManager.getName", matchingRoiIndex);
    if (matchingRoiName == "" || matchingRoiName == "null") matchingRoiName = documentLabel;
}

// --- Measure thresholded %Area on the projected image inside the parent ROI ---
if (continueProcessing) {
    selectImage(projectedImageId);
    roiManager("Select", matchingRoiIndex);
    setThreshold(thresholdLow, thresholdHigh);
    run("Set Measurements...", areaMeasurementsOptions);
    run("Clear Results");

    before = nResults;
    run("Measure");
    after = nResults;

    for (r = before; r < after; r++) {
        setResult("Channel", r, projectedChannelTitle);
        setResult("Document", r, documentLabel);
        setResult("ROI", r, matchingRoiName);
        setResult("Scope", r, "ThresholdedAreaFraction");
        setResult("ThresholdLow", r, thresholdLow);
        setResult("ThresholdHigh", r, thresholdHigh);
    }
    updateResults();
    saveAs("Results", areaFractionResultsPath);
    resetThreshold();
    run("Clear Results");
}

// --- Create and save the cropped working image ---
if (continueProcessing) {
    selectImage(projectedImageId);
    roiManager("Select", matchingRoiIndex);
    croppedTitle = documentLabel + "_C2_MIP_cropped";
    run("Duplicate...", "title=[" + croppedTitle + "]");
    croppedImageId = getImageID();
    croppedTitle = getTitle();
    if (croppedTitle != documentLabel + "_C2_MIP_cropped") {
        rename(documentLabel + "_C2_MIP_cropped");
        croppedTitle = getTitle();
    }

    if (selectionType() == -1) {
        run("Restore Selection");
    }
    if (selectionType() != -1) {
        setBackgroundColor(0, 0, 0);
        run("Clear Outside");
    } else {
        print("WARN: ROI selection was not preserved on the cropped image.");
        continueProcessing = false;
    }

    if (continueProcessing && saveCroppedMip) {
        saveAs("Tiff", outputDir + documentLabel + "_C2_MIP_cropped.tif");
    }
}

// --- Threshold the cropped image and detect particles ---
if (continueProcessing) {
    selectImage(croppedImageId);
    run("Duplicate...", "title=[" + documentLabel + "_C2_threshold_mask]");
    maskTitle = getTitle();
    maskImageId = getImageID();
    run("Gaussian Blur...", "sigma=" + blurSigma);
    setThreshold(thresholdLow, thresholdHigh);
    setOption("BlackBackground", false);
    run("Convert to Mask");

    if (saveThresholdMask) {
        saveAs("Tiff", outputDir + documentLabel + "_C2_threshold_mask.tif");
    }

    roiManager("Reset");
    run("Analyze Particles...", "size=" + particleSize + " circularity=" + particleCircularity + " show=Nothing add");

    if (saveParticleRois && roiManager("count") > 0) {
        roiManager("Select All");
        roiManager("Save", particleRoiZipPath);
    }
}

// --- Measure every detected particle on the cropped grayscale source image ---
if (continueProcessing) {
    if (particleResultsPath == "" || particleResultsPath == "null") {
        particleResultsPath = measurementsDir + documentLabel + "_particle_measurements.csv";
    }

    run("Clear Results");
    selectImage(croppedImageId);
    run("Set Measurements...", particleMeasurementsOptions);
    roiTotal = roiManager("count");

    for (j = 0; j < roiTotal; j++) {
        roiManager("Select", j);
        before = nResults;
        run("Measure");
        after = nResults;

        for (r = before; r < after; r++) {
            setResult("Channel", r, croppedTitle);
            setResult("Document", r, documentLabel);
            setResult("ParentROI", r, matchingRoiName);
            setResult("ParticleROI", r, "Particle_" + (j + 1));
            setResult("Scope", r, "DetectedParticle");
            setResult("ThresholdLow", r, thresholdLow);
            setResult("ThresholdHigh", r, thresholdHigh);
        }
    }
    updateResults();
    saveAs("Results", particleResultsPath);
}

if (closeAllWhenDone) run("Close All");
if (quitWhenDone) run("Quit");
