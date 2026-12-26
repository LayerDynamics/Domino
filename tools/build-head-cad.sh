#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
: "${1:?Pass external build directory}"
: "${CASROOT:=/opt/homebrew/opt/opencascade}"
mkdir -p "$1"
"${CXX:-c++}" -std=c++17 -O2 -isystem "$CASROOT/include/opencascade" "$(dirname "$0")/../mechanical/populate.cpp" -L"$CASROOT/lib" -lTKDESTEP -lTKDE -lTKXSBase -lTKBRep -lTKPrim -lTKBO -lTKBool -lTKTopAlgo -lTKMath -lTKernel -lTKG3d -lTKG2d -lTKGeomBase -lTKFillet -lTKDESTL -lTKMesh -lTKService -lTKXCAF -lTKCAF -lTKLCAF -lTKV3d -o "$1/populate"
"$1/populate" "$2" "$1" "${@:3}"
"${CXX:-c++}" -std=c++17 -O2 -isystem "$CASROOT/include/opencascade" mechanical/neck_flex.cpp -L"$CASROOT/lib" -lTKMath -lTKernel -o "$1/neck-flex"
"$1/neck-flex"
"${CXX:-c++}" -std=c++17 -O2 -isystem "$CASROOT/include/opencascade" "$(dirname "$0")/../mechanical/read_head.cpp" -L"$CASROOT/lib" -lTKDESTEP -lTKDE -lTKXSBase -lTKBRep -lTKPrim -lTKBO -lTKBool -lTKTopAlgo -lTKMath -lTKernel -lTKG3d -lTKG2d -lTKGeomBase -lTKFillet -lTKDESTL -lTKMesh -lTKService -lTKXCAF -lTKCAF -lTKLCAF -lTKV3d -o "$1/read_head"
if [[ $# == 2 ]]; then "$1/read_head" "$1/domino-p1.step"; fi
"${CXX:-c++}" -std=c++17 -O2 -isystem "$CASROOT/include/opencascade" "$(dirname "$0")/../mechanical/harness.cpp" -L"$CASROOT/lib" -lTKDESTEP -lTKDE -lTKXSBase -lTKBRep -lTKPrim -lTKBO -lTKBool -lTKTopAlgo -lTKMath -lTKernel -lTKG3d -lTKG2d -lTKGeomBase -lTKFillet -lTKDESTL -lTKMesh -lTKService -lTKXCAF -lTKCAF -lTKLCAF -lTKV3d -o "$1/harness"
"$1/harness" "$2" "$1/domino-harness.step"
"${CXX:-c++}" -O3 -std=c++17 tests/harness_clearance.cpp -o "$1/harness-clearance"
"$1/harness-clearance"
