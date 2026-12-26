// Domino reference body R4. Units mm. +Z up, -Y towards the user.
#include <BRepBndLib.hxx>
#include <Bnd_Box.hxx>
#include <Quantity_Color.hxx>
#include <STEPControl_Reader.hxx>

#include <TopExp_Explorer.hxx>
#include <TopoDS.hxx>
#include <iostream>
#include <stdexcept>
using Shape = TopoDS_Shape;
void check(bool ok, const char *why) {
  if (!ok)
    throw std::runtime_error(why);
}
Shape readStep(const char *path) {
  STEPControl_Reader reader;
  check(reader.ReadFile(path) == IFSelect_RetDone && reader.TransferRoots() > 0,
        "STEP import failed");
  return reader.OneShape();
}
Bnd_Box bounds(const Shape &s) {
  Bnd_Box b;
  BRepBndLib::AddOptimal(s, b, false, false);
  return b;
}
#include <BRepAlgoAPI_Common.hxx>
#include <BRepAlgoAPI_Cut.hxx>
#include <BRepAlgoAPI_Fuse.hxx>
#include <BRepBuilderAPI_Transform.hxx>
#include <BRepCheck_Analyzer.hxx>
#include <BRepFilletAPI_MakeFillet.hxx>
#include <BRepGProp.hxx>
#include <BRepMesh_IncrementalMesh.hxx>
#include <BRepPrimAPI_MakeBox.hxx>
#include <BRepPrimAPI_MakeCylinder.hxx>
#include <GProp_GProps.hxx>
#include <STEPCAFControl_Writer.hxx>
#include <StlAPI_Writer.hxx>
#include <TDataStd_Name.hxx>
#include <TDocStd_Document.hxx>
#include <XCAFDoc_ColorTool.hxx>
#include <XCAFDoc_DocumentTool.hxx>
#include <XCAFDoc_ShapeTool.hxx>
#include <filesystem>
#include <vector>
namespace fs = std::filesystem;
struct Part {
  std::string name;
  Shape shape;
  unsigned rgb;
};
using Parts = std::vector<Part>;
Shape box(double x, double y, double z, double w, double d, double h,
          double r = 0) {
  Shape a = BRepPrimAPI_MakeBox(gp_Pnt(x - w / 2, y - d / 2, z), w, d, h);
  if (!r)
    return a;
  BRepFilletAPI_MakeFillet f(a);
  for (TopExp_Explorer it(a, TopAbs_EDGE); it.More(); it.Next())
    f.Add(r, TopoDS::Edge(it.Current()));
  return f.Shape();
}
Shape bore(double x, double y, double z, double radius, double length,
           gp_Dir dir = gp::DZ()) {
  return BRepPrimAPI_MakeCylinder(gp_Ax2({x, y, z}, dir), radius, length);
}
Shape cut(const Shape &a, const Shape &b) {
  return BRepAlgoAPI_Cut(a, b).Shape();
}
Shape add(const Shape &a, const Shape &b) {
  return BRepAlgoAPI_Fuse(a, b).Shape();
}
Shape move(const Shape &a, double x, double y, double z) {
  gp_Trsf t;
  t.SetTranslation({x, y, z});
  return BRepBuilderAPI_Transform(a, t, true).Shape();
}
double volume(const Shape &s) {
  GProp_GProps g;
  BRepGProp::VolumeProperties(s, g);
  return g.Mass();
}
double overlap(const Shape &a, const Shape &b) {
  if (bounds(a).IsOut(bounds(b)))
    return 0;
  BRepAlgoAPI_Common op(a, b);
  check(op.IsDone(), "boolean failed");
  return volume(op.Shape());
}
constexpr unsigned cream = 0xe6d8b7, stone = 0xbcb094, ink = 0x293a3b,
                   red = 0xe56836;
