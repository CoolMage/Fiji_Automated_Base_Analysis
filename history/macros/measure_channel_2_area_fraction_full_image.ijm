// Measure the second channel over the full image and record area-fraction metrics.
//
// --- Editable parameters ---
inputPath = "{img_path_fiji}";
resultsPath = "{out_csv}";
documentLabel = "{document_name_raw}";
targetChannelPosition = 2;
measurementsOptions = "area mean standard min integrated median area_fraction redirect=None decimal=3";
batchModeEnabled = true;
closeAllWhenDone = true;
quitWhenDone = true;

continueProcessing = true;

// --- Open image ---
if (batchModeEnabled) setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);

// --- Select the requested channel ---
run("Split Channels");
imgList = getList("image.titles");
if (imgList.length < targetChannelPosition) {
    print("WARN: Requested channel index is out of range.");
    continueProcessing = false;
}

if (continueProcessing) {
    selectWindow(imgList[targetChannelPosition - 1]);
    channelTitle = getTitle();

    run("Set Measurements...", measurementsOptions);
    before = nResults;
    run("Measure");
    after = nResults;

    for (r = before; r < after; r++) {
        setResult("Channel", r, channelTitle);
        setResult("Document", r, documentLabel);
        setResult("Scope", r, "FullImageChannel" + targetChannelPosition);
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
