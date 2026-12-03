// Create a three-channel composite max-intensity projection and save its channels separately.
//
// Channel mapping:
// - 3-channel input: source C1 -> blue, C2 -> green, C3 -> red
// - 4-channel input: source C2 is removed, then C1 -> blue, C3 -> green, C4 -> red
//
// --- Editable parameters ---
inputPath = "{img_path_fiji}";
outputDir = "{output_dir_fiji_slash}";
fallbackOutputDir = "{img_dir_fiji_slash}";
outputStem = "{file_stem}";
outputSuffix = "_MIP_RGB";
blueSuffix = "_MIP_Blue";
greenSuffix = "_MIP_Green";
redSuffix = "_MIP_Red";
projectionMethod = "Max Intensity";
batchModeEnabled = true;
closeAllWhenDone = true;
quitWhenDone = true;

continueProcessing = true;

// --- Create a dedicated output folder for this input file ---
if (outputDir == "" || outputDir == "null" || outputDir == "/") {
    outputDir = fallbackOutputDir;
}
fileOutputDir = outputDir + outputStem + outputSuffix;
if (!File.exists(fileOutputDir)) File.makeDirectory(fileOutputDir);

// --- Open image and validate channel count ---
if (batchModeEnabled) setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);
originalTitle = getTitle();
getDimensions(imageWidth, imageHeight, channelCount, sliceCount, frameCount);

if (channelCount != 3 && channelCount != 4) {
    print(
        "WARN: Expected a 3- or 4-channel image, but found "
        + channelCount + " channel(s): " + inputPath
    );
    continueProcessing = false;
}

// For four-channel images, retain source channels C1, C3, and C4.
if (continueProcessing && channelCount == 4) {
    run("Arrange Channels...", "new=134");
}

if (continueProcessing) {
    // Project along Z while preserving the three selected channels.
    run("Z Project...", "projection=[" + projectionMethod + "]");
    projectionTitle = getTitle();

    selectWindow(originalTitle);
    run("Close");
    selectWindow(projectionTitle);

    // Split projected channels, then map source order to B, G, R.
    run("Split Channels");
    projectedChannels = getList("image.titles");

    if (projectedChannels.length != 3) {
        print(
            "WARN: Expected three projected channel images, but found "
            + projectedChannels.length + "."
        );
        continueProcessing = false;
    }
}

if (continueProcessing) {
    blueSource = projectedChannels[0];
    greenSource = projectedChannels[1];
    redSource = projectedChannels[2];

    // Save each projected source channel as its own TIFF with the assigned LUT.
    selectWindow(blueSource);
    run("Blue");
    saveAs("Tiff", fileOutputDir + "/" + outputStem + blueSuffix + ".tif");
    blueSource = getTitle();

    selectWindow(greenSource);
    run("Green");
    saveAs("Tiff", fileOutputDir + "/" + outputStem + greenSuffix + ".tif");
    greenSource = getTitle();

    selectWindow(redSource);
    run("Red");
    saveAs("Tiff", fileOutputDir + "/" + outputStem + redSuffix + ".tif");
    redSource = getTitle();

    // "create" keeps the result as a three-channel composite instead of flattening it to RGB.
    run(
        "Merge Channels...",
        "c1=[" + blueSource + "] "
        + "c2=[" + greenSource + "] "
        + "c3=[" + redSource + "] create"
    );

    // Preserve source order C1=blue, C2=green, C3=red and display all channels together.
    Stack.setChannel(1);
    run("Blue");
    Stack.setChannel(2);
    run("Green");
    Stack.setChannel(3);
    run("Red");
    Stack.setDisplayMode("composite");
    rename(outputStem + outputSuffix);

    saveAs("Tiff", fileOutputDir + "/" + outputStem + outputSuffix + ".tif");
}

if (closeAllWhenDone) run("Close All");
if (quitWhenDone) run("Quit");
