"""Front and rear knobby wheels, stepped gold rims, 8 spokes, hubs, rotors, and sprocket."""
from math import cos, pi, radians, sin

from forge import (
    bar, box, cyl, group, hollow_cyl, mesh, revolved_ring, rod, rx,
)
from specs import (
    AXLE_Z, FORK_X, FRONT_TIRE_W, FRONT_Y, HUB_R, REAR_TIRE_W, REAR_Y,
    RIM_R_IN, RIM_R_OUT, SIDES, SPOKE_COUNT, SWING_X, TIRE_R,
)


def _build_wheel(col_name, label, y_pos, tire_w, is_front):
    group(col_name)
    hw = tire_w * 0.5
    center = (0.0, y_pos, AXLE_Z)

    # 1. Tire carcass (stepped heavy off-road cross-section matching voxel turnaround)
    carcass_hw = hw - 0.9
    r_bead = RIM_R_OUT - 0.6
    r_side = 27.6
    r_crown = 30.6
    r_center = 30.9
    profile_tire = [
        (r_bead, -carcass_hw + 1.8),
        (r_bead + 1.4, -carcass_hw + 0.6),
        (r_side, -carcass_hw),
        (r_crown - 0.6, -carcass_hw + 0.3),
        (r_crown, -carcass_hw + 1.8),
        (r_center, -carcass_hw * 0.45),
        (r_center, carcass_hw * 0.45),
        (r_crown, carcass_hw - 1.8),
        (r_crown - 0.6, carcass_hw - 0.3),
        (r_side, carcass_hw),
        (r_bead + 1.4, carcass_hw - 0.6),
        (r_bead, carcass_hw - 1.8),
    ]
    revolved_ring(f'{label} | tire carcass', center, profile_tire, 'sidewall', axis=(1, 0, 0), n=48)

    # 2. Knobby tread blocks (32 circumferential lugs, 3-row staggered + shoulder lugs)
    n_lugs = 32
    # Center row (k=16 sits flat at bottom z = 0)
    center_w = 7.4 if is_front else 8.4
    side_w = 3.8 if is_front else 4.2
    side_x = center_w * 0.5 + side_w * 0.5 + 0.7
    sh_x = hw - 0.9
    for i in range(n_lugs):
        a = 2.0 * pi * i / n_lugs
        deg = -i * 360.0 / n_lugs
        # Direction vector in YZ plane: a=0 -> +Z (top), a=pi -> -Z (bottom)
        cy = y_pos - sin(a)
        cz = AXLE_Z + cos(a)
        rot = rx(-deg)

        # Center lug: outer radius exactly TIRE_R so bottom lug at a=pi sits flush on z=0
        r_mid = 30.7
        h_lug = (TIRE_R - r_mid) * 2.0  # 3.6 cm radial thickness -> penetrates carcass cleanly
        # Actually inner = 29.3, outer = 32.5 -> h = 3.2, mid = 30.9
        r_c = TIRE_R - 1.6
        box(
            f'{label} | tread center {i:02d}',
            (0.0, y_pos - r_c * sin(a), AXLE_Z + r_c * cos(a)),
            (center_w, 3.85, 3.2),
            'rubber',
            rot=rx(i * 360.0 / n_lugs),
        )

        # Flanking staggered lugs (half-pitch offset)
        a2 = 2.0 * pi * (i + 0.5) / n_lugs
        r_s = TIRE_R - 2.25  # outer 31.85 -> crown curve, never dips below z=0
        for s in SIDES:
            box(
                f'{label} | tread side {i:02d} {"L" if s > 0 else "R"}',
                (s * side_x, y_pos - r_s * sin(a2), AXLE_Z + r_s * cos(a2)),
                (side_w, 3.7, 3.2),
                'rubber',
                rot=rx((i + 0.5) * 360.0 / n_lugs),
            )

        # Chunky rectangular sidewall shoulder blocks (matching ref_front/ref_iso)
        if i % 2 == 0:
            r_sh = 28.0
            for s in SIDES:
                box(
                    f'{label} | shoulder lug {i:02d} {"L" if s > 0 else "R"}',
                    (s * sh_x, y_pos - r_sh * sin(a), AXLE_Z + r_sh * cos(a)),
                    (2.0, 5.2, 3.4),
                    'rubber',
                    rot=rx(i * 360.0 / n_lugs),
                )

    # 3. Stepped metallic gold/yellow rim barrel + dark inner bead lip + ochre inner bevel
    rim_hw = carcass_hw - 1.1
    profile_rim = [
        (RIM_R_IN, -rim_hw + 1.8),
        (RIM_R_IN + 1.0, -rim_hw + 0.6),
        (RIM_R_OUT - 1.2, -rim_hw + 0.2),
        (RIM_R_OUT, -rim_hw - 0.35),
        (RIM_R_OUT, -rim_hw + 0.9),
        (RIM_R_OUT - 1.1, -rim_hw + 1.4),
        (RIM_R_OUT - 1.1, rim_hw - 1.4),
        (RIM_R_OUT, rim_hw - 0.9),
        (RIM_R_OUT, rim_hw + 0.35),
        (RIM_R_OUT - 1.2, rim_hw - 0.2),
        (RIM_R_IN + 1.0, rim_hw - 0.6),
        (RIM_R_IN, rim_hw - 1.8),
    ]
    revolved_ring(f'{label} | rim barrel', center, profile_rim, 'gold', axis=(1, 0, 0), n=40)

    # Brighter yellow outer rim lip highlight ring & dark shadow inner flange
    for s in SIDES:
        hollow_cyl(
            f'{label} | rim lip {"L" if s > 0 else "R"}',
            (s * (rim_hw - 0.1), y_pos, AXLE_Z),
            RIM_R_OUT - 1.9, RIM_R_OUT + 0.1, 1.4, 'yellow', axis=(1, 0, 0), n=36,
        )
        hollow_cyl(
            f'{label} | rim shade {"L" if s > 0 else "R"}',
            (s * (rim_hw - 0.9), y_pos, AXLE_Z),
            RIM_R_IN - 0.3, RIM_R_IN + 1.4, 1.8, 'ochre', axis=(1, 0, 0), n=36,
        )

    # 4. 8 chunky industrial spokes with flared rim gussets (matching ref_side.png!)
    spoke_thick_x = 6.4 if is_front else 7.2
    for i in range(SPOKE_COUNT):
        a = 2.0 * pi * i / SPOKE_COUNT
        deg = i * 360.0 / SPOKE_COUNT
        # Main ochre-gold spoke beam
        r_mid = 12.6
        box(
            f'{label} | spoke {i}',
            (0.0, y_pos - r_mid * sin(a), AXLE_Z + r_mid * cos(a)),
            (spoke_thick_x, 3.8, 14.0),
            'gold',
            rot=rx(deg),
        )
        # Outer ochre rib ridge + flared rim gusset block
        r_gus = 18.0
        box(
            f'{label} | spoke gusset {i}',
            (0.0, y_pos - r_gus * sin(a), AXLE_Z + r_gus * cos(a)),
            (spoke_thick_x + 2.0, 5.4, 3.4),
            'ochre',
            rot=rx(deg),
        )
        r_rib = 11.8
        for s in SIDES:
            box(
                f'{label} | spoke rib {i} {"L" if s > 0 else "R"}',
                (s * (spoke_thick_x * 0.5 - 0.2), y_pos - r_rib * sin(a), AXLE_Z + r_rib * cos(a)),
                (1.6, 2.2, 11.2),
                'yellow',
                rot=rx(deg),
            )

    # 5. Central hub & axle (spans across to meet fork/swingarm axle bosses)
    axle_span = (FORK_X - 1.2) * 2.0 if is_front else (SWING_X - 0.6) * 2.0
    hub_span = tire_w - 0.8
    cyl(f'{label} | hub core', center, HUB_R, hub_span, 'gun', axis=(1, 0, 0), n=24)
    cyl(f'{label} | hub collar', center, HUB_R + 1.4, hub_span - 3.6, 'slate', axis=(1, 0, 0), n=24)
    cyl(f'{label} | axle shaft', center, 3.4, axle_span + 1.6, 'steel', axis=(1, 0, 0), n=16)
    for s in SIDES:
        cyl(
            f'{label} | hub flange {"L" if s > 0 else "R"}',
            (s * (hub_span * 0.5 - 0.4), y_pos, AXLE_Z),
            HUB_R + 2.4, 2.0, 'steel', axis=(1, 0, 0), n=20,
        )

    # 6. Brake rotors / rear drive sprocket
    rotor_x = 9.4 if is_front else 10.6
    if is_front:
        for s in SIDES:
            tag = 'L' if s > 0 else 'R'
            hollow_cyl(
                f'{label} | brake rotor {tag}',
                (s * rotor_x, y_pos, AXLE_Z),
                10.4, 14.2, 1.6, 'silver', axis=(1, 0, 0), n=32,
            )
            hollow_cyl(
                f'{label} | rotor carrier {tag}',
                (s * (rotor_x - 0.15), y_pos, AXLE_Z),
                8.8, 10.6, 1.6, 'slate', axis=(1, 0, 0), n=24,
            )
            # 6 slim radial carrier arms so open negative space shows around hub
            for k in range(6):
                ak = 2.0 * pi * k / 6 + 0.26
                box(
                    f'{label} | rotor arm {tag} {k}',
                    (s * (rotor_x - 0.2), y_pos - 7.8 * sin(ak), AXLE_Z + 7.8 * cos(ak)),
                    (1.7, 2.1, 4.2), 'gun', rot=rx(k * 60.0 + 15.0),
                )
            # Drill slots (dark thin markers) & carrier floating bobbins
            for k in range(12):
                ak = 2.0 * pi * k / 12
                cyl(
                    f'Decal | {label} rotor slot {tag} {k}',
                    (s * (rotor_x + 0.65), y_pos - 12.3 * sin(ak), AXLE_Z + 12.3 * cos(ak)),
                    0.8, 0.8, 'gun', axis=(1, 0, 0), n=8,
                )
            for k in range(6):
                ak = 2.0 * pi * k / 6 + 0.25
                cyl(
                    f'{label} | rotor bobbin {tag} {k}',
                    (s * (rotor_x + 0.35), y_pos - 9.8 * sin(ak), AXLE_Z + 9.8 * cos(ak)),
                    1.15, 2.1, 'nickel', axis=(1, 0, 0), n=8,
                )
    else:
        # Left (+X): large toothed drive sprocket with airy 6-arm carrier
        hollow_cyl(
            f'{label} | drive sprocket',
            (rotor_x, y_pos, AXLE_Z),
            9.6, 13.4, 1.8, 'silver', axis=(1, 0, 0), n=32,
        )
        for k in range(6):
            ak = 2.0 * pi * k / 6
            box(
                f'{label} | sprocket arm {k}',
                (rotor_x - 0.1, y_pos - 8.0 * sin(ak), AXLE_Z + 8.0 * cos(ak)),
                (1.8, 2.2, 4.6), 'steel', rot=rx(k * 60.0),
            )
        for k in range(18):
            ak = 2.0 * pi * k / 18
            box(
                f'{label} | sprocket tooth {k}',
                (rotor_x, y_pos - 13.9 * sin(ak), AXLE_Z + 13.9 * cos(ak)),
                (1.8, 1.5, 1.8), 'nickel', rot=rx(k * 360.0 / 18),
            )
        for k in range(6):
            ak = 2.0 * pi * k / 6
            cyl(
                f'Decal | {label} sprocket bolt {k}',
                (rotor_x + 0.7, y_pos - 10.8 * sin(ak), AXLE_Z + 10.8 * cos(ak)),
                1.0, 0.9, 'gun', axis=(1, 0, 0), n=8,
            )
        # Right (-X): rear brake rotor
        hollow_cyl(
            f'{label} | brake rotor R',
            (-rotor_x, y_pos, AXLE_Z),
            8.8, 13.2, 1.8, 'silver', axis=(1, 0, 0), n=28,
        )
        hollow_cyl(
            f'{label} | rotor carrier R',
            (-rotor_x + 0.2, y_pos, AXLE_Z),
            5.8, 9.2, 1.8, 'slate', axis=(1, 0, 0), n=20,
        )


def build():
    _build_wheel('01 Front wheel', 'Front', FRONT_Y, FRONT_TIRE_W, True)
    _build_wheel('02 Rear wheel', 'Rear', REAR_Y, REAR_TIRE_W, False)
