#define DOMINO_BODY_LIBRARY
#include "body.cpp"
int main(int argc, char **argv) {
  check(argc == 2, "pass output STEP path");
  auto p = readStep("mechanical/domino-r5-home.step");
  Shape head;
  for (TopExp_Explorer i(p, TopAbs_SOLID); i.More(); i.Next()) {
    auto b = bounds(i.Current());
    auto w = b.CornerMax().X() - b.CornerMin().X();
    if (std::abs(w - 152) < .01 && std::abs(b.CornerMax().Z() - 225) < .01) {
      check(head.IsNull(), "ambiguous head");
      head = i.Current();
    }
  }
  check(!head.IsNull(), "missing R5 head");
  for (int sign : {1, -1}) {
    const double y = sign == 1 ? -29.85 : -31.75,
                 z = sign == 1 ? 168.55 : 146.05;
    auto probe = [&](double reach, double depth, double height) {
      return box(sign * (61 + reach / 2), y, z - height / 2, reach, depth,
                 height);
    };
    head = cut(head, probe(24, sign == 1 ? 13 : 10, sign == 1 ? 24 : 15));
    for (int full : {0, 1}) {
      double l = 0, h = 18;
      auto clear = [&](double r) {
        return overlap(p, probe(r, full ? (sign == 1 ? 5.5 : 3.5) : .1,
                                full ? (sign == 1 ? 15 : 7.5) : .1)) < 1e-7;
      };
      check(clear(3) && !clear(18), "probe insensitive");
      for (int n = 0; n < 12; n++) {
        double m = (l + h) / 2;
        if (clear(m))
          l = m;
        else
          h = m;
      }
      std::cout << (sign == 1 ? "HDMI" : "USB") << (full ? " face" : " centre")
                << " clearance " << l << " mm; 18 mm blocked\n";
    }
  }
  write({{"DisplayBenchHead", head, cream}}, argv[1]);
  auto saved = readStep(argv[1]);
  verify(saved, 1, 102);
  for (int sign : {1, -1}) {
    double y = sign == 1 ? -29.85 : -31.75, z = sign == 1 ? 168.55 : 146.05;
    auto opening = box(sign * 73, y, z - (sign == 1 ? 11 : 6.5), 24,
                       sign == 1 ? 11 : 8, sign == 1 ? 22 : 13);
    check(overlap(saved, opening) < 1e-5, "port blocked");
    check(overlap(saved, move(opening, 0, 0, 3)) > 1, "edge control missed");
    std::cout << (sign == 1 ? "HDMI" : "USB")
              << " access clear; shifted gauge blocked\n";
  }
}
