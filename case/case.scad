// Case for the electrolysis machine on a BusBoard SB830 solderable board.
// Parts: "base", "lid", "plate" (screen window), "knob". "all" shows them assembled.
// Print the plate and knob first: they are small and check the fit.
part = "all";

// ---- measure your parts and change these if needed ----
board   = [184.2, 47.0];     // SB830, from its datasheet
holder  = [68.5, 47.5, 19.6];// 3xAA holder: length, width, height with the switch on top
oled_pcb = [27.3, 27.8];     // screen module, width x height (pins along the top edge)
oled_dy  = 2.0;              // window centre, mm above the module centre (toward the pins)
window   = [25, 14.5];       // visible opening, a little bigger than the 21.7 x 10.9 pixels
usb_z    = 11.5;             // USB socket height above the floor
screw_pilot = 2.5;           // for M3 or #4 self-tapping screws

// ---- layout (inside of the base, origin at the inside corner by the USB end) ----
t = 2.4; fl = 2.4; lt = 2.4;     // wall, floor, lid
H  = 30;                         // inside height
Lx = 201; Ly = 104;              // inside length and width
bx0 = 8; by0 = 0.6;              // board pocket corner
bl = board[0] + 0.6; bw = board[1] + 0.6;
bz = 5;                          // board sits this high, clear of solder joints
bay = [holder[0] + 2, holder[1] + 2];
bay_floor = H + lt - 0.4 - holder[2];   // holder top ends 0.4 mm below the lid top
bay_y0 = Ly - bay[1];
O = [105, 79]; E = [150, 79]; P = [178, 79];   // screen, knob, buzzer
exits = [[128, 6.5, "PEDAL"], [154, 3.6, "PROBE -"], [182, 3.6, "RETURN +"]];   // [x, bore, label]
flare = 3;         // printed grommet: the bore opens out on a 3 mm radius through a collar outside the wall
collar_wall = 1.6; // plastic round the widest part of the flare
exit_z = 22;
bosses = [[3.4, 3.4], [Lx - 3.4, 3.4], [Lx - 3.4, 52], [Lx - 3.4, Ly - 3.4],
          [bay[0] + 2 + 3.4, Ly - 3.4], [3.4, bay_y0 - 2 - 3.4]];
$fn = 48;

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
            // battery bay: two walls and a solid floor raised to the right height
            translate([bay[0], bay_y0 - 2, 0]) cube([2, bay[1] + 2, H]);
            translate([0, bay_y0 - 2, 0]) cube([bay[0] + 2, 2, H]);
            translate([0, bay_y0, 0]) cube([bay[0], bay[1], bay_floor]);
            // screw bosses
            for (b = bosses) translate([b[0], b[1], 0]) cylinder(d = 7, h = H);
            // board corner pads and guides
            for (x = [bx0, bx0 + bl - 5], y = [by0, by0 + bw - 5]) translate([x, y, 0]) cube([5, 5, bz]);
            for (x = [bx0 - 1.6, bx0 + bl - 6]) translate([x, by0 + bw, 0]) cube([7.6, 1.6, bz + 3]);
            for (x = [bx0 - 1.6, bx0 + bl], y = [by0, by0 + bw - 6]) translate([x, y, 0]) cube([1.6, 6, bz + 3]);
            // cable tie anchors beside each exit
            for (e = exits) translate([e[0] - 14, 0, exit_z - 7]) anchor();
            // printed grommets: a collar outside each exit, its underside sloped at 45 degrees so it prints without support
            for (e = exits) translate([e[0], 0, exit_z]) collar(e[1] / 2 + flare + collar_wall);
        }
        // USB opening at the Pico end
        translate([-t - 1, by0 + bw / 2 - 7, usb_z - 5.5]) cube([t + 2, 14, 11]);
        // grommet bores: straight through the wall, then flared out to the end of the collar
        for (e = exits) translate([e[0], 0, exit_z]) bore(e[1] / 2);
        // battery wires: a slot in each bay wall
        translate([bay[0] - 1, bay_y0 + bay[1] / 2 - 3, bay_floor]) cube([4, 6, H]);
        translate([bay[0] - 14, bay_y0 - 3, bay_floor]) cube([6, 4, H]);
        // screw pilots
        for (b = bosses) translate([b[0], b[1], H - 14]) cylinder(d = screw_pilot, h = 15);
    }
}
module collar(r) rotate([90, 0, 0]) translate([0, 0, 0.5]) {
    // teardrop pointing down, from inside the wall to the end of the collar, edge softened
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
            // skirt that locates the lid inside the walls, broken around the bay and bosses
            difference() {
                translate([0.3, 0.3, H - 4]) cube([Lx - 0.6, Ly - 0.6, 4]);
                translate([1.5, 1.5, H - 5]) cube([Lx - 3, Ly - 3, 6]);
                translate([-1, bay_y0 - 2.6, H - 5]) cube([bay[0] + 3.6, bay[1] + 4, 6]);
                for (b = bosses) translate([b[0], b[1], H - 5]) cylinder(d = 8, h = 6);
                translate([-1, by0 + bw / 2 - 8, H - 5]) cube([4, 16, 6]);
            }
            // posts that hold the board down by its corners
            for (x = [bx0 + 0.6, bx0 + bl - 4.6], y = [by0 + 0.6, by0 + bw - 4.6])
                translate([x, y, bz + 1.8]) cube([4, 4, H - bz - 1.8]);
            // buzzer ring
            translate([P[0], P[1], H - 4]) difference() { cylinder(d = 15.4, h = 4); translate([0, 0, -1]) cylinder(d = 12.8, h = 6); }
        }
        // holder opening
        translate([0, bay_y0, H - 1]) cube([bay[0], bay[1], lt + 2]);
        // screw holes with a shallow recess for the heads
        for (b = bosses) translate([b[0], b[1], H - 1]) {
            cylinder(d = 3.5, h = lt + 2);
            translate([0, 0, lt + 1 - 1.2]) cylinder(d = 6.6, h = 2);
        }
        // screen plate opening, knob shaft, buzzer holes
        translate([O[0] - 15.3, O[1] - 15.3, H - 1]) cube([30.6, 30.6, lt + 2]);
        translate([E[0], E[1], H - 1]) cylinder(d = 7.4, h = lt + 2);
        for (a = [0:72:359]) translate([P[0] + 3.5 * cos(a), P[1] + 3.5 * sin(a), H - 1]) cylinder(d = 1.6, h = lt + 2);
        translate([P[0], P[1], H - 1]) cylinder(d = 1.6, h = lt + 2);
        // labels above the exits, read from the front
        for (e = exits) translate([e[0], 5.5, H + lt - 0.6]) linear_extrude(1) rotate(180)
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
// For the PEC11R 6 mm flatted shaft. It rests on the shaft tip, so pushing it works the switch.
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
