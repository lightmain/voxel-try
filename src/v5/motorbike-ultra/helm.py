"""Fork, arched mudguard, light cluster and rider controls. Lengths in cm."""
from math import atan, cos, degrees, radians, sin

from forge import bar, box, cyl, extrude_x, group, loft, rod, rx, tube


def mudguard():
    # Sweep a chamfered cross section following the tyre. The rear portion
    # narrows so its sides clear the stanchions and brake lines.
    def arch(name, angles, profile, mat):
        rings = []
        for deg, width in angles:
            a = radians(deg)
            rings.append([(x * width, -72.5 + r*sin(a), 32.5 + r*cos(a))
                          for x, r in profile])
        loft(name, rings, mat, smooth=False)

    arch("Crown", [(-25, 8.6), (-17, 9.2), (-7, 9.8), (4, 10.2), (16, 10.2),
                   (24, 9.8), (37, 9.5), (49, 9.2), (64, 9), (77, 9), (88, 9), (96, 8.4)],
         [(-1, 33.6), (-1, 35.2), (-.68, 37.4), (.68, 37.4), (1, 35.2), (1, 33.6)],
         'ivory')
    arch("Crown inlay", [(-19, 3.6), (-10, 4.3), (3, 4.3), (12, 3.7)],
         [(-1, 36.8), (-1, 38), (-.78, 38.6), (.78, 38.6), (1, 38), (1, 36.8)], 'yellow')
    arch("Splash flap", [(92, 7.9), (98, 7.8), (101, 6.8)],
         [(-1, 34.2), (-1, 35.9), (1, 35.9), (1, 34.2)], 'gun')


def fork(sign):
    x = 13.5*sign
    angle = atan(.465)
    rake = rx(-degrees(angle))

    def point(t, offset=0):
        return (x, -72.5+t*sin(angle)+offset*cos(angle), 32.5+t*cos(angle)-offset*sin(angle))

    def sleeve(name, start, end, r, mat):
        rod(name, point(start), point(end), r, mat, bevel=.15)

    cyl("Axle boss", point(0), 4.6, 6.1, 'gun', (1, 0, 0), .45, 12)
    cyl("Axle plug", (16.8*sign, -72.5, 32.5), 2.3, 1.65, 'nickel', (1, 0, 0), .13, 6)
    cyl("Lock screw", (17.8*sign, -72.5, 32.5), 1.05, .95, 'brass', (1, 0, 0), .1, 6)
    sleeve("Lower slider", 1, 34, 2.95, 'silver')
    sleeve("Dust seal", 3, 5.6, 3.35, 'steel')
    sleeve("Compression band", 12.4, 15, 3.3, 'nickel')
    sleeve("Stanchion", 32, 74, 2.43, 'steel')
    sleeve("Seal retainer", 33, 36, 3.2, 'gun')
    sleeve("Steering collar", 49, 53, 3.55, 'bronze')
    sleeve("Top nut", 73, 76, 3, 'silver')
    box("Fork slider guard", point(25.5, -.65), (6.9, 8.3, 16.7), 'yellow', .92, rake)
    box("Lower slider guard", point(13, -2.4), (5.8, 3, 10), 'ivory', .5, rake)
    for name, t, mat, depth in [('Chevron', 12.8, 'gold', 4.2), ('Band', 29, 'ivory', 3.3)]:
        box(name, point(t, -4 if t<17 else -4.8), (6.1, 1.5, depth), mat, .2, rake)
    box("Air duct", (17*sign, *point(25.3)[1:]), (1.5, 3.5, 12), 'gun', .35, rake)
    for t in (22.9, 26.8):
        box("Duct rib", (17.7*sign, *point(t)[1:]), (1, 3.7, 1.6), 'nickel', .2, rake)

    # The bridge runs on the outside of the mudguard above the tyre.
    extrude_x("Fender strap", [(-77, 67), (-76.5, 63.5), (-63, 63.5), (-56, 60.5),
                              (-55, 64.5), (-62, 67)], 8*sign, 11.9*sign, 'ivory', .45)
    bar("Fender stay", (10.6*sign, -61, 64), (x, *point(31)[1:]), 2.4, 2.6, 'nickel', .3, 1)
    cyl("Fender pin", (12*sign, -73, 65.3), 1.1, 1.3, 'steel', (1, 0, 0), .08, 8)
    # Caliper and hydraulic line. A guide holds the hose behind the guard.
    bar("Caliper carrier", point(2), (x, -81, 34), 3.8, 2.7, 'nickel', .4, 2)
    box("Caliper", (11*sign, -82, 34), (6.3, 5.5, 11.5), 'steel', 1.25, rx(-7))
    for z in (31, 37):
        cyl("Caliper pin", (14.3*sign, -82, z), 1.45, 1.2, 'silver', (1, 0, 0), .15, 8)
    tube("Hydraulic line", [(12*sign, y, z) for y, z in
                           [(-82, 39), (-81, 44), (-76, 50), (-74, 54), (-73, 65),
                            (-70, 67), (-57, 69), (-52, 75), (-48, 83)]], .98, 'black')


