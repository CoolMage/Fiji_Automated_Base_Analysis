// Create a max-intensity projection, then measure the full image area in every channel.
//
// --- Editable parameters ---
inputPath = "{img_path_fiji}";
mipPath = "{output_dir_fiji_slash}{file_stem}_MIP";
resultsPath = "{out_csv}";
documentLabel = "{document_name_raw}";
outputStem = "{file_stem}";
projectionMethod = "Max Intensity";
measurementsOptions = "area mean min max std integrated redirect=None decimal=3";
saveMipImage = true;
batchModeEnabled = true;
closeAllWhenDone = true;
quitWhenDone = true;

// --- Open image and build MIP ---
if (batchModeEnabled) setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);
originalTitle = getTitle();
run("Z Project...", "projection=[" + projectionMethod + "]");
selectWindow(originalTitle);
run("Close");
rename(outputStem + "_MIP");

if (saveMipImage) saveAs("Tiff", mipPath);

// --- Split and measure each channel ---
run("Split Channels");
imgList = getList("image.titles");
run("Set Measurements...", measurementsOptions);
run("Select None");

for (i = 0; i < imgList.length; i++) {
    selectWindow(imgList[i]);
    channelTitle = getTitle();
    before = nResults;
    run("Measure");
    after = nResults;
    for (r = before; r < after; r++) {
        setResult("Channel", r, channelTitle);
        setResult("Document", r, documentLabel);
        setResult("Scope", r, "FullImageAfterMIP");
    }
    updateResults();
}

if (resultsPath == "" || resultsPath == "null") {
    print("WARN: resultsPath is empty; measurements were not written to disk.");
} else {
    saveAs("Results", resultsPath);
}

if (closeAllWhenDone) run("Close All");
if (quitWhenDone) run("Quit");
