"""Hand-drawn details in the V5.4 32-cell rest grid. X spans the bike; -Y is forward."""

# Stable indices of the V5.4 32 palette. Keep metal, rubber, paint and decals distinct.
GUN, STEEL, BRASS = 2, 5, 7
GOLD, OCHRE, NICKEL, SILVER = 9, 10, 12, 13
CAST, SLATE, HOUSING = 22, 23, 24
INK, WHITE, STRIPE = 29, 30, 31
BONE, IVORY, STONE = 32, 33, 34
LAMP, MIRROR, HONEY, PAINT = 43, 48, 49, 51
PLASTIC, BLACK, SEAL = 58, 67, 69
SIGNAL, TAIL = 78, 81

# Read from the outside on either side. Leave a one-cell gap between letters.
TANK = (
    '###.#.#.#.#',
    '#.#.#.#.#.#',
    '###..#..###',
    '#...#.#...#',
    '#...#.#...#',
)
PLATE = (
    '###.###',
    '..#...#',
    '.##.###',
    '..#.#..',
    '###.###',
)


def paint(cells, pt, part, mat):
    old = cells.get(pt)
    if old and old[1] == part:
        cells[pt] = (*old[:2], mat)


def tank(cells):
    # One broad, unbroken ochre shadow below the shell. Clean the grainy shoulders.
    for (x, y, z), (bone, part, m) in list(cells.items()):
        if part != 29:
            continue
        outside = (x+(1 if x > 0 else -1), y, z) not in cells or (x, y, z+1) not in cells
        if m == INK or (outside and m == HONEY and z >= 55 and abs(x) >= 7):
            paint(cells, (x, y, z), part, PAINT)
        if outside and abs(x) >= 9 and z == 52 and -18 <= y <= 5:
            paint(cells, (x, y, z), part, HONEY)

    for s in (-1, 1):
        for row, line in enumerate(TANK):
            for col, dot in enumerate(line):
                q = (11*s, -11+s*(col-5), 59-row)
                assert cells[q][1] == 29
                paint(cells, q, 29, INK if dot == '#' else PAINT)
        for y in range(-17, -3):
            paint(cells, (11*s, y, 61), 29, WHITE)
        # Pinstripe returns over the shoulder onto the tank top.
        for z, x in [(62, 10), (63, 9), (64, 8), (65, 7)]:
            for y in range(-16, -6):
                paint(cells, (s*x, y, z), 29, WHITE if z == 65 else HONEY)
        for y in range(-17, -3):
            paint(cells, (s*11, y, 53), 29, HONEY)
        for z in range(55, 60):
            paint(cells, (s*11, -3, z), 29, INK if z in (55, 59) else WHITE)
        # Hardware below the saddle and a pair of dark vent slots.
        for z in (43, 45):
            for y in range(16, 21):
                paint(cells, (s*10, y, z), 31, PLASTIC)
        for y in range(15, 22):
            paint(cells, (s*10, y, 44), 31, PAINT)
        for y, z in [(14, 45), (15, 40), (21, 42)]:
            paint(cells, (s*10, y, z), 31, STEEL)
    # Trim the cap's stray corners and make its latch a single transverse bar.
    for x in range(-3, 4):
        for y in range(-13, -6):
            r = x*x+(y+10)**2
            pt = (x, y, 67)
            if r > 5:
                if pt in cells and cells[pt][1] == 29:
                    del cells[pt]
            elif cells.get((x, y, 66), (None, None))[1] == 29:
                cells[pt] = (0, 29, SILVER if y == -10 and abs(x) <= 1 else STEEL if r < 4 else GUN)


