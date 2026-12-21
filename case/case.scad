// Case for the electrolysis machine on a BusBoard SB830.
// part: "base", "lid", "plate" (screen window), "knob", "all" (assembled).
// Print plate and knob first to check fit.
part = "all";

// ---- part dimensions ----
board   = [184.2, 47.0];     // SB830 (datasheet)
holder  = [68.5, 47.5, 19.6];// 3xAA holder: L, W, H incl. switch
oled_pcb = [27.3, 27.8];     // screen module W x H, pins on top edge
oled_dy  = 2.0;              // window centre offset from module centre, toward pins
window   = [25, 14.5];       // opening; active area 21.7 x 10.9
usb_z    = 11.5;             // USB socket height above the floor
screw_pilot = 2.5;           // M3 / #4 self-tapping

// ---- layout (origin: inside corner at the USB end) ----
t = 2.4; fl = 2.4; lt = 4.0;     // wall, floor, lid
H  = 30;                         // inside height
Lx = 201; Ly = 104;              // inside length and width
bx0 = 8; by0 = 0.6;              // board pocket corner
bl = board[0] + 0.6; bw = board[1] + 0.6;
bz = 5;                          // board height above floor (solder joint clearance)
bay = [holder[0] + 2, holder[1] + 2];
bay_in = 2;                      // bay set in from the left and back walls (lid rim 4.4 mm)
bay_floor = H - 1 - holder[2];   // holder top 1 mm below the wall top, so its wires pass under the lid
bay_rim = 4;                     // ledge the holder rests on; open below for pushing it out
bay_x0 = bay_in; bay_x1 = bay_in + bay[0];
bay_y0 = Ly - bay_in - bay[1];
wire_slot = 12;                  // battery wire slot at each end of the bay's right wall
O = [105, 79]; E = [150, 79]; P = [132, 92];   // screen, knob, buzzer
enc_mount = 2.4;                 // lid thickness under the encoder nut
// [position along the wall, bore, label, grommet, wall]. Wall "y0": the pedal wall (position is x).
// Wall "xL": the end wall opposite the USB slot (position is y); the jack bodies sit behind the board.
exits = [[128, 6.5, "PEDAL", true, "y0"], [88, 6.5, "PROBE -", false, "xL"], [58, 6.5, "RETURN +", false, "xL"]];
flare = 3;         // grommet flare radius, through the outer collar
collar_wall = 1.6; // collar wall at the widest part of the flare
exit_z = [22, 18];  // height of the pedal exit and of the jacks
function ez(e) = e[4] == "y0" ? exit_z[0] : exit_z[1];
bosses = [[3.4, 3.4], [Lx - 3.4, 3.4], [Lx - 3.4, 40], [Lx - 3.4, Ly - 3.4],
          [bay_x1 + 2 + 3.4, bay_y0 + bay[1] / 2], [3.4, bay_y0 - 2 - 3.4]];
$fn = 48;

module at_exit(e) {   // local frame: x along the wall, +y into the case, z up, origin on the inner face
    if (e[4] == "y0") translate([e[0], 0, ez(e)]) children();
    else translate([Lx, e[0], ez(e)]) rotate([0, 0, 90]) children();
}

module rcube(s, r = 1.2) {   // box with rounded vertical edges
    hull() for (x = [r, s[0] - r], y = [r, s[1] - r]) translate([x, y, 0]) cylinder(r = r, h = s[2]);
}

