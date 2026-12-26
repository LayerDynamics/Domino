#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
: "${1:?Pass external build directory}"
: "${CASROOT:=/opt/homebrew/opt/opencascade}"
mkdir -p "$1"
"${CXX:-c++}" -std=c++17 -O2 -isystem "$CASROOT/include/opencascade" "$(dirname "$0")/../mechanical/display_access.cpp" -L"$CASROOT/lib" -lTKDESTEP -lTKDE -lTKXSBase -lTKBRep -lTKPrim -lTKBO -lTKBool -lTKTopAlgo -lTKMath -lTKernel -lTKG3d -lTKG2d -lTKGeomBase -lTKFillet -lTKDESTL -lTKMesh -lTKService -lTKXCAF -lTKCAF -lTKLCAF -lTKV3d -o "$1/display-access"
"$1/display-access" "$1/domino-r5-bench-head.step"
