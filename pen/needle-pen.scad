// Pen body for F-shank electrolysis needles, gripped by a TE 66504-9 D-sub socket contact.
// Print two "half", one "cap". Print "coupon" first: it is just the nose, to check the fit.
// Halves print flat face down. The cap prints closed end down. No supports.
part = "plate";      // half, cap, coupon, plate

// ---- change these if the coupon does not fit ----
shank_hole  = 1.7;   // F shank is 1.25 mm
pocket_d    = 2.95;  // contact is 2.67 mm across at its widest
pocket_len  = 14.6;  // contact is 14.1 mm long
wire_hole   = 2.2;   // a little over the outside of your wire's insulation
dowel_hole  = 1.95;  // for 1.75 mm filament
cap_gap     = 0.2;   // looser cap = bigger number

// ---- shape ----
nose_len = 5;        // plastic in front of the contact
nose_d = 6; nose_cyl = 8; taper = 17; body_d = 10; len = 115;
knot_d = 6; knot_len = 8; knot_at = 98;
dowels = [32, 58, 86];
cap_reach = 40;      // room for the needle past the nose
$fn = 64;

module solid_body() {
  cylinder(d1 = nose_d - 1.2, d2 = nose_d, h = 0.6);
  translate([0,0,0.6]) cylinder(d = nose_d, h = nose_cyl - 0.6);
  translate([0,0,nose_cyl]) cylinder(d1 = nose_d, d2 = body_d, h = taper);
  translate([0,0,nose_cyl+taper]) cylinder(d = body_d, h = len-nose_cyl-taper-1);
  translate([0,0,len-1]) cylinder(d1 = body_d, d2 = body_d-2, h = 1);
}
module hollow() {
  translate([0,0,-1]) cylinder(d = shank_hole, h = nose_len+2);
  translate([0,0,nose_len]) cylinder(d = pocket_d, h = pocket_len);
  translate([0,0,nose_len+pocket_len-0.01]) cylinder(d = wire_hole, h = len);
  translate([0,0,knot_at]) cylinder(d = knot_d, h = knot_len);
  for (z = dowels) for (s = [-1,1]) translate([s*3.1,0,z]) rotate([90,0,0]) cylinder(d = dowel_hole, h = 4.4, center = true);
  for (z = [22:3:43]) translate([0,0,z]) rotate_extrude() translate([z < 25 ? (nose_d+(body_d-nose_d)*(z-nose_cyl)/taper)/2+0.3 : body_d/2+0.3, 0]) circle(d = 1.4, $fn = 24);
}
// lies on the bed, long way along X
module half(l = len) {
  rotate([0,0,90]) rotate([90,0,0]) intersection() {
    rotate([0,0,0]) difference() { solid_body(); hollow(); }
    translate([-20,0,0]) cube([40,20,l]);
  }
}
module cap() difference() {
  cylinder(d = 11.4, h = cap_reach+nose_cyl-1+1.6, $fn = 6);
  translate([0,0,1.6]) cylinder(d = nose_d-1, h = 100);
  translate([0,0,1.6+cap_reach]) cylinder(d = nose_d+cap_gap, h = 100);
  translate([0,0,1.6+cap_reach+nose_cyl-2]) cylinder(d1 = nose_d+cap_gap, d2 = nose_d+cap_gap+1, h = 1.01);
}
if (part == "half") half();
if (part == "cap") cap();
if (part == "coupon") { half(27); translate([0,12,0]) half(27); }
if (part == "plate") { half(); translate([0,14,0]) half(); translate([20,34,0]) cap(); }
