// Lightweight inspection file. Compare all three lift stations from the side.
#define main populate_full_head
#include "populate.cpp"
#undef main
int main(int argc, char **argv) {
  check(argc == 3, "pass vendor folder and harness STEP path");
  auto s = readStep("mechanical/domino-r5-home.step");
  auto buck = move(turn(load(fs::path(argv[1]) / "buck.step"), gp::DX(), 90),
                   30.5, -7, 151);
  Parts p;
  const char *names[] = {"Guide", "Key",   "Slide", "Stud",
                         "Dowel", "Bezel", "Cap"};
  for (int d : {0, 19, 38}) {
    int k = 0;
    auto insert = [&](std::string name, Shape item, unsigned color) {
      item = move(item, 0, 5 * d, 0);
      for (auto &part : p)
        if (double v = overlap(item, part.shape); v > 1e-5) {
          std::cerr << name << " " << part.name << " " << v << std::endl;
          throw std::runtime_error("collision");
        }
      p.push_back({name + "_" + std::to_string(d), item, color});
    };
    for (TopExp_Explorer i(s, TopAbs_SOLID); i.More(); i.Next()) {
      ++k;
      if (k < 10 || k == 15 || k == 16 || k > 17)
        continue;
      insert(names[k == 17 ? 6 : k - 10],
             move(i.Current(), 0, 0, k <= 11 ? 0 : -d), k == 11 ? red : ink);
    }
    insert("D24V90F5", move(buck, 0, 0, -d), 0xb95839);
    insert("GND", lead(16, d), 0x262329);
    insert("VIN", lead(14, d), 0xe24126);
  }
  write(p, argv[2]);
  auto read = readStep(argv[2]);
  check(count(read) == 27, "unexpected saved assembly");
  std::cout << "three stations reopened, 27 solids, clearance verified"
            << std::endl;
}
