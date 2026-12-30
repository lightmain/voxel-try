"""Master dimensions and joint landmarks for V5.1-motorbike (in centimetres).

Matches V5.1 worker voxel scale: 180 cm = 152 voxels -> cell_cm = 180 / 152.
Convention: -Y forward, +Y rear, +X rider's left, -X rider's right, +Z up.
Ground contact: z = 0 (voxel bottom layer center at z = 0, face at z = -0.5).
"""
from math import atan2, degrees

SCALE = 152.0 / 180.0
CELL_CM = 180.0 / 152.0

# Target overall height ~138 cm (tire bottom z=0 to mirror top z=138)
HEIGHT_CM = 138.0

# Wheels (65 cm diameter, 144 cm wheelbase)
TIRE_R = 32.5
AXLE_Z = TIRE_R
FRONT_Y = -72.0
REAR_Y = 72.0
FRONT_TIRE_W = 18.0
REAR_TIRE_W = 20.0
RIM_R_OUT = 23.0
RIM_R_IN = 18.8
HUB_R = 6.2
SPOKE_COUNT = 8

# Front fork geometry (rake ~22.1 deg, measured from side turnaround)
FORK_X = 12.6
FORK_TOP_Y = -44.0
FORK_TOP_Z = 101.0
FORK_DY = FORK_TOP_Y - FRONT_Y   # +28.0 cm
FORK_DZ = FORK_TOP_Z - AXLE_Z    # +68.5 cm
RAKE_RAD = atan2(FORK_DY, FORK_DZ)
RAKE_DEG = degrees(RAKE_RAD)     # ~22.23 deg

# Steering head axis (slightly behind fork tubes by triple-clamp offset ~2.5 cm)
STEER_OFFSET_Y = 2.8
STEER_HEAD = (0.0, FORK_TOP_Y + STEER_OFFSET_Y, 96.0)
STEER_TAIL = (0.0, FORK_TOP_Y + STEER_OFFSET_Y + 6.1, 111.0)


def fork_pt(z, x=0.0):
    """Point along the fork tube centerline at height z."""
    t = (z - AXLE_Z) / FORK_DZ
    return (x, FRONT_Y + t * FORK_DY, z)


# Swingarm pivot
SWING_PIVOT = (0.0, 23.0, 41.0)
SWING_X = 14.2

# Kickstand pivot (rider's left, +X)
KICK_PIVOT = (13.8, 16.0, 25.0)
KICK_FOOT = (21.5, 13.0, 0.0)

# Luggage anchor centers (matching grid_front/side/back)
TOP_CASE_CENTER = (0.0, 77.0, 101.5)
TOP_CASE_SIZE = (42.0, 40.0, 25.0)
PANNIER_X = 26.8
PANNIER_CENTER_YZ = (73.0, 69.5)
PANNIER_SIZE = (15.5, 44.0, 27.5)

SIDES = (-1, 1)  # -1 = right (.R), +1 = left (.L)
