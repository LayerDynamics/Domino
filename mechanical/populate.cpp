// P1 packaging assembly, millimetres. Requires the real vendor STEP files.
#define DOMINO_BODY_LIBRARY
#include "body.cpp"
#include <BRepPrimAPI_MakeTorus.hxx>
#include <BRepTools.hxx>
#include <fstream>
#include <iomanip>
namespace {
Shape turn(Shape s, gp_Dir axis, double deg) {
  gp_Trsf t;
  t.SetRotation(gp_Ax1(gp::Origin(), axis), deg * acos(-1.) / 180);
  return BRepBuilderAPI_Transform(s, t, false).Shape();
}
Shape load(fs::path path) {
  Shape s;
  BRep_Builder b;
  if (fs::exists(path.string() + ".brep")) {
    check(BRepTools::Read(s, (path.string() + ".brep").c_str(), b), "cache");
  } else
    s = readStep(path.c_str());
  return s;
}
Shape envelope(Shape s) {
  auto b = bounds(s);
  auto l = b.CornerMin(), h = b.CornerMax();
  return box((h.X() + l.X()) / 2, (h.Y() + l.Y()) / 2, l.Z(), h.X() - l.X(),
             h.Y() - l.Y(), h.Z() - l.Z());
}
int count(Shape s) {
  int n = 0;
  for (TopExp_Explorer i(s, TopAbs_SOLID); i.More(); i.Next())
    ++n;
  return n;
}
Shape shell(Shape old) {
  auto lower = cut(old, box(0, 0, 141, 200, 200, 150));
  auto top =
      cut(box(0, 0, 140, 188, 86, 110, 7), box(0, 0, 143, 182, 80, 104, 4));
  top = cut(top, box(0, 0, 138, 146, 80, 12));
  top = cut(top, box(0, -40, 130, 125, 34, 90));
  auto h = add(lower, top);
  // Open the shoulder for the lower display connector.
  h = cut(h, box(0, -32, 139, 171, 15, 12));
  for (int x : {-67, 67})
    for (int z : {147, 201}) {
      h = add(h, bore(x, -43, z, 3.6, 8, gp::DY()));
      h = cut(h, bore(x, -54, z, 1.7, 24, gp::DY()));
    }
  for (int x : {-63, 63})
    h = cut(h, bore(x, -46, 235, 2.4, 12, gp::DY()));
  h = cut(h, bore(0, -46, 231.7, 8, 12, gp::DY()));
  h = cut(h, box(-33, -41, 228, 14, 10, 14));
  h = cut(h, box(33, -41, 233, 12, 10, 9));
  for (int x : {-1, 1})
    for (int j = -3; j <= 3; j++)
      h = cut(h, box(92 * x, 9, 179 + j * 3.4, 10, 15, 1.65));
  for (int x = -6; x <= 6; x++)
    h = cut(h, box(6 * x, 42, 166, 2.8, 10, 33));
  return h;
}
// Coordinates in YZ plane. The rolling U takes up 38 mm with 19 mm of rise.
Shape lead(double x, double drop) {
  const double r = .75, z = 182 - drop / 2;
  auto line = bore(x, 22, 39, r, 23, gp::DY());
  auto bend = [&](double y, double h, double radius, gp_Dir start,
                  double angle) {
    return BRepPrimAPI_MakeTorus(gp_Ax2({x, y, h}, gp::DX(), start), radius, r,
                                 angle)
        .Shape();
  };
  line = add(line, bend(22, 47, 8, -gp::DY(), M_PI / 2));
  line = add(line, bore(x, 14, 47, r, z - 47));
  line = add(line, bend(-4, z, 18, gp::DY(), M_PI));
  // D24V90F5 input barrels, viewed from component side. Insulation stops
  // 0.43 mm before the PCB. Solder tails are deliberately omitted.
  double terminal = (x > 15 ? 163.70 : 158.70) - drop;
  line = add(line, bore(x, -22, terminal + 9, r, z - terminal - 9));
  auto a = BRepPrimAPI_MakeTorus(
               gp_Ax2({x + 9, -22, terminal + 9}, -gp::DY(), -gp::DX()), 9, r,
               M_PI / 2)
               .Shape();
  line = add(line, a);
  double radius = 33.04 - (x + 9);
  auto b = BRepPrimAPI_MakeTorus(
               gp_Ax2({x + 9, -22 + radius, terminal}, gp::DZ(), -gp::DY()),
               radius, r, M_PI / 2)
               .Shape();
  line = add(line, b);
  return add(line,
             bore(33.04, -22 + radius, terminal, r, 13 - radius, gp::DY()));
}
} // namespace
int main(int argc, char **argv) {
  try {
    check(argc >= 3, "pass STEP folder and output folder");
    fs::path src(argv[1]), out(argv[2]);
    fs::create_directories(out);
    auto base = readStep("mechanical/domino-r5-home.step");
    Parts parts;
    Shape h;
    int id = 0;
    for (TopExp_Explorer e(base, TopAbs_SOLID); e.More(); e.Next()) {
      auto s = e.Current();
      auto b = bounds(s);
      auto l = b.CornerMin(), u = b.CornerMax();
      if (std::abs(u.Z() - 225) < .01) {
        h = shell(s);
        continue;
      }
      std::string name = std::abs(u.Z() - 223) < .01
                             ? "Cartridge"
                             : "R5_" + std::to_string(++id);
      parts.push_back({name, s, u.Z() > 120 ? ink : stone});
    }
    check(!h.IsNull() && count(h) == 1 && BRepCheck_Analyzer(h).IsValid(),
          "shell invalid");
    parts.push_back({"P1_shell", h, cream});
    auto fixed = parts.size();
    Parts guards = parts;
    auto cad = [&](std::string id) { return load(src / (id + ".step")); };
    auto addPart = [&](std::string n, Shape s, unsigned c) {
      std::cout << n << " " << count(s) << " solids" << std::endl;
      auto test = n == "Waveshare_H_V4" ? s : envelope(s);
      auto bb = bounds(test);
      auto l = bb.CornerMin(), u = bb.CornerMax();
      std::cout << "box " << l.X() << " " << l.Y() << " " << l.Z() << " / "
                << u.X() << " " << u.Y() << " " << u.Z() << std::endl;
      for (auto &p : guards) {
        if (bounds(p.shape).IsOut(bounds(test)))
          continue;
        double v = overlap(p.shape, test);
        if (v > 1e-4) {
          for (auto e : {test, BRepAlgoAPI_Common(p.shape, test).Shape()}) {
            auto bb = bounds(e);
            auto l = bb.CornerMin(), u = bb.CornerMax();
            std::cerr << l.X() << "," << l.Y() << "," << l.Z() << ".." << u.X()
                      << "," << u.Y() << "," << u.Z() << std::endl;
          }
          std::cerr << n << " hits " << p.name << " by " << v << std::endl;
          throw std::runtime_error("collision");
        }
      }
      guards.push_back({n, n == "D24V90F5" ? s : test, c});
      parts.push_back({n, s, c});
    };
    constexpr unsigned green = 0x228260, blue = 0x206798;
    addPart("Waveshare_H_V4", move(cad("display"), 0, -38.98, 174.05),
            0x19353f);
    addPart("Camera_Module_3_Standard",
            move(turn(turn(cad("camera"), gp::DX(), -90), gp::DY(), 180), 14.4,
                 -32, 219.2),
            green);
    for (int i : {-1, 1}) {
      std::string suffix = i < 0 ? "_L" : "_R";
      addPart(
          "ICS43434" + suffix,
          move(turn(cad("6049"), gp::DX(), -90), i * 63 - 8.255, -39, 242.82),
          blue);
      addPart("Oval8ohm" + suffix,
              move(turn(turn(cad("3923"), gp::DX(), 90), gp::DZ(), -90 * i),
                   i * 90, 9, 180),
              ink);
    }
    addPart("VL53L4CD",
            move(turn(cad("5396"), gp::DX(), 90), -45.7, -34.5, 226.11), blue);
    addPart("VEML7700",
            move(turn(cad("5378"), gp::DZ(), 180), 45.7, -21.5, 234), blue);
    addPart("Dual_MAX98357A",
            move(turn(cad("6513"), gp::DX(), 90), -51, -4, 151), blue);
    addPart("D24V90F5", move(turn(cad("buck"), gp::DX(), 90), 30.5, -7, 151),
            0xb95839);
    addPart("Pi5", move(turn(cad("pi"), gp::DX(), -90), -43, 19, 211), green);
    // Prepare mounting lands separately so envelope screening stays
    // conservative. Check real solids at each seat, including components above
    // board level.
    auto seats = h;
    auto seat = [&](std::string label, Shape item) {
      auto bb = bounds(item);
      check(overlap(seats, item) > .001, "unattached mounting land");
      for (size_t j = fixed; j < parts.size(); j++) {
        if (bounds(guards[j].shape).IsOut(bb))
          continue;
        for (TopExp_Explorer it(parts[j].shape, TopAbs_SOLID); it.More();
             it.Next()) {
          Bnd_Box coarse;
          BRepBndLib::Add(it.Current(), coarse);
          if (coarse.IsOut(bb))
            continue;
          if (overlap(item, it.Current()) > 1e-5)
            throw std::runtime_error(label + " mounting land hits " +
                                     parts[j].name);
        }
      }
      seats = add(seats, item);
    };
    auto post = [&](std::string name, double x, double y, double z,
                    double length, gp_Dir axis, double radius, double pilot) {
      auto rod = bore(x, y, z, radius, length, axis);
      auto start = gp_Pnt(x, y, z).Translated(-gp_Vec(axis));
      auto hole =
          bore(start.X(), start.Y(), start.Z(), pilot, length + 1.5, axis);
      seat(name, cut(rod, hole));
      seats = cut(seats, hole);
    };
    for (int side : {-1, 1}) {
      for (double x : {-5.715, 5.715})
        post("mic", 63 * side + x, -40.5, 232.66, 1.42, gp::DY(), 1.95, .85);
      post("ToF", -33 + side * 10.16, -40.5, 241.35, 4.42, gp::DY(), 2.1, .85);
      post("light", 33 + side * 10.16, -24.04, 247.6, 12.02, -gp::DZ(), 2.15,
           .85);
      // perimeter adhesive lands leave the diaphragm and vents unobstructed
      for (int row : {-1, 1})
        seat("speaker",
             box(side * 90.78, 9, 180 + row * 13.45 - 1, 1.14, 11, 2));
    }
    for (double x : {-.1, 12.4})
      post("camera", x, -40.5, 242.2, 7.79, gp::DY(), 1.7, .8);
    post("camera", 12.4, -40.5, 221.2, 7.79, gp::DY(), 1.7, .8);
    for (double x : {-39.5, 18.5})
      for (double z : {158.5, 207.5})
        post("Pi", x, 40.5, z, 20.18, -gp::DY(), 2.4, 1.05);
    seat("amp support",
         cut(box(-57, 2, 150, 69, 3, 21), box(-90, 2, 161, 22, 6, 20)));
    seat("power support",
         cut(box(59.5, 2, 150, 64, 3, 22), box(90, 2, 161, 22, 6, 20)));
    for (double x : {-48.46, -28.14})
      for (double z : {153.54, 167.51})
        post("amp", x, 1, z, 4.65, -gp::DY(), 1.75, .85);
    for (double x : {33.04, 68.6})
      for (double z : {153.54, 168.78})
        post("buck", x, 1, z, 7.99, -gp::DY(), 1.98, .8);
    check(overlap(seats, box(33, -42, 235.57, 7, 6, 2.5)) < 1e-5,
          "light aperture blocked");
    check(overlap(seats, box(33, -42, 232.07, 7, 6, 2.5)) > 1,
          "lowered light package missed");
    check(count(seats) == 1 && BRepCheck_Analyzer(seats).IsValid(),
          "seat topology");
    std::cout << "mounting lands and corrected light aperture clear"
              << std::endl;
    h = seats;
    parts[fixed - 1].shape = guards[fixed - 1].shape = seats;
    for (int i : {-1, 1}) {
      auto wire = lead(15 + i, 0);
      check(count(wire) == 1 && BRepCheck_Analyzer(wire).IsValid(),
            "wire invalid");
      for (auto &p : guards)
        if (overlap(p.shape, wire) > 1e-5 || overlap(wire, p.shape) > 1e-5)
          throw std::runtime_error("wire hits " + p.name);
      guards.push_back({"power", wire, ink});
      parts.push_back({i > 0 ? "DC_return" : "DC_feed", wire,
                       i > 0 ? 0x262329u : 0xe24126u});
    }
    std::cout << "neck clear" << std::endl;
    for (double drop : {0., 19., 38.}) {
      for (int side : {-1, 1}) {
        auto cable = lead(15 + side, drop);
        for (size_t j = 0; j < guards.size() - 2; j++) {
          auto &g = guards[j];
          auto bb = bounds(g.shape);
          bool moves = j >= fixed - 1 || bb.CornerMin().Z() > 50;
          // Travel pin stays with the fixed guide, even when fully nested.
          if (bb.CornerMin().Z() > 65 && bb.CornerMax().Z() < 71)
            moves = false;
          if (overlap(cable, moves ? move(g.shape, 0, 0, -drop) : g.shape) >
              1e-5)
            throw std::runtime_error("harness hits " + g.name);
        }
        std::cout << "lead at " << drop
                  << " mm: " << volume(cable) / (.75 * .75 * M_PI) << " mm"
                  << std::endl;
      }
    }
    auto chest = parts.front().shape;
    for (auto &part : Parts{{"shell", h, cream}, parts[14]}) {
      check(overlap(chest, move(part.shape, 0, 0, -38)) < 1e-5, "nested wall");
    }
    check(overlap(chest, move(h, 0, 0, -44)) > 1,
          "sleep collision control failed");
    check(overlap(parts[12].shape, bore(15, 14, 93, 4, 51)) > 1,
          "oversize cable missed");
    check(overlap(h, box(72, -29.85, 158.55, 22, 10, 20)) < 1e-5,
          "HDMI blocked");
    check(overlap(h, box(-72, -31.75, 142.05, 22, 6, 8)) < 1e-5, "USB blocked");
    std::cout << "nested clear, oversize cable collision and shoulder "
                 "collision detected, HDMI and USB gauges clear"
              << std::endl;
    if (argc == 4)
      return 0;
    write(parts, out / "domino-p1.step");
    return 0;
  } catch (std::exception &e) {
    std::cerr << e.what() << std::endl;
    return 1;
  }
}
