// Open the exported STEP in a fresh process and compare per-product solid
// counts.
#define DOMINO_BODY_LIBRARY
#include "body.cpp"
int main(int argc, char **argv) {
  check(argc == 2 || argc == 3,
        "pass STEP path and optional external mesh folder");
  STEPControl_Reader r;
  check(r.ReadFile(argv[1]) == IFSelect_RetDone, "STEP load failed");
  const int expected[] = {1, 1,  1, 1,  1,  1,   1, 1,    1,   1,
                          1, 1,  1, 1,  1,  1,   1, 1,    590, 83,
                          8, 83, 8, 32, 16, 308, 1, 2689, 1,   1};
  check(r.NbRootsForTransfer() == 30, "unexpected part count");
  int total = 0;
  for (int k = 1; k <= 30; k++) {
    check(r.TransferRoot(k), "transfer failed");
    auto s = r.Shape(r.NbShapes());
    int n = 0;
    for (TopExp_Explorer i(s, TopAbs_SOLID); i.More(); i.Next())
      ++n;
    check(n == expected[k - 1], "unexpected solid count");
    if (k == 17 || k >= 29) {
      check(BRepCheck_Analyzer(s).IsValid(), "invalid shell or wire");
      std::cout << "volume " << volume(s) << " mm3 ";
    }
    std::cout << k << " " << n << " solids" << std::endl;
    total += n;
    if (argc == 3) {
      BRepMesh_IncrementalMesh mesh(s, .12, false, .38, false);
      auto file = fs::path(argv[2]) / ("part" + std::to_string(k) + ".stl");
      check(StlAPI_Writer().Write(s, file.c_str()), "mesh failed");
    }
  }
  std::cout << total
            << " solids, display and camera through neck power leads imported"
            << std::endl;
}
