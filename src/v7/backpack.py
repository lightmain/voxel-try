"""V7.2 Backpack & rear belt gear: stepped ivory/slate industrial frame, twin
horizontal glowing core bars, twin vertical side power pods, bottom U-shaped
metal pipe, corrugated black side loops, large taupe rear bag, asymmetric left
bone canister & right baton sleeve + orange flare canister.
"""
from math import radians

from poly import box, buckle, group, pouch, prism, ribbed_hose, taper_box, tube


def build():
    group('03 | Backpack')

    # --- 1. Main chassis & dark structural frame (z=114..148, y=13..25.5) ---
    box('Pack | inner body', (0, 18.2, 130.6), (25.2, 9.8, 30.8), 'coal', chamfer=0.24)
    box('Pack | mid chassis', (0, 20.6, 130.6), (22.8, 7.6, 28.6), 'slate', chamfer=0.22)
    # Recessed yellow internal core glimpsed at top under the black handle (side_head & iso_upper!)
    box('Pack | top yellow core', (0, 20.4, 146.2), (11.2, 5.8, 3.0), 'yellow', chamfer=0.14)
    box('Pack | top vent block', (0, 20.4, 147.4), (5.6, 4.0, 2.2), 'coal', chamfer=0.10)

    # Top arched black carry handle (z=146..151)
    box('Pack | handle top', (0, 20.4, 150.2), (10.8, 3.4, 2.2), 'rubber', chamfer=0.16)
    for s in (-1, 1):
        box(f'Pack | handle leg {s:+d}', (s * 6.0, 20.4, 147.8), (2.4, 3.4, 5.8), 'rubber', chamfer=0.14,
            rot=(0, radians(s * -14), 0))
        # Iconic light-ivory stepped shoulder top-caps / frame rails flanking the handle
        box(f'Pack | top rail {s:+d}', (s * 10.6, 21.8, 144.8), (5.6, 6.2, 4.4), 'ivory', chamfer=0.18)
        box(f'Pack | top rail cap {s:+d}', (s * 10.8, 22.8, 146.6), (4.2, 4.4, 1.4), 'ivory_lt', chamfer=0.10)
        # Outer dark vertical frame spine running full height
        box(f'Pack | spine {s:+d}', (s * 12.6, 20.4, 130.6), (3.0, 8.6, 28.0), 'coal', chamfer=0.18)
        # Inner pale-stone vertical twin slide rails framing upper & center core
        box(f'Pack | inner rail {s:+d}', (s * 5.8, 25.0, 126.4), (2.0, 1.8, 24.4), 'ivory_dk', chamfer=0.12)

    # --- 2. Upper stepped ivory armor lid (z=133.5..143.8, back_torso) ---
    box('Pack | upper lid base', (0, 24.4, 138.6), (14.6, 3.2, 10.6), 'ivory_dk', chamfer=0.20)
    box('Pack | upper lid mid',  (0, 25.6, 139.0), (11.6, 1.8, 7.6), 'ivory_lt', chamfer=0.16)
    box('Pack | upper lid bar',  (0, 26.4, 139.6), (7.4, 0.9, 2.2), 'ivory', chamfer=0.08)
    box('Pack | upper lid slot', (0, 26.4, 136.8), (9.2, 0.8, 1.2), 'stone_dk', chamfer=0.06)
    # Dark side latch clamps gripping upper lid
    for s in (-1, 1):
        box(f'Pack | lid clamp {s:+d}', (s * 10.6, 24.6, 139.8), (3.6, 3.2, 4.4), 'rubber', chamfer=0.14)
        box(f'Pack | lid clamp cap {s:+d}', (s * 10.6, 26.0, 140.4), (2.2, 1.0, 1.8), 'steel_lt', chamfer=0.08)
        box(f'Pack | lid strut {s:+d}', (s * 8.0, 24.8, 138.6), (1.8, 2.4, 10.4), 'steel', chamfer=0.10)

    # --- 3. Center twin horizontal glowing power core (two clearly separated amber bars!) ---
    box('Pack | core bezel', (0, 24.4, 126.6), (11.8, 2.8, 12.2), 'steel_dk', chamfer=0.16)
    box('Pack | core glow bg', (0, 25.3, 126.6), (8.8, 1.4, 10.0), 'gold_dk', chamfer=0.10)
    box('Pack | core bar hi', (0, 26.0, 128.9), (7.6, 1.0, 2.1), 'lamp', chamfer=0.08)
    box('Pack | core bar lo', (0, 26.0, 124.3), (7.6, 1.0, 2.1), 'lamp', chamfer=0.08)
    box('Pack | core mid div', (0, 26.0, 126.6), (8.6, 1.2, 1.9), 'gold', chamfer=0.06)
    # Small accent side block on right edge of glow frame
    box('Pack | core side key', (4.8, 25.6, 128.4), (1.8, 1.6, 2.8), 'steel', chamfer=0.08)

    # --- 4. Twin vertical side power pods with rear & outer vertical glow strips ---
    for s in (-1, 1):
        side = 'L' if s > 0 else 'R'
        px = s * 11.4
        py = 22.8
        # Pod housing (two-tone grey vertical cartridge)
        box(f'PackPod.{side} | top collar', (px, py, 134.8), (5.0, 5.8, 3.6), 'steel_lt', chamfer=0.16)
        box(f'PackPod.{side} | body',       (px, py, 127.6), (4.8, 5.6, 11.6), 'steel_dk', chamfer=0.16)
        box(f'PackPod.{side} | bot collar', (px, py, 121.0), (5.0, 5.8, 3.0), 'coal', chamfer=0.16)
        # Rear vertical glowing bar (seen in back_torso)
        box(f'PackPod.{side} | glow rear',  (px, py + 2.7, 127.6), (2.2, 0.9, 6.8), 'lamp', chamfer=0.08)
        # Outer-side vertical glowing bar (seen in side_torso & iso_upper)
        box(f'PackPod.{side} | glow out',   (px + s * 2.3, py, 127.6), (0.9, 2.4, 6.8), 'lamp', chamfer=0.08)
        box(f'PackPod.{side} | glow rim',   (px + s * 2.2, py, 127.6), (0.7, 3.4, 8.2), 'steel', chamfer=0.08)
        # Upper mounting collar connecting pod to top ivory rail
        prism(f'PackPod.{side} | neck', (px, py, 137.4), 1.7, 2.2, 'steel', sides=8, chamfer=0.08)
        prism(f'PackPod.{side} | nozzle', (px, py, 118.4), 1.6, 2.4, 'taupe', sides=8, chamfer=0.08)

    # --- 5. Bottom U-shaped pale-grey metal pipe (back_torso, z=114..119) ---
    tube('Pack | bottom U-pipe', [
        (-11.4, 23.0, 117.8),
        (-11.4, 24.4, 114.6),
        (-9.4,  24.8, 113.8),
        ( 9.4,  24.8, 113.8),
        ( 11.4, 24.4, 114.6),
        ( 11.4, 23.0, 117.8),
    ], 1.25, 'ivory_dk', sides=8)
    for cx in (-11.4, -5.8, 5.8, 11.4):
        box(f'Pack | pipe clamp {cx:.0f}', (cx, 24.6, 114.2 if abs(cx) < 8 else 117.0),
            (2.4, 2.8, 2.4), 'steel_dk', chamfer=0.10)

    # --- 6. Side dangling corrugated black ribbed hose loops (very prominent in side_torso!) ---
    for s in (-1, 1):
        ribbed_hose(f'Pack | side hose {s:+d}', [
            (s * 13.0, 22.8, 119.0),
            (s * 13.8, 22.8, 113.8),
            (s * 13.6, 20.6, 108.8),
            (s * 13.0, 17.6, 107.8),
            (s * 12.6, 15.2, 110.8),
            (s * 12.2, 15.4, 115.6),
        ], 1.35, 'rubber', ring_count=12, sides=8)

    # --- 7. Large lower rear taupe utility bag (straps clearly proud of flap, no z-fighting!) ---
    box('RearBag | body', (0, 16.6, 104.8), (18.4, 8.6, 11.6), 'taupe', chamfer=0.26)
    box('RearBag | top flap', (0, 17.2, 108.6), (18.8, 8.2, 4.4), 'taupe_lt', chamfer=0.22)
    box('RearBag | bottom step', (0, 16.6, 99.4), (17.6, 8.0, 1.8), 'taupe_dk', chamfer=0.14)
    for s in (-1, 1):
        box(f'RearBag | strap {s:+d}', (s * 5.6, 21.55, 104.8), (2.2, 0.9, 11.4), 'leather_dk', chamfer=0.08)
        buckle(f'RearBag | buckle {s:+d}', (s * 5.6, 22.15, 106.8), 2.8, 2.8, 1.1, 0.6, 'brass',
               rot=(0, 0, radians(180)))
        box(f'RearBag | flap tab {s:+d}', (s * 7.8, 21.45, 106.8), (1.5, 0.7, 1.7), 'brass', chamfer=0.06)

    # --- 8. Asymmetric lower waist attachments (matching back_torso.png!) ---
    # Character LEFT rear-waist (x > 0, viewer's left in back view, also shown in side view):
    # Tall pale-bone octagonal gas/water canister with black top valve
    cx, cy, cz = 12.8, 16.2, 103.0
    prism('Canister.L | body', (cx, cy, cz), 3.3, 12.2, 'ivory_dk', sides=8, chamfer=0.18)
    prism('Canister.L | cap top', (cx, cy, cz + 6.4), 3.5, 1.6, 'steel_lt', sides=8, chamfer=0.12)
    prism('Canister.L | valve', (cx, cy, cz + 8.0), 1.3, 2.2, 'rubber', sides=6, chamfer=0.08)
    prism('Canister.L | cap bot', (cx, cy, cz - 6.4), 3.4, 1.4, 'stone_dk', sides=8, chamfer=0.12)
    prism('Canister.L | ring hi', (cx, cy, cz + 3.4), 3.55, 1.4, 'steel', sides=8, chamfer=0.08)
    box('Canister.L | label', (cx + 2.8, cy + 1.4, cz + 3.4), (1.4, 1.4, 1.2), 'yellow', chamfer=0.05)

    # Character RIGHT rear-waist (x < 0, viewer's right in back view):
    # Slim vertical dark baton/tool sleeve (NOT a duplicate white canister!)
    prism('Baton.R | sleeve', (-12.4, 16.0, 102.8), 1.85, 13.0, 'leather_dk', sides=8, chamfer=0.12)
    prism('Baton.R | cap', (-12.4, 16.0, 109.6), 2.0, 1.6, 'coal', sides=8, chamfer=0.10)
    box('Baton.R | clip', (-12.4, 17.8, 104.0), (1.2, 0.8, 3.0), 'brass', chamfer=0.05)
