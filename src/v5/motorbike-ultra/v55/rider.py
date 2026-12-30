"""Hand edits on the V5.4 32-cell standing rider. +X points to the rider's left."""
from enum import IntEnum


# The V5.4 tables are stable. Keep their IDs, including when a patch changes finish.
class Paint(IntEnum):
    BONE = 83
    ARMOR = 85
    STONE = 86
    NICKEL = 88
    STEEL = 89
    CANVAS = 90
    CUFF = 91
    GOLD = 95
    OCHRE = 96
    YELLOW = 98
    VENT = 99
    FRAME = 102
    RIM = 106
    SHELL = 108
    LAMP = 109
    LEATHER = 110
    PAD = 112
    GUN = 114
    GREY = 116
    BLACK = 118
    RUBBER = 119
    TAPE = 127
    WHITE = 128
    SILVER = 129


def helmet(cells):
    # Trim the white ledge interrupting the raised centre stripe. Restore the
    # dark lower seal around the visor and replace the jagged air intakes.
    for p, (bone, part, m) in list(cells.items()):
        if part != 42:
            continue
        x, y, z = p
        if z == 114 and abs(x) > 1:
            del cells[p]
            continue
        if m == Paint.VENT:
            m = Paint.SHELL
        if z == 106 and y <= 2:
            m = Paint.RUBBER
        if z == 104 and y > 2:
            m = Paint.RIM
        cells[p] = bone, part, m

    for side in (-1, 1):
        cells[side*7, -1, 106] = 17, 42, Paint.RUBBER
        # Two raked vents on the curved shell; place each on the last full cell.
        for z in range(108, 112):
            for y in (-2, -1, 2, 3):
                pos = y + int(z >= 110)
                p = next((side*x, pos, z) for x in range(8, 3, -1)
                         if cells.get((side*x, pos, z), (0, 0))[1] == 42)
                cells[p] = (17, 42, Paint.VENT)

        # Earpiece, dark gasket and polished rim. Give all four corners the
        # same cut and centre the pivot under the vents.
        for z in range(101, 106):
            for y in range(-2, 3):
                t = abs(y) + abs(z-103)
                if t >= 4:
                    continue
                p = side*7, y, z
                if p in cells and cells[p][1] != 41:
                    continue
                color = Paint.NICKEL if max(abs(y), abs(z-103)) == 2 else Paint.RUBBER
                cells[p] = (17, 41, Paint.GOLD if t == 0 else color)

        # The filter cans flank the mask. Each ring loses its four corners and
        # steps one cell back at the cheek. The front carries a recessed grille.
        for z in range(96, 101):
            for x in range(3, 8):
                dx, dz = abs(x-5), abs(z-98)
                if dx+dz == 4:
                    continue
                front = -9 + int(x >= 6)
                rim = max(dx, dz) == 2
                for y in range(front, -5):
                    p = side*x, y, z
                    if p in cells and cells[p][1] != 45:
                        continue
                    if y == front:
                        color = Paint.PAD if rim else (Paint.BLACK if dz else Paint.GREY)
                    elif y == front+1:
                        color = Paint.NICKEL
                    else:
                        color = Paint.GUN
                    cells[p] = (17, 45, color)
        for z in range(97, 101):
            for dx in (0, 1):
                cells[side*dx, -10, z] = (17, 45, Paint.BLACK if z in (97, 99) else Paint.GREY)
    cells.pop((0, -11, 97))