def headlamp():
    # Three bays, two rows, inset into a stepped octagonal bezel.
    z = 75.5*180/152

    def rim(name, stations, mat):
        rings = []
        for y, w, h, c in stations:
            rings.append([(x, y, z+v) for x, v in
                          [(-w+c, -h), (w-c, -h), (w, -h+c), (w, h-c),
                           (w-c, h), (-w+c, h), (-w, h-c), (-w, -h+c)]])
        loft(name, rings, mat, smooth=False)

    rim("Light housing", [(-63, 11.8, 8.5, 2.5), (-57, 12.5, 9, 3),
                          (-51, 10.4, 7.3, 2)], 'steel')
    rim("Porcelain bezel", [(-64, 11.7, 8, 2), (-61.6, 12.7, 9.5, 3),
                            (-54, 12, 10.4, 3.4)], 'ivory')
    rim("Lamp gasket", [(-64.9, 11.1, 6.9, 1.9), (-62, 11.6, 7.6, 2.2)], 'gun')
    rim("Brass surround", [(-65.6, 10.1, 5.8, 1.4), (-64.4, 10.7, 6.3, 2)], 'gold')
    box("Driving light", (0, -65, z), (17.8, 1.75, 8.35), 'lamp', .25)['priority'] = 1
    for x in (-3.55, 3.55):
        box("Vertical divider", (x, -65.63, z), (1.2, 1.2, 9), 'ochre', .1)['priority'] = 2
    box("Cross divider", (0, -65.63, z), (18.4, 1.2, 1.21), 'gold', .1)['priority'] = 2
    box("Cowl catch", (0, -59, 101), (8, 7, 3.8), 'silver', .6, rx(17))
    box("Cowl release", (0, -61, 102.6), (5.5, 3.5, 1.5), 'gun', .3, rx(17))
    for s in (-1, 1):
        box("Marker gasket", (12.6*s, -57.8, z), (3.4, 6.2, 5.7), 'gun', .6)
        box("Marker", (13.65*s, -58.4, z), (2.7, 5.2, 4.2), 'yellow', .42)


def nacelle(s):
    # Side fairing with stepped trailing lip and two separate searchlights.
    points = [(-56, 81), (-55, 85), (-49, 96), (-28.5, 96), (-31.7, 86.6),
              (-40, 86.6), (-43, 81)]
    extrude_x("Fairing", points, 17.6*s, 25.7*s, 'ivory', .75)
    extrude_x("Lower lip", [(-55, 80), (-55, 82), (-42, 82), (-43, 80)],
              18*s, 25.6*s, 'stone', .25)
    extrude_x("Panel seam", [(-45, 82.3), (-45, 95.7), (-43.5, 95.7), (-43.5, 84)],
              25.3*s, 26*s, 'bone')
    box("Fairing vent", (25.65*s, -34.2, 91.5), (1.25, 6.7, 2.8), 'gun', .3)
    for y in (-35.4, -32.2):
        box("Vent tooth", (26.2*s, y, 91.5), (1.25, 1.28, 2.9), 'bone', .16)
    for y, z in [(-53, 83), (-48, 93), (-31, 94)]:
        cyl("Fastener", (25.9*s, y, z), .88, 1.35, 'nickel', (1, 0, 0), .06, 8)
    bar("Lamp stay", (12*s, -46, 94), (22*s, -46, 94), 4.2, 4.2, 'gun', .65)
    box("Pod seat", (22*s, -46.6, 97), (6, 7.2, 3.6), 'gun', .55)
    for y, z, a, color in [(-46.5, 101.5, 0, 'lamp'), (-52, 92, -20, 'amber')]:
        for name, d, size, mat in [
            ('Fog pod', 0, (7.7, 7.7, 7.7), 'steel'),
            ('Fog seal', -3.7, (6.3, 1.5, 6.3), 'gun'),
            ('Fog reflector', -4.4, (4.7, 1.35, 4.7), 'gold'),
            ('Fog lens', -4.94, (3.4, 1.42, 3.4), color),
        ]:
            loc = (22*s, y+d*cos(radians(a)), z+d*sin(radians(a)))
            box(name, loc, size, mat, .4, rx(a))
        box("Lamp flank", (25.9*s, y, z), (1.4, 2.4, 3.5), 'brass', .25, rx(a))