def cockpit(cells):
    # Six matching light wells, a wide centre pair and a raised dark gasket.
    for z in range(53, 62):
        for x in range(-7, 8):
            pt = x, -42, z
            edge = abs(x) == 7 or z in (53, 61)
            if abs(x) == 7 and z in (53, 61):
                continue
            m = SEAL if edge else OCHRE if abs(x) == 3 else GOLD if z == 57 else LAMP
            if abs(x) == 6 and z in (53, 61):
                m = NICKEL
            cells[pt] = (1, 1, m)
    # Small hood above the lenses. Clip its corners at each end.
    for x in range(-6, 7):
        cells[x, -42, 62] = (1, 1, IVORY)
        if abs(x) <= 5:
            cells[x, -43, 62] = (1, 1, IVORY)
    for s, part in [(-1, 2), (1, 3)]:
        # Mirror glass was flush with an open edge. Round the outside corners
        # and give it a continuous graphite bezel and short amber end marker.
        for z in range(81, 87):
            for x in range(19, 28):
                q = s*x, -18, z
                if x in (19, 27) and z in (81, 86):
                    cells.pop(q, None)
                    continue
                cells[q] = (1, 1, MIRROR if 20 <= x <= 26 and 82 <= z <= 85 else PLASTIC)
                if (x == 27 and z in (83, 84)) or (x == 26 and z == 83):
                    paint(cells, (s*x, -20, z), 1, STRIPE)
        # Remove the tiny raised old emblem. Cut two diagonal slits in the
        # colour of the grille, and retain an enamel surround at the tip.
        for y in (-23, -22, -21):
            cells.pop((s*17, y, 58), None)
        for z in range(56, 60):
            for y in range(-29, -20):
                m = BONE if y in (-29, -21) else IVORY
                if y-(z-56)//2 in (-28, -27, -24, -23):
                    m = PLASTIC
                paint(cells, (s*16, y, z), part, m)
        for y in range(-32, -28):
            paint(cells, (s*16, y, 53), part, HONEY)
        for y, z in [(-33, 52), (-28, 52), (-30, 59), (-21, 59)]:
            paint(cells, (s*16, y, z), part, STEEL)
        # Matching square turn indicators. Eliminate the central spike.
        cells.pop((s*14, -37, 59), None)
        for x in range(12, 17):
            for z in range(58, 62):
                q = s*x, -36, z
                cells[q] = (1, part, SIGNAL if 13 <= x <= 15 and z in (59, 60) else SEAL)
        for x in (12, 16):
            paint(cells, (s*x, -33, 56), part, STEEL)
        for z in (64, 65):
            paint(cells, (s*16, -32, z), part, BRASS)
        # A dark top bead on the windshield with a brushed post at either end.
        for x in range(6):
            paint(cells, (s*x, -22, 78), 1, SEAL)
        paint(cells, (s*6, -23, 77), 1, NICKEL)
        paint(cells, (s*7, -25, 75), 1, NICKEL)
    for x in range(-3, 4):
        for z in (63, 64):
            paint(cells, (x, -40, z), 1, SEAL if abs(x) <= 1 else NICKEL)


def mudguard(cells):
    # Centre shield on the crown. A stepped V and a short white break replace
    # the single stray yellow row at the front lip.
    for y in range(-56, -40):
        for x in range(-6, 7):
            z = max((h for h in range(39, 46) if cells.get((x,y,h), (None,None))[1] == 0), default=None)
            if z is None:
                continue
            pt = x, y, z
            if cells[pt][2] not in (IVORY, PAINT):
                continue
            width = 1 if y == -54 else 2 if y < -50 else 3 if y < -44 else 2
            m = IVORY
            if -54 <= y <= -42 and abs(x) <= width:
                m = PAINT
                if y == -52+abs(x) or y == -49+abs(x):
                    m = INK
                if y == -43:
                    m = HONEY
            if y == -56:
                m = NICKEL
            paint(cells, pt, 0, m)
    for s in (-1, 1):
        for y in (-51, -45):
            paint(cells, (s*5, y, 43 if y == -51 else 44), 0, STEEL)
        # Two rivets and a dark insert sloping with the lower fork leg.
        for z, start in enumerate((-42, -41, -41, -40, -40, -39, -39), 32):
            for y in range(start-1, start+4):
                q = s*11, y, z
                if y in (start, start+1):
                    m = NICKEL if z in (33, 37) else PLASTIC
                    cells[q] = (1, 0, m)
                else:
                    paint(cells, q, 0, PAINT)

def engine(cells):
    for s in (-1, 1):
        # Three stepped louvers on a raked steel plate. The lip rises one
        # voxel and each louver has a narrow black recess beneath it.
        for z, y0 in enumerate((-19,-19,-20,-20,-21,-21,-22,-22,-23,-23,-24,-24), 38):
            for y in range(-25, -15):
                q = s*13, y, z
                if cells.get(q, (0, 0))[1] == 11 and cells[q][2] == PAINT:
                    paint(cells, q, 11, STEEL)
            for dx in range(4):
                q = s*13, y0+dx, z
                if (z in (38, 49) and dx in (0, 3)):
                    continue
                m = (SEAL, PAINT, PAINT, STEEL)[(z-38) % 4]
                if dx == 3:
                    m = HONEY if m == PAINT else STEEL
                if cells.get(q, (0, 11))[1] == 11:
                    cells[q] = (0, 11, m)
        # Separate light strips with a dark gasket. Add fasteners on the
        # battery cage and highlight the pair of bright horizontal ribs.
        for y in range(-10, -1):
            for z in (28, 30, 32):
                paint(cells, (s*14, y, z), 11, CAST if z == 30 else OCHRE)
        for y in (-12, 0):
            for z in (24, 27, 33, 35):
                paint(cells, (s*15, y, z), 11, GUN)
        for z, m in ((43, STEEL), (44, SILVER), (45, CAST), (46, NICKEL)):
            for y in range(-10, -1):
                paint(cells, (s*12, y, z), 11, m)
        # Replace the old fragmented arrow with two linked bands on each
        # side of the swing arm. Preserve the difference in chain-side depth.
        for y in range(30, 40):
            for z in range(20, 26):
                for dist in (11, 14):
                    q = s*dist, y, z
                    if cells.get(q, (0, 0, 0))[2] in (NICKEL, STRIPE):
                        m = STRIPE if 22 <= z <= 24 and y-(z-22) in (32,33,36,37) else NICKEL
                        paint(cells, q, 24, m)


