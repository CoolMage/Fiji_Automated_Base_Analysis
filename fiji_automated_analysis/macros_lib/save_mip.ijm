// Fiji Automated Base Analysis supplies the input and output paths.
output = "{out_tiff}";
if (output == "") {
    folder = "{img_dir_fiji_slash}Processed_Files";
    if (!File.isDirectory(folder)) File.makeDirectory(folder);
    folder = folder + "/MIP";
    if (!File.isDirectory(folder)) File.makeDirectory(folder);
    if (!File.isDirectory(folder)) exit("Cannot create output folder: " + folder);
    output = folder + "/{file_stem_raw}_MIP.tif";
}

setBatchMode(true);
run("Bio-Formats Macro Extensions");
Ext.openImagePlus("{img_path_fiji}");
getDimensions(w, h, channels, slices, frames);
if (slices > 1) {
    options = "projection=[Max Intensity]";
    if (frames > 1) options = options + " all";
    run("Z Project...", options);
}

// Keep both images if different inputs have the same output name.
base = substring(output, 0, lengthOf(output) - 4);
for (i = 2; File.exists(output); i++)
    output = base + "_" + i + ".tif";
saveAs("Tiff", output);
run("Close All");
run("Quit");