Parts body(bool sleep = false, bool maker = false) {
  Parts p;
  // Deep hollow torso. Top pocket takes the head footprint, not a moving
  // linkage.
  constexpr int aperture = 66, drawerWidth = 90, holeSpacing = 39;
  constexpr double clearanceRadius = 1.7;
  auto base =
      cut(box(0, 0, 5, 172, 126, 95, 10), box(0, 0, 9, 165, 119, 87, 7));
  base = cut(base, box(0, -2, 80, 156, 96, 25));
  base = cut(base, box(0, -61, 22, 141, 14, 42));
  base = cut(base, box(-83, 0, 14, 16, aperture, 35));
  base = cut(base, box(0, 61, 32, 76, 12, 20));
  for (int i = -4; i <= 4; i++)
    base = cut(base, box(84, i * 7, 25, 12, 3, 28));
  for (int x : {-48, 0, 48})
    for (int z : {17, 69})
      base = cut(base, bore(x, -70, z, 1.7, 14, gp::DY()));
  p.push_back({"Chassis", base, cream});
  for (int x : {-65, 65})
    for (int y : {-43, 43})
      p.push_back({"Pad" + std::to_string(p.size()), bore(x, y, 0, 9, 5), ink});
  // Three 48 mm pitches sharing a clear opening for a full-width maker panel.
  if (maker) {
    auto plate = box(0, -65, 13, 143, 4, 60, 1.6);
    for (int x : {-48, 0, 48})
      for (int z : {17, 69})
        plate = cut(plate, bore(x, -70, z, 1.7, 14, gp::DY()));
    p.push_back({"MakerPlate", plate, stone});
  } else
    for (int x : {-48, 0, 48}) {
      auto panel = box(x, -65, 13, 47, 4, 60, 1.6);
      for (int z : {17, 69})
        panel = cut(panel, bore(x, -70, z, 1.7, 14, gp::DY()));
      if (x < 0)
        for (int z = 30; z <= 56; z += 5)
          panel = cut(panel, box(x, -65, z, 29, 10, 2));
      if (x == 0)
        panel = cut(panel, box(x, -65, 32, 34, 10, 22));
      if (x > 0)
        panel = cut(panel, bore(x, -70, 43, 8, 14, gp::DY()));
      p.push_back({x < 0    ? "Vent"
                   : x == 0 ? "Patch"
                            : "Dial",
                   panel, x == 0 ? ink : stone});
    }
  auto tray = box(-46, 0, 15, 82, 62, 3);
  // Low rails support PCB side edges with free space under the board.
  for (double y : {-25.9, 25.9})
    tray = add(tray, box(-45, y, 18, 59, 1.4, 6));
  for (double y : {-28.6, 28.6})
    tray = add(tray, box(-45, y, 18, 66, 2, 9));
  tray = add(tray, box(-87.5, 0, 11, 3, drawerWidth, 41));
  // Type C center from vendor STEP after locating PCB at z=24.
  tray = cut(tray, box(-87, 11.2, 20, 12, 22, 13));
  constexpr double ligament =
      std::min(holeSpacing - aperture / 2., drawerWidth / 2. - holeSpacing) -
      clearanceRadius;
  check(ligament >= 3.0, "drawer mounting holes too close to edge");
  std::cout << "drawer ligament " << ligament << " mm\n";
  for (int y : {-holeSpacing, holeSpacing}) {
    auto hole = bore(-94, y, 33, clearanceRadius, 16, gp::DX());
    tray = cut(tray, hole);
    p[0].shape = cut(p[0].shape, hole);
  }
  p.push_back({"BoardDrawer", tray, ink});
  double drop = sleep ? 38 : 0;
  auto stem =
      cut(bore(15, 14, 9, 18, 114 - drop), bore(15, 14, 8, 14, 116 - drop));
  // Slip location only. Route the harness through the side of the sleeve.
  p[0].shape =
      add(p[0].shape, cut(bore(15, 14, 8, 13.7, 5), bore(15, 14, 7, 10, 7)));
  stem = cut(stem, box(15, 31, 28, 12, 15, 24));
  stem = add(stem, cut(bore(15, 14, 122 - drop, 11.7, 3.8),
                       bore(15, 14, 121 - drop, 10, 6)));
  // Bridge the smaller top spigot to the main tube at the inside shoulder.
  stem = add(stem, cut(bore(15, 14, 120 - drop, 15, 3),
                       bore(15, 14, 119 - drop, 10, 5)));
  p.push_back({sleep ? "ShortSleeve" : "StaticSleeve", stem, ink});
  auto head =
      cut(box(0, 0, 123, 152, 86, 102, 17), box(0, 0, 126, 146, 80, 96, 14));
  head = cut(head, box(0, -40, 128, 125, 34, 92));
  head = cut(head, bore(15, 14, 118, 12, 12));
  auto bezel = cut(box(0, -46, 125, 144, 6, 98, 2.8),
                   box(0, -46, 143.3, 111.3, 12, 67.8));
  // PCB starts at -34.7. The glass is 0.5 behind the removable frame.
  for (double x : {-57.5, 57.5})
    for (double z : {132., 216.}) {
      bezel = add(bezel, bore(x, -44, z, 3, 9.3, gp::DY()));
      bezel = cut(bezel, bore(x, -51, z, 1.6, 20, gp::DY()));
    }
  for (int x : {-67, 67})
    for (int z : {147, 201}) {
      head = add(head, bore(x, -43, z, 3.6, 8, gp::DY()));
      auto hole = bore(x, -54, z, 1.7, 24, gp::DY());
      head = cut(head, hole);
      bezel = cut(bezel, hole);
    }
  for (int x = -4; x <= 4; x++)
    head = cut(head, box(x * 8, 41, 151, 3, 14, 39));
  p.push_back({"Head", move(head, 0, 0, -drop), cream});
  p.push_back({"CartridgeBezel", move(bezel, 0, 0, -drop), ink});
  return p;
}
void write(const Parts &p, const fs::path &path) {
  Handle(TDocStd_Document) doc = new TDocStd_Document("BinXCAF");
  auto shapes = XCAFDoc_DocumentTool::ShapeTool(doc->Main());
  auto colors = XCAFDoc_DocumentTool::ColorTool(doc->Main());
  for (auto &part : p) {
    auto l = shapes->AddShape(part.shape, false);
    TDataStd_Name::Set(l, part.name.c_str());
    auto c = part.rgb;
    colors->SetColor(l,
                     Quantity_Color((c >> 16) / 255., ((c >> 8) & 255) / 255.,
                                    (c & 255) / 255., Quantity_TOC_sRGB),
                     XCAFDoc_ColorGen);
  }
  STEPCAFControl_Writer w;
  check(w.Transfer(doc, STEPControl_AsIs) &&
            w.Write(path.c_str()) == IFSelect_RetDone,
        "STEP write failed");
}
void verify(const Shape &all, int n, double height) {
  std::vector<Shape> shapes;
  for (TopExp_Explorer i(all, TopAbs_SOLID); i.More(); i.Next()) {
    auto s = i.Current();
    check(BRepCheck_Analyzer(s).IsValid() && volume(s) > 1, "invalid solid");
    for (auto &other : shapes)
      check(overlap(s, other) < 1e-5, "interference");
    shapes.push_back(s);
  }
  std::cout << "imported " << shapes.size() << " solids\n";
  check(int(shapes.size()) == n, "incorrect solid count");
  auto b = bounds(all);
  double h = b.CornerMax().Z() - b.CornerMin().Z();
  check(std::abs(h - height) < .001, "height outside reference");
  std::cout << n << " solids, height " << h
            << " mm, zero positive volume overlap\n";
  check(overlap(shapes.front(), shapes.front()) > 1,
        "collision test insensitive");
  std::cout << "deliberate interference rejected\n";
}
// R4-L uses a single set of rigid components at every drop.
void lift(Parts fixed, const Shape &board, const Shape &lcd, const fs::path &dir) {
  auto bezel = fixed.back();
  fixed.pop_back();
  auto head = fixed.back();
  fixed.pop_back();
  check(fixed.back().name == "StaticSleeve", "unexpected support");
  fixed.pop_back();
  auto guide = cut(bore(15, 14, 9, 18, 72), bore(15, 14, 8, 14, 74));
  guide = cut(guide, box(15, 31, 28, 12, 15, 24));
  fixed.push_back({"LiftGuide", guide, ink});
  auto tube = cut(bore(15, 14, 54, 13.6, 69), bore(15, 14, 53, 10, 71));
  tube = add(tube, cut(bore(15, 14, 122, 11.7, 3.8),
                       bore(15, 14, 121, 10, 6)));
  // Open rear channel keeps guide entry clear at maximum insertion.
  tube = cut(tube, box(15, 26, 53, 13, 14, 39));
  Parts moving{{"LiftSlide", tube, ink}, head, bezel};
  // Conservative union over continuous vertical translation. Preserve the
  // hollow centre so that the locating boss can sit inside the guide.
  auto sweep = cut(bore(15, 14, 16, 13.6, 110), bore(15, 14, 15, 10, 112));
  std::vector<Shape> envelopes{sweep};
  for (auto shape : {head.shape, bezel.shape, lcd}) {
    auto b = bounds(shape);
    auto l = b.CornerMin(), h = b.CornerMax();
    envelopes.push_back(box((l.X()+h.X())/2, (l.Y()+h.Y())/2, l.Z()-38,
                            h.X()-l.X(), h.Y()-l.Y(), h.Z()-l.Z()+38));
  }
  for (auto &space : envelopes) {
    for (auto &part : fixed)
      check(overlap(space, part.shape) < 1e-5, "lift path obstructed");
    check(overlap(space, board) < 1e-5, "lift strikes board");
  }
  check(overlap(tube, lcd) < 1e-5, "slide strikes display");
  check(overlap(move(tube, 0, 0, -42), fixed.front().shape) > 1,
        "overtravel missed locating boss");
  check(overlap(move(tube, 1, 0, 0), guide) > 1, "lateral collision missed");
  for (int drop : {0, 19, 38}) {
    auto pose = fixed;
    for (auto part : moving) {
      part.shape = move(part.shape, 0, 0, -drop);
      pose.push_back(part);
    }
    auto path = dir / ("domino-r4-lift-" + std::to_string(drop) + ".step");
    write(pose, path);
    verify(readStep(path.c_str()), pose.size(), 225-drop);
  }
  std::cout << "38 mm stroke clear, overtravel and lateral shift rejected\n";
}

