#define DOMINO_BODY_LIBRARY
#include "../firmware/kinematics/head.hpp"
#include "body.cpp"
#include <BRepPrimAPI_MakeSphere.hxx>
#include <fstream>
using domino::HeadPose;
const gp_Pnt centre(15, 14, 131);
Shape orient(const Shape &s, HeadPose a) {
  check(a.valid(), "outside neck envelope");
  gp_Trsf t;
  for (auto r :
       {std::pair{gp::DX(), a.pitch}, {gp::DY(), a.roll}, {gp::DZ(), a.yaw}}) {
    gp_Trsf u;
    u.SetRotation(gp_Ax1(centre, r.first), r.second * acos(-1.) / 180);
    t.PreMultiply(u);
  }
  t.SetTranslationPart(gp_Vec(t.TranslationPart()) + gp_Vec(0, 0, -a.drop));
  return BRepBuilderAPI_Transform(s, t, true).Shape();
}
int main(int argc, char **argv) {
  try {
    check(argc == 4, "expected UNO, LCD, output");
    fs::path dir(argv[3]);
    auto fixed = body();
    auto frame = fixed.back();
    fixed.pop_back();
    auto head = fixed.back();
    fixed.pop_back();
    check(fixed.back().name == "StaticSleeve", "support mismatch");
    fixed.pop_back();
    auto guide = cut(bore(15, 14, 9, 18, 72), bore(15, 14, 8, 14, 74));
    guide = cut(guide, box(15, 31, 28, 12, 15, 24));
    auto pin = bore(15, -5, 68, 2, 8, gp::DY());
    fixed.push_back(
        {"Guide", cut(guide, bore(15, -6, 68, 2.15, 10, gp::DY())), ink});
    fixed.push_back({"TravelPin", pin, red});
    auto slide = cut(bore(15, 14, 54, 13.6, 58), bore(15, 14, 53, 10, 40));
    slide = cut(slide, box(15, 26, 53, 13, 14, 39));
    slide = cut(slide, box(15, 1, 65.6, 4.6, 10, 42.8));
    // Install through the open head from above. The ball and the slide
    // cannot both pass through the socket throat as a single piece.
    slide = cut(slide, bore(15, 14, 92, 6.15, 21));
    auto stud = add(bore(15, 14, 93, 6, 38),
                    BRepPrimAPI_MakeSphere(centre, 13.5).Shape());
    stud = add(stud, bore(15, 14, 112, 10.5, 3));
    stud = cut(stud, bore(15, 14, 92, 3.5, 58));
    // Offset cross dowel clears the central harness channel.
    auto crossHole = bore(0, 18.8, 101, 1.05, 30, gp::DX());
    auto dowel = bore(3, 18.8, 101, 1, 24, gp::DX());
    slide = cut(slide, crossHole);
    stud = cut(stud, crossHole);
    check(overlap(move(stud, 0, 0, -.25), slide) > 1, "stud seat missing");
    check(overlap(move(stud, 0, 0, .5), dowel) > .1,
          "stud pullout unrestrained");
    check(overlap(dowel, bore(15, 14, 90, 3.5, 56)) < 1e-5,
          "dowel blocks cable");
    auto seat = BRepPrimAPI_MakeSphere(centre, 13.95).Shape();
    head.shape = cut(add(head.shape, bore(15, 14, 123, 19, 8)), seat);
    auto cap = cut(bore(15, 14, 131, 19, 17), seat);
    cap = cut(cap, bore(15, 14, 130, 7, 20));
    for (int x : {-1, 1})
      for (int y : {-1, 1}) {
        auto hole = bore(15 + x * 11.6, 14 + y * 11.6, 122, 1.35, 28);
        head.shape = cut(head.shape, hole);
        cap = cut(cap, hole);
      }
    Parts upper{head, frame, {"SocketCap", cap, stone}};
    auto board = readStep(argv[1]);
    auto b = bounds(board);
    board = move(board, -81 - b.CornerMin().X(),
                 -(b.CornerMin().Y() + b.CornerMax().Y()) / 2,
                 19 - b.CornerMin().Z());
    auto lcd = move(readStep(argv[2]), 0, -38.98, 174.05);
    for (auto &part : upper)
      check(overlap(part.shape, lcd) < 1e-5, "screen collision");
    std::ofstream mass(dir / "r5-load.csv");
    mass.exceptions(std::ios::failbit | std::ios::badbit);
    mass << "part,cc,x_mm,y_mm,z_mm\n";
    auto measure = [&](std::string name, const Shape &shape) {
      GProp_GProps g;
      BRepGProp::VolumeProperties(shape, g);
      auto d = g.CentreOfMass().XYZ() - centre.XYZ();
      mass << name << "," << g.Mass() / 1000 << "," << d.X() << "," << d.Y()
           << "," << d.Z() << "\n";
    };
    for (const auto &part : upper)
      measure(part.name, part.shape);
    measure("Slide", slide);
    measure("Stud", stud);
    measure("Dowel", dowel);
    auto displayCentre =
        (bounds(lcd).CornerMin().XYZ() + bounds(lcd).CornerMax().XYZ()) * .5 -
        centre.XYZ();
    mass << "Display,0," << displayCentre.X() << "," << displayCentre.Y() << ","
         << displayCentre.Z() << "\n";
    mass.close();
    auto save = [&](HeadPose a, std::string name) {
      Parts p = fixed;
      p.push_back({"LiftSlide", move(slide, 0, 0, -a.drop), ink});
      p.push_back({"BallStud", move(stud, 0, 0, -a.drop), stone});
      p.push_back({"StudDowel", move(dowel, 0, 0, -a.drop), red});
      auto display = orient(lcd, a);
      for (auto &part : p)
        check(overlap(part.shape, display) < 1e-5, "display blocked");
      for (auto part : upper) {
        part.shape = orient(part.shape, a);
        p.push_back(part);
      }
      double height = 0;
      for (auto &part : p) {
        check(overlap(part.shape, board) < 1e-5, "board blocked");
        height = std::max(height, bounds(part.shape).CornerMax().Z());
      }
      auto path = dir / ("domino-r5-" + name + ".step");
      write(p, path);
      auto meshes = dir / name;
      fs::create_directories(meshes);
      for (const auto &part : p) {
        BRepMesh_IncrementalMesh mesh(part.shape, .08, false, .25, true);
        check(StlAPI_Writer().Write(part.shape,
                                    (meshes / (part.name + ".stl")).c_str()),
              "mesh write failed");
      }
      verify(readStep(path.c_str()), p.size(), height);
      std::cout << name << " rotation " << a.pitch << " " << a.roll << " "
                << a.yaw << " stroke " << a.drop << std::endl;
    };
    // Bound all neutral translating parts. Only the pin enters the
    // cylinder, and its complete swept slot is checked separately below.
    std::vector<Shape> spaces{bore(15, 14, 16, 13.6, 129)};
    auto prism = [&](const Shape &shape) {
      auto bb = bounds(shape);
      auto l = bb.CornerMin(), h = bb.CornerMax();
      spaces.push_back(box((l.X() + h.X()) / 2, (l.Y() + h.Y()) / 2, l.Z() - 38,
                           h.X() - l.X(), h.Y() - l.Y(), h.Z() - l.Z() + 38));
    };
    for (auto &part : upper)
      prism(part.shape);
    prism(lcd);
    for (const auto &space : spaces) {
      for (const auto &part : fixed)
        if (part.name != "TravelPin")
          check(overlap(part.shape, space) < 1e-5, "R5 translation blocked");
      check(overlap(board, space) < 1e-5, "R5 board blocked");
    }
    // Moving dowel is offset. Check even the far corner of its projection.
    check(std::hypot(12., 5.8) < 13.6, "dowel protrudes");
    auto pinPath = box(15, -1, 66, 4, 8, 42);
    check(overlap(stud, pinPath) < 1e-5 && overlap(dowel, pinPath) < 1e-5,
          "pin hits stud");
    std::cout << "neutral 38 mm stroke envelope clear\n";
    auto pass = bore(15, 14, 120, 10.6, 45);
    check(overlap(head.shape, pass) < 1e-5, "stud insertion blocked");
    check(overlap(head.shape, bore(15, 14, 120, 13.6, 45)) > 1,
          "oversize insertion missed");
    // The fixed pin and moving slot share a common vertical axis.
    check(overlap(slide, bore(15, -5, 68, 2, 8, gp::DY())) < 1e-5, "pin jam");
    check(overlap(slide, box(15, -1, 66, 4, 8, 42)) < 1e-5, "pin path blocked");
    check(overlap(orient(slide, {0, 0, 0, 5}), pin) > .01, "key failed");
    for (auto a : {HeadPose{0, 9, 0, 0},
                   {0, -9, 0, 0},
                   {0, 0, 7, 0},
                   {0, 0, -7, 0},
                   {0, 0, 0, -18},
                   {0, -4, 6, -18}}) {
      for (auto &part : upper) {
        auto tilted = orient(part.shape, a);
        check(bounds(tilted).CornerMin().Z() > 100, "tilted torso clearance");
        check(overlap(tilted, stud) < 1e-5 && overlap(tilted, slide) < 1e-5,
              "pivot blocked");
      }
    }
    save({0, 6, -4, 18}, "look");
    save({38, 0, 0, 0}, "sleep");
    save({0, 0, 0, 0}, "home");
    check(overlap(pin, move(slide, 0, 0, -39)) > .01 &&
              overlap(pin, move(slide, 0, 0, 1)) > .01,
          "travel stops missed");
    std::cout << "overtravel rejected\n";
  } catch (const std::exception &e) {
    std::cerr << e.what() << std::endl;
    return 1;
  }
}
