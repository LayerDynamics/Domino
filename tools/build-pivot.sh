#!/bin/sh
# Usage: tools/build-pivot.sh "/path/to/UNO Q simplified.stp" "5inch HDMI LCD (H) V4.stp" output-directory
set -eu
: "${1:?Pass Arduino simplified STEP model}"
: "${2:?Pass Waveshare H V4 STEP model}"
: "${3:?Pass a build output directory}"
: "${CASROOT:=/opt/homebrew/opt/opencascade}"
mkdir -p "$3"
"${CXX:-c++}" -std=c++17 -O2 -isystem "$CASROOT/include/opencascade" "$(dirname "$0")/../mechanical/pivot.cpp" -L"$CASROOT/lib" -lTKDESTEP -lTKDE -lTKXSBase -lTKBRep -lTKPrim -lTKBO -lTKBool -lTKTopAlgo -lTKMath -lTKernel -lTKG3d -lTKG2d -lTKGeomBase -lTKFillet -lTKDESTL -lTKMesh -lTKService -lTKXCAF -lTKCAF -lTKLCAF -lTKV3d -o "$3/domino-pivot"
"$3/domino-pivot" "$1" "$2" "$3"