def instruments():
    box("Console", (0, -43.5, 103), (18, 10, 10.3), 'gun', 1.3, rx(-42))
    box("Display bezel", (0, -39.6, 106.9), (15, 1.8, 8), 'black', .72, rx(42))
    box("Display", (0, -39, 107.7), (12.7, 1.4, 5.7), 'steel', .38, rx(42))
    # Tapered transparent screen with snap-on edge protectors.
    rings = []
    for z, w in [(98, 11), (103, 11.6), (120.7, 9.5), (123, 7.5)]:
        y = -56+(z-98)*.87
        rings.append([(x, y+u, z) for x, u in
                      [(-w, 1), (-.67*w, -.37), (.67*w, -.37), (w, 1),
                       (w, 3.25), (.67*w, 1.88), (-.67*w, 1.88), (-w, 3.25)]])
    loft("Touring screen", rings, 'windshield', smooth=False)
    for s in (-1, 1):
        tube("Screen bead", [(11*s, -54, 98), (11.6*s, -49.65, 103),
                             (9.5*s, -34.25, 120.7), (7.5*s, -32.25, 123)], .65, 'nickel')
        bar("Screen clip", (11*s, -54, 98), (11.5*s, -48, 104), 2.7, 3, 'steel', .45, 1)


def controls(s):
    tube("Riser", [(x*s, y, z) for x, y, z in
                   [(6, -39, 99), (8, -36, 108), (16, -32, 115.3), (29, -30, 115.3)]],
         1.85, 'silver')
    for name, x, r, length, mat in [
        ("Switchgear", 23, 4.75, 10, 'gun'), ("Switch ring", 26.3, 4.82, 1.7, 'steel'),
        ("Grip", 34, 2, 14, 'rubber'), ("Inner flange", 28.4, 2.84, 1.8, 'black'),
        ("End ring", 40, 2.47, 1.8, 'black'), ("Bar end", 42.1, 2.07, 3, 'nickel'),
        ("Plug", 43.65, 1.5, .7, 'gun')
    ]:
        cyl(name, (x*s, -30, 115.3), r, length, mat, (1, 0, 0), .18, 16)
    for z, mat in [(117, 'red_btn'), (113.5, 'amber')]:
        box("Rocker", (23.8*s, -25.43, z), (2.7, 1.5, 2.1), mat, .27)
    box("Lever hinge", (24*s, -34, 113), (5, 5, 4), 'steel', .55)
    tube("Brake lever", [(24*s, -35, 113), (31*s, -38, 113), (35*s, -38, 112.6),
                         (40*s, -37, 112)], .92, 'silver')
    cyl("Lever tip", (40.1*s, -37, 112), 1.35, 2.4, 'nickel', bevel=.23)
    tube("Control cable", [(22*s, -33, 115), (20*s, -39, 114), (16*s, -43, 111),
                           (14*s, -46, 104), (12*s, -46, 97)], 1.22, 'black')
    tube("Mirror stem", [(22*s, -31, 118), (22*s, -31, 123), (24*s, -31, 125.4),
                         (32*s, -30, 131.6)], 1.2, 'gun')
    box("Mirror shell", (35.5*s, -30, 131.6), (13.5, 4.7, 9.7), 'gun', 1.22)
    box("Mirror glass", (35.5*s, -27.9, 131.6), (10.8, 1.5, 7), 'mirror', .63)
    box("Mirror foot", (32*s, -32.4, 131), (4, 2, 3.1), 'steel', .42)


def build():
    group('01 Fork')
    mudguard()
    for s in (-1, 1):
        fork(s)
    for z in (80, 97.8):
        y = -72.5+.465*(z-32.5)
        box("Triple clamp", (0, y+2, z), (32, 11, 4.6), 'gun', .95, rx(-25))
    rod("Steering axis", (0, -46, 79), (0, -35.77, 101), 3.45, 'nickel')
    group('02 Cockpit')
    headlamp()
    instruments()
    for s in (-1, 1):
        nacelle(s)
        controls(s)
