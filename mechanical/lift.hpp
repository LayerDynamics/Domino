// Static XL330 installation at the raised end. Millimetres, +Y into body.
template<class Put>
void lift(Parts &p, fs::path src, Put put) {
  auto motor=move(turn(readStep((src/"330.stp").c_str()),gp::DX(),-90),55,.5,40);
  auto axial=[](double x,double y,double z,double r,double h){
    return bore(x,y,z,r,h,gp::DY());
  };
  auto crank=add(axial(55,7,40,8,3),box(55,8.5,40,8,3,19));
  crank=add(crank,axial(55,7,59,4,3));
  crank=cut(crank,axial(55,6,40,2.6,5));
  for(int s:{-1,1}){
    crank=cut(crank,axial(55+6*s,6,40,1,5));
    crank=cut(crank,axial(55,6,40+6*s,1,5));
  }
  crank=add(crank,axial(55,10,59,2,7.5));
  auto slot=box(64.5,14,56.75,19,9,4.5);
  for(int x:{55,74})slot=add(slot,axial(x,9,59,2.25,10));
  auto arm=cut(box(53,14,54,52,6,10),slot);
  auto &slide=p[11].shape;
  slide=add(slide,arm);
  p[9].shape=cut(p[9].shape,box(31,14,15,14,7,68));
  check(count(slide)==1 && count(crank)==1 && count(p[9].shape)==1,"lift connectivity");
  check(overlap(slide,move(crank,0,0,1))>.1,"slot control");
  auto saddle=box(55,-7,9,31,23,21.5);
  // Leave the underside connector open. Two split cheeks and a removable bridge.
  saddle=cut(saddle,box(55,-7,8,12,26,24));
  saddle=add(saddle,box(55,-17,9,31,3,17));
  for(int s:{-1,1}){
    double x=55+13*s;
    saddle=add(saddle,box(x,-7,29,5,22,36));
    saddle=cut(saddle,bore(x,-8,54,1.25,14));
    p[0].shape=cut(p[0].shape,bore(x,-8,4,1.7,7));
    saddle=cut(saddle,bore(x,-8,8,1.25,12));
  }
  auto bridge=box(55,-8,65,31,8,4);
  for(int x:{42,68})bridge=cut(bridge,bore(x,-8,64,1.7,7));
  put("XL330_cradle",saddle,stone);
  put("XL330_clamp",bridge,red);
  put("XL330_M288",motor,ink);
  put("Crank_19",crank,red);
}
