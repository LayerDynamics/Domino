#include <array>
#include <cmath>
#include <cstdio>
#include <vector>
using Pt = std::array<double, 3>;
std::vector<Pt> lead(int x, double drop, bool crossed) {
  std::vector<Pt> p;
  double k = 182 - drop / 2, h = ((x == 16) != crossed ? 163.7 : 158.7) - drop,
         t = 33.04 - x - 9;
  for (int j = 0; j <= 600; j++) {
    double u = j / 600., a = M_PI * u / 2;
    p.push_back({double(x), 45 - u * 23, 39});
    p.push_back({double(x), 22 - 8 * sin(a), 47 - 8 * cos(a)});
    p.push_back({double(x), 14, 47 + (k - 47) * u});
    p.push_back({double(x), -4 + 18 * cos(2 * a), k + 18 * sin(2 * a)});
    p.push_back({double(x), -22, k + u * (h + 9 - k)});
    p.push_back({x + 9 - 9 * cos(a), -22, h + 9 - 9 * sin(a)});
    p.push_back({x + 9 + t * sin(a), -22 + t - t * cos(a), h});
    p.push_back({33.04, -22 + t + (13 - t) * u, h});
  }
  return p;
}
int main() {
  for (double d : {0., 19., 38.})
    for (bool cross : {false, true}) {
      double min = 100;
      auto a = lead(14, d, cross), b = lead(16, d, cross);
      for (auto l : a)
        for (auto r : b) {
          double dx = l[0] - r[0], dy = l[1] - r[1], dz = l[2] - r[2];
          min = fmin(min, dx * dx + dy * dy + dz * dz);
        }
      double gap = sqrt(min) - 1.5;
      printf("drop %.1f crossed %d insulation gap %.4f mm\n", d, cross, gap);
      if (cross ? gap > 0 : gap < .4)
        return 1;
    }
}