// ================= base =================
module base() {
    difference() {
        union() {
            difference() {
                translate([-t, -t, -fl]) rcube([Lx + 2 * t, Ly + 2 * t, H + fl], 3);
                cube([Lx, Ly, H + 1]);
            }
            // battery bay: walls and a rim the holder rests on
            difference() {
                translate([0, bay_y0 - 2, 0]) cube([bay_x1 + 2, Ly - bay_y0 + 2, H]);
                translate([bay_x0, bay_y0, bay_floor]) cube([bay[0], bay[1], H]);
            }
            // screw bosses
            for (b = bosses) translate([b[0], b[1], 0]) cylinder(d = 7, h = H);
            // board corner pads and guides
            for (x = [bx0, bx0 + bl - 5], y = [by0, by0 + bw - 5]) translate([x, y, 0]) cube([5, 5, bz]);
            for (x = [bx0 - 1.6, bx0 + bl - 6], y = [by0 - 1.6, by0 + bw]) translate([x, y, 0]) cube([7.6, 1.6, bz + 3]);
            for (x = [bx0 - 1.6, bx0 + bl], y = [by0, by0 + bw - 6]) translate([x, y, 0]) cube([1.6, 6, bz + 3]);
            // pedal cable: tie anchor and grommet collar, 45° underside (no supports)
            for (e = exits) if (e[3]) at_exit(e) {
                translate([-14, 0, -7]) anchor();
                collar(e[1] / 2 + flare + collar_wall);
            }
        }
        // USB opening at the Pico end
        translate([-t - 1, by0 + bw / 2 - 7, usb_z - 5.5]) cube([t + 2, 14, 11]);
        // pedal: bore flared through the collar. Jacks: plain holes for the panel nut
        for (e = exits) at_exit(e)
            if (e[3]) bore(e[1] / 2);
            else rotate([90, 0, 0]) translate([0, 0, -1]) cylinder(d = e[1], h = t + 2);
        // push-out opening under the holder, through the floor
        translate([bay_x0 + bay_rim, bay_y0 + bay_rim, -fl - 1])
            rcube([bay[0] - 2 * bay_rim, bay[1] - 2 * bay_rim, bay_floor + fl + 2], 3);
        // battery wires: open-top slot at each end of the bay's right wall
        for (y = [bay_y0, bay_y0 + bay[1] - wire_slot])
            translate([bay_x1 - 1, y, bay_floor + 3]) cube([4, wire_slot, H]);
        // screw pilots
        for (b = bosses) translate([b[0], b[1], H - 14]) cylinder(d = screw_pilot, h = 15);
    }
}
module collar(r) rotate([90, 0, 0]) translate([0, 0, 0.5]) {
    // downward teardrop (45° underside), 0.4 mm end chamfer
    hull() {
        linear_extrude(t + flare - 0.5 - 0.4) teardrop_down(r);
        linear_extrude(t + flare - 0.5) offset(-0.4) teardrop_down(r);
    }
}
module teardrop_down(r) hull() { circle(r, $fn = 64); translate([0, -r * sqrt(2)]) circle(0.01); }
module bore(r) rotate([90, 0, 0]) {
    translate([0, 0, -1]) cylinder(r = r, h = t + 1.02, $fn = 48);                       // through the wall
    translate([0, 0, -0.01]) cylinder(r1 = r + 0.8, r2 = r, h = 0.81, $fn = 48);         // softened inside edge
    n = 8;                                                                               // bell mouth outside
    for (i = [0 : n - 1]) hull() {
        a0 = 90 * i / n; a1 = 90 * (i + 1) / n;
        translate([0, 0, t + flare * sin(a0) - 0.001]) cylinder(r = r + flare * (1 - cos(a0)), h = 0.002, $fn = 48);
        translate([0, 0, t + flare * sin(a1) - 0.001]) cylinder(r = r + flare * (1 - cos(a1)), h = 0.002, $fn = 48);
    }
    translate([0, 0, t + flare - 0.01]) cylinder(r = r + flare, h = 1, $fn = 48);
}
module anchor() difference() {   // block with an upright slot for a cable tie
    hull() { translate([0, 0, 2.5]) cube([8, 4.5, 6]); cube([8, 0.1, 6]); }
    translate([2, 1.2, -1]) cube([4, 1.8, 10]);
}

