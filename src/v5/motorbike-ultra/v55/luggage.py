"""Pixel motifs and small relief cuts for the 32-cell expedition cases.

Coordinates below are measured in the V5.4 rest grid. Work in positive X
and mirror the edits only, so the separate rack mounts stay untouched.
"""
# Material indices in V5.4-motorbike-ultra-32.npz.
BLACK, GUN = 0, 2                         # alloy hardware
NICKEL, SILVER, STEEL = 12, 13, 14       # brushed metal
GOLD, GRAPHITE, SLATE, LID, YELLOW = range(15, 20)
OCHRE_INK, DARK_INK, YELLOW_INK = 28, 29, 31
RUBBER = 69
BELT_EDGE, BELT = 79, 80


def _pannier(put):
    # Two continuous tie-downs around the case. The original sampling left
    # different widths on the front and rear belts and lost two of the locks.
    for y in (40, 53):
        for j in range(y-1, y+2):
            web = BELT_EDGE if j == y-1 else BELT
            for x in range(13, 26):
                put(x, j, 52, web)
            for z in range(35, 52):
                put(25, j, z, web)
            for z in (36, 37, 38, 47, 48, 49, 50):
                slot = j == y and z in (37, 48, 49)
                put(26, j, z, BLACK if slot else NICKEL)
            for x in (18, 19, 20):
                put(x, j, 52, GOLD if j == y else BLACK)
    for y in range(42, 52):
        for x in range(13, 26):
            put(x, y, 52, None)
        for z in range(49, 52):
            # Ten cells across, two dark diagonals two cells wide.
            put(25, y, z, DARK_INK if y-(z-49) in (43, 44, 47, 48) else YELLOW_INK)
        for z in range(39, 45):
            mat = LID
            if 43 <= y <= 50 and 40 <= z <= 43:
                mat = DARK_INK if y in (44, 45, 48, 49) and z in (41, 42) else YELLOW_INK
            put(25, y, z, mat)

    for y, step in ((33, 1), (60, -1)):
        # A squared U with a central stud, painted flush with the end panel.
        for x in range(16, 23):
            for z in range(39, 45):
                if step > 0:
                    put(x, y, z, None)
                mark = (17 <= x <= 21 and 40 <= z <= 43 and
                        (x in (17, 21) or z == 40 or (x == 19 and z == 42)))
                put(x, 34 if step > 0 else 60, z, OCHRE_INK if mark else SLATE)
            for z in range(48, 52):
                put(x, y, z, GOLD if 17 <= x <= 21 else NICKEL)
        # The front and rear catches stop at the black gasket.
        for x in (18, 19, 20):
            for z in (47, 48, 49):
                put(x, y-step, z, BLACK if x == 19 and z == 48 else GUN)
        # Wrap the metal shoes onto the side and clip the lid corners.
        for x in (13, 25):
            put(x, y, 51, None)
            for z in range(48, 51):
                put(x, y, z, NICKEL)
        for x in (14, 15, 23, 24):
            put(x, y, 51, NICKEL)
            put(x, 34 if step > 0 else 60, 38, RUBBER if x in (14, 24) else SLATE)
        for j in range(1, 4):
            for z in (35, 36, 37, 48, 49, 50, 51):
                put(25, y+step*j, z, NICKEL)
        for j in (1, 2):
            for z in range(38, 47):
                put(25, y+step*j, z, RUBBER)
        put(25, y+step*3, 38, None)
        put(24, y+step*3, 38, SLATE)
        for z in (36, 37):
            put(25, y+step*4, z, None)
            put(24, y+step*4, z, GRAPHITE)
    # Remove two leftover tabs at the forward edge of the weather seal.
    for x in (14, 24):
        put(x, 33, 46, None)


def _trunk(put):
    # Top ribs run below two uninterrupted silver retainers.
    for y in (42, 55):
        for j in (y, y+1):
            for x in range(1, 14):
                put(x, j, 72, NICKEL)
        # Raised three-wide cam locks, with a keyway in each metal face.
        c = y if y == 42 else y+1
        for j in range(c-1, c+2):
            for z in range(56, 61):
                put(14, j, z, BLACK if (j == c and z in (58, 59)) else STEEL)
            for z in range(66, 71):
                put(14, j, z, GUN if (j == c and z in (67, 68)) else SILVER)

    # Hook and checkerboard from the cargo stencil on the reference.
    badge = ('...##..##',
             '.#.##..##',
             '###..##..',
             '.###.##..',
             '..#######')
    for dz, row in enumerate(badge):
        for dy, pixel in enumerate(row):
            put(13, 45+dy, 64-dz, DARK_INK if pixel == '#' else YELLOW)

    for y in (37, 61):
        for x in (1, 13):
            put(x, y, 71, None)
        # Keep the bottom shoes as single pieces and trim stray corner dots.
        for x in (1, 2, 3, 11, 12, 13):
            for z in (56, 57, 58):
                put(x, y, z, NICKEL)
            put(x, y, 59, GOLD if x in (1, 2, 12, 13) else YELLOW)
        for j in (1, 2):
            yy = y+j if y == 37 else y-j
            for z in (56, 57, 58):
                put(13, yy, z, NICKEL)
            put(13, yy, 59, YELLOW)

    # Inset a dark hand well behind a bright freestanding handle. Empty
    # space between the handle and the case separates them even in profile.
    for x in range(3, 12):
        end = x in (3, 11)
        for z in range(61, 65):
            put(x, 37, z, STEEL if end else RUBBER)
            put(x, 36, z, NICKEL if end else None)
            put(x, 35, z, None)
        put(x, 35, 63, STEEL if end else SILVER)
    for x in (3, 11):
        put(x, 35, 62, GUN)
    # A rear clasp spanning the gasket. Avoid breaking up the plain panels.
    for x in (7, 8, 9):
        for z in range(57, 72):
            mat = NICKEL if z >= 66 or z <= 60 else BELT
            if x == 8 and z in (58, 67, 68):
                mat = BLACK
            put(x, 62, z, mat)


def refine(cells):
    """Change only the four luggage parts in the bike's non-liner grid."""
    for sign, pannier, trunk in ((1, (6, 37), (8, 39)), (-1, (7, 38), (9, 40))):
        for owner, edit in ((pannier, _pannier), (trunk, _trunk)):
            def put(x, y, z, material):
                p = (x*sign, y, z)
                if p in cells and cells[p][:2] != owner:
                    raise ValueError(f'Unexpected part at {p}: {cells[p]}')
                if material is None:
                    cells.pop(p, None)
                else:
                    cells[p] = (*owner, material)

            edit(put)