#ifndef DOMINO_BODY_LIBRARY
int main(int argc, char **argv) {
  try {
    check(argc == 4, "usage: body UNO.stp LCD.stp output-folder");
    auto p = body();
    fs::path dir(argv[3]);
    fs::create_directories(dir);
    auto q = readStep(argv[1]);
    auto b = bounds(q);
    auto lo = b.CornerMin(), hi = b.CornerMax();
    check(std::abs(hi.X() - lo.X() - 69.105) < .02 &&
              std::abs(hi.Y() - lo.Y() - 53.343) < .02 &&
              std::abs(hi.Z() - lo.Z() - 16) < .02,
          "unexpected board revision");
    q = move(q, -81 - lo.X(), -(lo.Y() + hi.Y()) / 2, 19 - lo.Z());
    for (auto &part : p) {
      std::cout << part.name << " " << volume(part.shape) / 1000 << " cm3"
                << std::endl;
      auto v = overlap(part.shape, q);
      if (v > 1e-5)
        std::cerr << "board overlap " << part.name << " " << v << " mm3\n";
      check(v < 1e-5, "board interference");
    }
    auto lcd = move(readStep(argv[2]), 0, -38.98, 174.05);
    auto screen = bounds(lcd);
    auto size = screen.CornerMax().XYZ() - screen.CornerMin().XYZ();
    check(std::abs(size.X() - 122) < .01 && std::abs(size.Y() - 15.4) < .01 &&
              std::abs(size.Z() - 89.5) < .01,
          "wrong display revision");
    // A straight axial gauge should pass through the corresponding PCB and
    // frame holes.
    for (double x : {-57.5, 57.5})
      for (double z : {132., 216.}) {
        auto pin = bore(x, -51, z, 1.5, 23, gp::DY());
        check(overlap(pin, lcd) < 1e-5 && overlap(pin, p.back().shape) < 1e-5,
              "display mounting mismatch");
      }
    for (auto &part : p)
      check(overlap(part.shape, lcd) < 1e-5, "LCD collision");
    check(overlap(move(lcd, 0, -2, 0), p.back().shape) > 1,
          "display control missed");
    std::cout << "LCD fits, four 3 mm gauges clear, shifted LCD interference "
                 "rejected\n";
    auto path = dir / "domino-r4.step";
    write(p, path);
    verify(readStep(path.c_str()), p.size(), 225);
    // Check the entire drawer corridor. This box bounds the tray and the
    // populated board inside the wall. The wider faceplate only moves away from
    // the wall.
    auto corridor = box(-90, 0, 15, 170, 62, 23);
    auto plug = box(-98, 11.2, 21, 34, 19, 11);
    auto narrow = box(-98, 11.2, 19, 34, 24, 15);
    for (const auto &part : p) {
      if (part.name != "BoardDrawer")
        check(overlap(corridor, part.shape) < 1e-5, "drawer corridor blocked");
      check(overlap(plug, part.shape) < 1e-5, "plug access blocked");
      if (part.name == "BoardDrawer")
        check(overlap(narrow, part.shape) > 1, "oversize plug accepted");
    }
    std::cout << "drawer path clear, oversize plug rejected\n";
    lift(p, q, lcd, dir);
    auto alt = body(true, true);
    for (auto &part : alt)
      check(overlap(part.shape, move(lcd, 0, 0, -38)) < 1e-5 &&
                overlap(part.shape, q) < 1e-5,
            "nested interference");
    auto sleep = dir / "domino-r4-sleep.step";
    write(alt, sleep);
    verify(readStep(sleep.c_str()), alt.size(), 187);
    for (auto &part : alt)
      if (part.name == "MakerPlate" || part.name == "ShortSleeve")
        p.push_back(part);
    for (auto &part : p) {
      BRepMesh_IncrementalMesh mesh(part.shape, .08, false, .25, true);
      check(StlAPI_Writer().Write(part.shape,
                                  (dir / (part.name + ".stl")).c_str()),
            "mesh export failed");
    }
  } catch (Standard_Failure &e) {
    std::cerr << e.GetMessageString() << "\n";
    return 1;
  } catch (std::exception &e) {
    std::cerr << e.what() << "\n";
    return 1;
  }
}
#endif
