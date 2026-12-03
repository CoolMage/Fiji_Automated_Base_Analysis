// Extract channel 2, create a MIP, apply brightness/contrast settings, and save the adjusted result as a TIFF file.
//
// --- Editable parameters ---
inputPath = "{img_path_fiji}";
outputDir = "{output_dir_fiji_slash}";
fallbackOutputDir = "{img_dir_fiji_slash}";
outputStem = "{file_stem}";
targetChannelPosition = 2;
projectionMethod = "Max Intensity";
displayMin = 0;
displayMax = 5000;
resetDisplayRangeFirst = true;
applyBrightnessContrastToPixels = true;
convertTo8Bit = false;
outputSuffix = "_C2_MIP_adjusted";
batchModeEnabled = true;
closeAllWhenDone = true;
quitWhenDone = true;

continueProcessing = true;

// --- Open image ---
if (batchModeEnabled) setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);

if (outputDir == "" || outputDir == "null" || outputDir == "/") {
    outputDir = fallbackOutputDir;
}
if (!File.exists(outputDir)) File.makeDirectory(outputDir);

// --- Select the requested channel ---
run("Split Channels");
imgList = getList("image.titles");
if (imgList.length < targetChannelPosition) {
    print("WARN: Requested channel index is out of range.");
    continueProcessing = false;
}

if (continueProcessing) {
    selectWindow(imgList[targetChannelPosition - 1]);
    run("Z Project...", "projection=[" + projectionMethod + "]");
    rename(outputStem + outputSuffix);

    // --- Apply brightness/contrast to the channel-2 projection ---
    if (resetDisplayRangeFirst) {
        resetMinAndMax();
    }
    setMinAndMax(displayMin, displayMax);
    if (applyBrightnessContrastToPixels) {
        run("Apply LUT");
    }

    if (convertTo8Bit) {
        run("8-bit");
    }

    saveAs("Tiff", outputDir + outputStem + outputSuffix + ".tif");
}

if (closeAllWhenDone) run("Close All");
if (quitWhenDone) run("Quit");