// ================= lid =================
module lid() {
    difference() {
        union() {
            translate([-t, -t, H]) rcube([Lx + 2 * t, Ly + 2 * t, lt], 3);
            // locating skirt, cut around the bay and bosses
            difference() {
                translate([0.3, 0.3, H - 4]) cube([Lx - 0.6, Ly - 0.6, 4]);
                translate([1.5, 1.5, H - 5]) cube([Lx - 3, Ly - 3, 6]);
                translate([-1, bay_y0 - 2.6, H - 5]) cube([bay_x1 + 3.6, Ly - bay_y0 + 4, 6]);
                for (e = exits) if (!e[3]) at_exit(e) translate([-9, -1, H - ez(e) - 5]) cube([18, 4, 6]);
                for (b = bosses) translate([b[0], b[1], H - 5]) cylinder(d = 8, h = 6);
                translate([-1, by0 + bw / 2 - 8, H - 5]) cube([4, 16, 6]);
            }
            // board hold-down posts
            for (x = [bx0 + 0.6, bx0 + bl - 4.6], y = [by0 + 0.6, by0 + bw - 4.6])
                translate([x, y, bz + 1.8]) cube([4, 4, H - bz - 1.8]);
            // buzzer ring
            translate([P[0], P[1], H - 4]) difference() { cylinder(d = 15.4, h = 4); translate([0, 0, -1]) cylinder(d = 12.8, h = 6); }
        }
        // holder opening
        translate([bay_x0, bay_y0, H - 1]) cube([bay[0], bay[1], lt + 2]);
        // screw holes, heads recessed to leave 1.2 mm under them
        for (b = bosses) translate([b[0], b[1], H - 1]) {
            cylinder(d = 3.5, h = lt + 2);
            translate([0, 0, 1 + 1.2]) cylinder(d = 6.6, h = lt);
        }
        // encoder pocket underneath: the nut still sees enc_mount of lid
        translate([E[0] - 8, E[1] - 8, H - 1]) cube([16, 16, 1 + lt - enc_mount]);
        // screen plate opening, knob shaft, buzzer holes
        translate([O[0] - 15.3, O[1] - 15.3, H - 1]) cube([30.6, 30.6, lt + 2]);
        translate([E[0], E[1], H - 1]) cylinder(d = 7.4, h = lt + 2);
        for (a = [0:72:359]) translate([P[0] + 3.5 * cos(a), P[1] + 3.5 * sin(a), H - 1]) cylinder(d = 1.6, h = lt + 2);
        translate([P[0], P[1], H - 1]) cylinder(d = 1.6, h = lt + 2);
        // labels above the exits, read from the front
        for (e = exits) translate(e[4] == "y0" ? [e[0], 5.5, H + lt - 0.6] : [Lx - 5.5, e[0], H + lt - 0.6])
            linear_extrude(1) rotate(e[4] == "y0" ? 180 : 90)
            text(e[2], size = 3.6, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

// ================= screen plate =================
// Sits in the lid opening, flange underneath. Header pins point toward the back (-y).
module plate() {
    difference() {
        union() {
            translate([-15, -15, -lt]) cube([30, 30, lt]);
            translate([-17, -17, -lt - 1.2]) cube([34, 34, 1.2]);
        }
        // module pocket: the glass rests on the pocket roof
        translate([-(oled_pcb[0] + 0.8) / 2, -(oled_pcb[1] + 0.8) / 2, -lt - 1.3]) cube([oled_pcb[0] + 0.8, oled_pcb[1] + 0.8, 1.9]);
        // window, flared toward the viewer
        hull() {
            translate([-window[0] / 2, -oled_dy - window[1] / 2, -lt + 0.6 - 0.01]) cube([window[0], window[1], 0.01]);
            translate([-window[0] / 2 - 1.2, -oled_dy - window[1] / 2 - 1.2, 0]) cube([window[0] + 2.4, window[1] + 2.4, 0.01]);
        }
        translate([-window[0] / 2, -oled_dy - window[1] / 2, -lt - 1]) cube([window[0], window[1], 2]);
    }
}

// ================= knob =================
// PEC11R 6 mm D shaft. Rests on the shaft tip, so a press works the switch.
module knob() {
    difference() {
        union() {
            cylinder(d = 21, h = 19, $fn = 96);
            for (a = [0:15:359]) rotate(a) translate([10.5, 0, 0]) cylinder(d = 1.6, h = 19, $fn = 12);
        }
        translate([0, 0, -0.01]) cylinder(d = 13.5, h = 4);                 // clears the nut
        translate([0, 0, -0.01]) cylinder(d = 6.25, h = 16.6 - 9.5 + 0.02);   // round part of the bore
        translate([0, 0, 16.6 - 9.5]) intersection() {                       // D-shaped last 9.5 mm
            cylinder(d = 6.25, h = 9.5);
            translate([-4, -4, -1]) cube([8, 4 + 1.55, 12]);
        }
        translate([0, 0, 18.7]) rotate_extrude() translate([7.5, 0]) circle(d = 1.2);  // pointer ring
        translate([0, 6.5, 18.4]) cylinder(d = 1.8, h = 1);                  // pointer dot
    }
}

if (part == "base") base();
if (part == "lid") translate([0, 0, H + lt]) rotate([180, 0, 0]) lid();
if (part == "plate") rotate([180, 0, 0]) plate();
if (part == "knob") translate([0, 0, 19]) rotate([180, 0, 0]) knob();
if (part == "all") {
    color("#d8d4ec") base();
    color("#b9b2e3", 0.9) lid();
    color("#ff8fc0") translate([O[0], O[1], H + lt]) plate();
    color("#333") translate([E[0], E[1], H + lt + 1]) knob();
}
