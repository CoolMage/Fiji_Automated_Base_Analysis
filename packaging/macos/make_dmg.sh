#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
version="$(python3 -c 'from fiji_automated_analysis import __version__; print(__version__)')"
name="Fiji Automated Base Analysis"
app="dist/$name.app"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
ditto "$app" "$stage/$name.app"
ln -s /Applications "$stage/Applications"
mkdir -p release
out="release/Fiji-Automated-Base-Analysis-$version-macOS-$(uname -m).dmg"
hdiutil create -volname "$name" -srcfolder "$stage" -ov -format UDZO "$out"
hdiutil verify "$out"
