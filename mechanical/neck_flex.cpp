// Centreline clearance at the transition from the fixed ball to the moving cap.
// Units mm. The service loop above the transition follows the head.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <gp_Ax1.hxx>
#include <gp_Pnt.hxx>
#include <gp_Trsf.hxx>
int main() {
  const gp_Pnt pivot(15, 14, 131);
  double clearance = 10, cap = 10, spacing = 10, extra = 0, radius = 1000;
  int poses = 0;
  for (int p = -9; p <= 9; p++)
    for (int r = -7; r <= 7; r++)
      for (int y = -18; y <= 18; y++) {
        if (abs(p) + abs(r) > 10)
          continue;
        ++poses;
        gp_Trsf t;
        for (auto a : {std::pair{gp::DX(), p}, {gp::DY(), r}, {gp::DZ(), y}}) {
          gp_Trsf u;
          u.SetRotation(gp_Ax1(pivot, a.first), a.second * M_PI / 180);
          t.PreMultiply(u);
        }
        gp_Trsf inv = t.Inverted();
        auto path = [&](int side, double z) {
          gp_Pnt q(15 + side, 14, z);
          double f = std::clamp((z - 137) / 33., 0., 1.);
          return q.Translated(gp_Vec(q, q.Transformed(t)) *
                              (f * f * (3 - 2 * f)));
        };
        for (int side : {-1, 1}) {
          double length = 0;
          for (int j = 0; j <= 160; j++) {
            double z = 132 + .25 * j;
            gp_Pnt q = path(side, z), v = q.Transformed(inv);
            if (q.Z() < 145.5)
              clearance = std::min(clearance,
                                   3.5 - .75 - hypot(q.X() - 15, q.Y() - 14));
            if (v.Z() < 149)
              cap = std::min(cap, 7 - .75 - hypot(v.X() - 15, v.Y() - 14));
            if (j)
              length += q.Distance(path(side, z - .25));
            for (int k = -4; k <= 4; k++)
              spacing =
                  std::min(spacing, q.Distance(path(-side, z + .25 * k)) - 1.5);
            gp_Vec a(path(side, z - .25), q), b(q, path(side, z + .25));
            double area = a.Crossed(b).Magnitude();
            if (area > 1e-10)
              radius = std::min(radius, a.Magnitude() * b.Magnitude() *
                                            (a + b).Magnitude() / (2 * area));
          }
          extra = std::max(extra, std::abs(length - 40));
        }
      }
  printf("%d sampled orientations, stud clearance %.3f cap %.3f insulation "
         "separation %.3f min radius %.3f length delta %.3f mm\n",
         poses, clearance, cap, spacing, radius, extra);
  return clearance <= 0 || cap <= 0 || spacing <= 0 || extra / 2 > 1;
}
