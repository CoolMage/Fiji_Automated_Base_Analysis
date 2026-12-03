// Create a max-intensity projection, load matching ROI files, and measure each ROI in every channel.
//
// --- Editable parameters ---
inputPath = "{img_path_fiji}";
imageDir = "{img_dir_fiji_slash}";
resultsPath = "{out_csv}";
documentLabel = "{document_name_raw}";
normalizedDocumentLabel = "{document_name}";
documentFilename = "{document_filename_raw}";
explicitRoiList = "{roi_paths_joined}";
projectionMethod = "Max Intensity";
measurementsOptions = "area mean standard min integrated median area_fraction redirect=None decimal=3";
saveMipImage = false;
mipPath = "{output_dir_fiji_slash}{file_stem}_MIP";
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
selectWindow(originalTitle);
run("Close");
rename("{file_stem}_MIP");

if (saveMipImage) saveAs("Tiff", mipPath);

// --- Load matching ROI(s) ---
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
    print("WARN: No ROIs loaded; measurements were not written.");
    continueProcessing = false;
}

if (continueProcessing) {
    run("Select None");

    // --- Split and measure each ROI in every channel ---
    run("Split Channels");
    imgList = getList("image.titles");
    run("Set Measurements...", measurementsOptions);

    for (i = 0; i < imgList.length; i++) {
        selectWindow(imgList[i]);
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
        }

        updateResults();
    }

    if (resultsPath == "" || resultsPath == "null") {
        print("WARN: resultsPath is empty; measurements were not written to disk.");
    } else {
        saveAs("Results", resultsPath);
    }
}

if (closeAllWhenDone) run("Close All");
if (quitWhenDone) run("Quit");