def sleeves(cells):
    # Tuck in the dangling tips of three elbow folds. Do this before the
    # wraparound bands, so the newly exposed sleeve cells also receive tape.
    for p, (bone, _, m) in list(cells.items()):
        x, y, z = p
        if bone in (13, 14, 26, 27) and 70 <= z <= 76:
            if y < -2 or y > 5 or (abs(x) >= 18 and z in (74, 76)):
                del cells[p]

    for p, (bone, part, m) in list(cells.items()):
        if bone not in (13, 14, 26, 27):
            continue
        x, y, z = p
        if m in (Paint.WHITE, Paint.YELLOW) and 67 <= z <= 82:
            m = Paint.CANVAS
        if z in (67, 68, 69, 78, 79, 80) and m in (Paint.CANVAS, Paint.CUFF, Paint.ARMOR):
            if any(cells.get((x+i, y+j, z), (None,))[0] != bone
                   for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                m = Paint.WHITE
        if 65 <= z <= 66 and m in (Paint.CUFF, Paint.WHITE):
            m = Paint.ARMOR
        if z == 89 and abs(x) == 15 and m in (Paint.STEEL, Paint.RUBBER):
            del cells[p]
            continue
        cells[p] = bone, part, m

    # A chamfered shoulder plate with a single high-contrast rank chevron.
    colors = {'s': Paint.STEEL, 'g': Paint.ARMOR, 'o': Paint.YELLOW,
              'w': Paint.SILVER, 'n': Paint.NICKEL}
    badge = (
        '.sssss.',
        'sngggns',
        'sggoggs',
        'sgooogs',
        'soogoos',
        'sgwwwgs',
        '.sssss.',
    )
    for side, bone, part in ((1, 26, 52), (-1, 27, 54)):
        for z, row in zip(range(88, 81, -1), badge):
            for y, pixel in enumerate(row, -2):
                x = 16 if z == 88 else 17
                if pixel == '.':
                    cells.pop((side*x, y, z), None)
                    continue
                # Anchor the relief to the sleeve. Keep its shadow at the cuff.
                for step in range(x-1, 13, -1):
                    p = side*step, y, z
                    if p in cells:
                        break
                    cells[p] = bone, part, Paint.RUBBER
                cells[side*x, y, z] = bone, part, colors[pixel]


def backpack(cells):
    # Connect the two protruding posts with a carry handle. Recess a stamped
    # double bar between the rails and split the lamp into two luminous strips.
    for x in range(-4, 5):
        for y in (11, 12):
            cells[x, y, 94] = 20, 50, Paint.RUBBER if abs(x) < 3 else Paint.FRAME

    for p, (bone, part, m) in list(cells.items()):
        if bone != 20:
            continue
        x, y, z = p
        if y == 15 and 85 <= z <= 89 and abs(x) <= 4:
            if z in (86, 88) and abs(x) <= 2:
                m = Paint.PAD
            elif abs(x) <= 3:
                m = Paint.GREY
        if y == 15 and abs(x) <= 3 and 78 <= z <= 83:
            m = Paint.LAMP if z in (79, 82) else Paint.OCHRE
            if z in (80, 81):
                m = Paint.FRAME if abs(x) >= 3 else Paint.GUN
        if y >= 13 and 7 <= abs(x) <= 10 and 79 <= z <= 83:
            m = Paint.LAMP if abs(x) == 8 and z < 83 else Paint.FRAME
        if 7 <= abs(x) <= 10 and y >= 13 and z in (77, 78, 84):
            m = Paint.STEEL
        cells[p] = bone, part, m

    for side in (-1, 1):
        # Contrasting end caps and a pair of vertical marker lamps.
        for z in range(79, 83):
            for y in range(13, 15):
                cells[side*10, y, z] = 20, 51, Paint.LAMP


def guards(cells):
    # Tuck the corners of the knee plates in. A ledge and paired dark fasteners
    # are more legible from riding distance than the original broken seams.
    for side, bone, part in ((1, 18, 59), (-1, 19, 60)):
        for z in range(30, 41):
            for x in range(4, 12):
                p = next(((side*x, y, z) for y in range(-8, -2)
                          if cells.get((side*x, y, z), (None,))[0] == bone), None)
                if p is None:
                    continue
                if z >= 39:
                    m = Paint.BONE if 6 <= x <= 9 else Paint.STONE
                elif x in (4, 11):
                    m = Paint.ARMOR
                elif z == 38:
                    m = Paint.STONE
                elif z in (33, 37) and x in (6, 9):
                    m = Paint.ARMOR
                elif z <= 32:
                    m = Paint.STONE
                else:
                    m = Paint.BONE
                cells[p] = bone, part, m
        # Fill a shallow dip in the top edge and tuck in its corners.
        for x in range(6, 10):
            cells[side*x, -8, 39] = bone, part, Paint.BONE

    for p, (bone, part, m) in list(cells.items()):
        x, y, z = p
        if bone in (22, 23) and z in (16, 17) and m == Paint.LEATHER:
            if any((x+i, y+j, z) not in cells for i,j in ((1,0),(-1,0),(0,1),(0,-1))):
                m = Paint.TAPE
        if bone in (11, 12) and abs(x) >= 11 and -7 <= y <= -5 and 4 <= z <= 6:
            m = Paint.TAPE
        if part in (57, 58) and abs(x) == 13 and -1 <= y <= 3:
            if z in (52, 53):
                m = Paint.ARMOR
            if z in (50, 51, 52) and y in (0, 1):
                m = Paint.GOLD
        cells[p] = bone, part, m


def refine(cells):
    """Edit just the non-liner rider cells; the calling pipeline owns the rig."""
    helmet(cells)
    sleeves(cells)
    backpack(cells)
    guards(cells)
