"""Single wide yellow top case and symmetric grey side panniers."""
from forge import beveled_case, box, chamfer_box, group, rx
from specs import (
    PANNIER_CENTER_YZ, PANNIER_SIZE, PANNIER_X, SIDES, TOP_CASE_CENTER,
    TOP_CASE_SIZE,
)


def _top_case():
    group('18 Top case')
    cx, cy, cz = TOP_CASE_CENTER
    w, d, h = TOP_CASE_SIZE
    hw, hd, hh = w * 0.5, d * 0.5, h * 0.5

    # Main bright pioneer yellow expedition case body (single wide box matching front/side/back views!)
    beveled_case('TopCase | body', (cx, cy, cz), (w, d, h), 'yellow', c=1.8)
    # Slightly darker bottom tray & subtle top lid chamfer highlight
    box('TopCase | bottom tray', (cx, cy, cz - hh + 1.4), (w - 1.2, d - 1.2, 3.0), 'gold')
    box('TopCase | lid rim', (cx, cy, cz + hh - 4.4), (w + 0.8, d + 0.8, 1.8), 'gun')
    box('TopCase | lid top pad', (cx, cy, cz + hh - 0.8), (w - 3.0, d - 3.0, 1.8), 'yellow')
    # Silver protective corner trim bands (kept flush with lid top height!)
    for sx in SIDES:
        for sy in SIDES:
            for sz in SIDES:
                z_pos = cz + (hh - 2.2) if sz > 0 else cz - (hh - 1.4)
                box(
                    f'TopCase | corner {sx}_{sy}_{sz}',
                    (cx + sx * (hw - 1.4), cy + sy * (hd - 1.4), z_pos),
                    (3.8, 3.8, 3.4),
                    'silver' if sz > 0 else 'steel',
                )

    # Two dark vertical straps on front & back faces (x = ±12.6, ref_back.png!)
    for sx in SIDES:
        px = cx + sx * 12.6
        for sy in SIDES:
            py = cy + sy * (hd + 0.5)
            box(f'TopCase | strap fb {sx}_{sy}', (px, py, cz), (3.4, 2.0, h + 1.0), 'gun')
            box(f'TopCase | latch fb {sx}_{sy}', (px, py + sy * 0.6, cz + 6.5), (4.0, 1.8, 4.6), 'silver')
            box(f'TopCase | foot fb {sx}_{sy}', (px, py + sy * 0.5, cz - 8.5), (4.0, 1.8, 3.6), 'silver')
        # Top strap spanning across lid
        box(f'TopCase | strap top {sx}', (px, cy, cz + hh + 0.5), (3.4, d + 0.6, 1.8), 'gun')

    # Two dark vertical straps on left & right side faces (y = cy ± 10.6, ref_side.png!)
    for sy in SIDES:
        py = cy + sy * 10.6
        for sx in SIDES:
            px = cx + sx * (hw + 0.5)
            box(f'TopCase | strap side {sx}_{sy}', (px, py, cz), (2.0, 3.2, h - 0.6), 'silver')
            box(f'TopCase | strap band {sx}_{sy}', (px + sx * 0.3, py, cz), (1.8, 1.8, h - 4.0), 'gun')
            box(f'TopCase | latch side {sx}_{sy}', (px + sx * 0.7, py, cz + 6.5), (1.8, 3.8, 4.2), 'silver')
            box(f'TopCase | dot side {sx}_{sy}', (px + sx * 0.8, py, cz - 8.5), (1.6, 3.4, 3.4), 'gun')

    # Rear face: dark recessed horizontal carry handle + center twin small latch clasps (ref_back.png!)
    box('Decal | topcase handle', (cx, cy + hd + 0.3, cz - 2.0), (10.5, 1.4, 3.4), 'slate')
    box('TopCase | back latch L', (cx - 6.0, cy + hd + 0.6, cz + hh - 4.5), (2.4, 1.8, 3.8), 'silver')
    box('TopCase | back latch R', (cx + 6.0, cy + hd + 0.6, cz + hh - 4.5), (2.4, 1.8, 3.8), 'silver')
    box('Decal | topcase bolt L', (cx - 16.5, cy + hd + 0.2, cz - 6.5), (1.8, 1.2, 1.8), 'gun')
    box('Decal | topcase bolt R', (cx + 16.5, cy + hd + 0.2, cz - 6.5), (1.8, 1.2, 1.8), 'gun')

    # Left & right side faces: center lid seam bar (stencil logo stamped razor-sharp in voxelize.py)
    for sx in SIDES:
        px = cx + sx * (hw + 0.2)
        box(f'TopCase | side clasp {sx}', (px + sx * 0.4, cy, cz + hh - 4.4), (1.8, 12.0, 2.0), 'gun')