def tread(cells, wheel, cy):
    # Draw an eighth of a tyre against half-integer axle centres. Each row
    # gives the outer step and a cross section, read from centre to shoulder.
    # Alternate a broad crown lug and a pair of shoulder lugs. Recesses
    # have a continuous rubber floor one layer below the running surface.
    profile = [
        (20, '###...'), (20, '###...'), (20, '##....'), (20, '...##.'),
        (19, '..###.'), (19, '####..'), (19, '###...'), (19, '###...'),
        (18, '...##.'), (18, '..###.'), (17, '####..'), (17, '###...'),
        (16, '###...'), (15, '..##..'), (14, '..##..'),
    ]
    # Use the same drawn contour as both upper and side boundary.
    for q, (b, _, m) in list(cells.items()):
        if b == wheel and m in (77, 82) and (q[1]-cy)**2+(q[2]-20.5)**2 >= 18**2:
            del cells[q]
    for sy in (-1, 1):
        for sz in (-1, 1):
            for swap in (False, True):
                for row, (edge, pattern) in enumerate(profile):
                    for step in range(row, edge+1):
                        i, j = (step, row) if swap else (row, step)
                        y, z = int(cy+sy*(i+.5)), int(20.5+sz*(j+.5))
                        radius2 = (i+.5)**2+(j+.5)**2
                        if radius2 < 18**2:
                            continue
                        for x in range(-6, 7):
                            band = abs(x)
                            if band == 6:
                                if wheel == 4 and step == edge-2 and pattern[4] == '#':
                                    cells[x,y,z] = wheel, 23, 82
                                continue
                            if step == edge and pattern[band] == '.':
                                continue
                            if step == edge-1 and band == 5 and pattern[4] == '.':
                                continue
                            material = 82 if step == edge or (band >= 3 and pattern[4] == '#') else 77
                            cells[x,y,z] = wheel, 22 if wheel == 2 else 23, material


def wheels(cells):
    # Keep the brake clearance and axle centres.
    # Colour the two opposing spoke roots like balance weights so rotation
    # can be read even with dark tread. Clean the face of the brake disc.
    for part, cy in [(22, -46.5), (23, 46.5)]:
        tread(cells, 2 if part == 22 else 4, cy)
        for s in (-1, 1):
            for y in range(int(cy)-15, int(cy)+16):
                for z in range(6, 36):
                    dy, dz = y-cy, z-20.5
                    r2 = dy*dy+dz*dz
                    q = (s*5, y, z)
                    if cells.get(q, (0,0,0))[2] in (60, 62, 77) and 185 <= r2 <= 226:
                        m = 62
                        if abs(dy) < 2 and dz > 0:
                            m = WHITE
                        elif abs(dy) < 1 and dz < 0:
                            m = INK
                        paint(cells, q, part, m)
                    if r2 < 55:
                        for x in (6, 7):
                            q = s*x, y, z
                            if cells.get(q, (0,0,0))[2] in (63, 64, 65):
                                m = 65 if r2 > 30 else 64
                                # Six dark fixing points on the rotor.
                                if (abs(dy), abs(dz)) in [(3.5,1.5),(.5,3.5)]:
                                    m = 63
                                paint(cells, q, part, m)
        # Pick out recessed rivets on the sprocket.
        if part == 23:
            for y in (43, 50):
                for z in (18, 23):
                    paint(cells, (10,y,z), part, GUN)


def plate(cells):
    # One flat enamel plate in front of the sloping mount.
    for x in range(-5, 6):
        for z in range(39, 46):
            for y in range(65, 67):
                cells[x, y, z] = 0, 32, IVORY
    for row, line in enumerate(PLATE):
        z = 44-row
        for col, dot in enumerate(line):
            x = 3-col
            q = x, 66, z
            paint(cells, q, 32, INK if dot == '#' else IVORY)
    for s in (-1,1):
        for z in (44, 40):
            paint(cells, (5*s, 66, z), 32, STEEL)
        for z in (48, 49, 50):
            paint(cells, (2*s, 64 if z != 50 else 63, z), 32, 46)
        for x in (8, 12):
            for z in (47, 48):
                paint(cells, (s*x, 63, z), 32, PLASTIC)


def saddle(cells):
    # Three two-row ribs with a one-cell seam instead of a lone raised row.
    for y in range(17, 26):
        for x in range(-6, 7):
            pt = x, y, 54
            if y in (17, 20, 23):
                if cells.get(pt, (0,0))[1] == 30:
                    del cells[pt]
                paint(cells, (x, y, 53), 30, 74)
            else:
                cells[pt] = 0, 30, 75


def refine(cells):
    tank(cells)
    cockpit(cells)
    mudguard(cells)
    engine(cells)
    wheels(cells)
    plate(cells)
    saddle(cells)
