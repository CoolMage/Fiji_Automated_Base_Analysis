// Split a multichannel image and save each channel as a TIFF inside a dedicated output folder.
//
// --- Editable parameters ---
inputPath = "{img_path_fiji}";
outputDir = "{output_dir_fiji_slash}{file_stem}";
outputStem = "{file_stem}";
batchModeEnabled = true;
closeAllWhenDone = true;
quitWhenDone = true;

// --- Open image ---
if (batchModeEnabled) setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus(inputPath);

// --- Split and save channels ---
run("Split Channels");
imgList = getList("image.titles");

if (!File.exists(outputDir)) File.makeDirectory(outputDir);

for (i = 0; i < imgList.length; i++) {
    selectWindow(imgList[i]);
    saveAs("Tiff", outputDir + "/" + outputStem + "_ch" + (i + 1) + ".tif");
}

if (closeAllWhenDone) run("Close All");
if (quitWhenDone) run("Quit");