def _pannier(side):
    tag = 'L' if side > 0 else 'R'
    col = '19 Pannier L' if side > 0 else '20 Pannier R'
    group(col)
    cx = side * PANNIER_X
    cy, cz = PANNIER_CENTER_YZ
    w, d, h = PANNIER_SIZE
    hw, hd, hh = w * 0.5, d * 0.5, h * 0.5

    # Main industrial cool slate-grey body
    beveled_case(f'Pannier | body {tag}', (cx, cy, cz), (w, d, h), 'steel', c=1.6)
    # Lighter silver chamfered lid cap & bottom guard tray (ref_side & ref_iso!)
    box(f'Pannier | lid {tag}', (cx, cy, cz + hh - 2.4), (w + 0.4, d + 0.4, 5.0), 'nickel')
    box(f'Pannier | lid top {tag}', (cx, cy, cz + hh - 0.5), (w - 2.4, d - 2.4, 1.8), 'silver')
    box(f'Pannier | lid seam {tag}', (cx, cy, cz + hh - 5.2), (w + 0.8, d + 0.8, 1.6), 'gun')
    box(f'Pannier | bottom tray {tag}', (cx, cy, cz - hh + 1.4), (w - 0.6, d - 0.6, 3.0), 'slate')

    # Two thick dark vertical reinforcement straps on outer & inner side faces
    for sy in SIDES:
        py = cy + sy * 11.4
        px_out = cx + side * (hw + 0.5)
        box(f'Pannier | strap out {tag} {sy}', (px_out, py, cz), (2.2, 3.8, h + 1.2), 'gun')
        box(f'Pannier | latch out {tag} {sy}', (px_out + side * 0.7, py, cz + 7.4), (1.8, 4.4, 4.6), 'silver')
        box(f'Pannier | clamp bot {tag} {sy}', (px_out + side * 0.6, py, cz - 9.8), (1.8, 4.2, 3.8), 'steel')
        box(f'Pannier | strap top {tag} {sy}', (cx, py, cz + hh + 0.5), (w + 0.8, 3.8, 1.8), 'gun')
        # Corner caps
        for sz in SIDES:
            box(
                f'Pannier | corner {tag} {sy}_{sz}',
                (cx + side * (hw - 0.8), cy + sy * (hd - 1.2), cz + sz * (hh - 1.4)),
                (3.8, 4.2, 4.2), 'slate',
            )

    # Outer side face: upper recessed panel (hazard stripes & twin-square emblem stamped in voxelize.py)
    px_face = cx + side * (hw + 0.3)
    box(f'Pannier | hazard bar {tag}', (px_face, cy, cz + 7.8), (1.4, 17.5, 2.8), 'gun')
    # Subtle darker outer vertical panel bands
    box(f'Decal | side panel pad {tag}', (px_face + side * 0.1, cy - 17.5, cz - 2.0), (0.8, 4.8, 11.5), 'slate')
    box(f'Decal | side panel pad2 {tag}', (px_face + side * 0.1, cy + 17.5, cz - 2.0), (0.8, 4.8, 11.5), 'slate')

    # Front & rear end faces: vertical strap & latch (yellow lid tab & 'H' emblem stamped in voxelize.py)
    for sy in SIDES:
        py_face = cy + sy * (hd + 0.3)
        box(f'Pannier | end strap {tag} {sy}', (cx, py_face + sy * 0.2, cz), (3.4, 1.8, h + 0.8), 'gun')
        box(f'Pannier | end latch {tag} {sy}', (cx, py_face + sy * 0.6, cz + 6.5), (4.0, 1.6, 4.2), 'silver')
        # Small top-lid yellow handle nub
        box(f'Pannier | top nub {tag} {sy}', (cx, cy + sy * 17.5, cz + hh + 0.6), (4.0, 2.8, 1.4), 'yellow')


def build():
    _top_case()
    for s in SIDES:
        _pannier(s)
