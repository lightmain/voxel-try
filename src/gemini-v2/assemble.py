"""
Assembler for Exoplanet Pioneer v2 (Fixed Single-Scale Hybrid Voxel, VOX = 0.010 m).
Defines the articulated Armature skeleton (rest pose + concept-art A-pose),
compiles all modular VoxelParts into scene_data.npz + scene_meta.json,
and prints thorough mesh/weight/scale diagnostics.
"""

from __future__ import annotations

import json
import os
import numpy as np

from vox_engine import PALETTE, VOX
from parts_head import build_head_parts
from parts_torso import build_backpack, build_chest_rig, build_torso_core
from parts_limbs import build_limb_parts
from parts_gear import build_gear_parts


# Skeleton in REST POSE (coordinates in integer voxel units; multiplied by VOX = 0.010 m).
# pose_rot_deg = (rx, ry, rz) in WORLD-ALIGNED axes (relative to parent bone):
#   -rx pitches a downward (-Z) limb FORWARD (-Y); +rx pitches BACKWARD (+Y)
#   +ry rolls a downward (-Z) limb RIGHT (-X);     -ry rolls LEFT (+X)
#   +rz yaws front (-Y) toward LEFT (+X);          -rz yaws toward RIGHT (-X)
BONES = [
    {"name": "Root",        "parent": None,          "head": (  0.0, 0.0,   0.0), "tail": (  0.0, 0.0,  16.0), "pose_rot_deg": (  0.0,   0.0,  0.0)},
    {"name": "Pelvis",      "parent": "Root",        "head": (  0.0, 0.2,  82.0), "tail": (  0.0, 0.2,  96.0), "pose_rot_deg": (  0.0,   0.0,  0.0)},
    {"name": "Spine_Lower", "parent": "Pelvis",      "head": (  0.0, 0.2,  96.0), "tail": (  0.0, 0.2, 118.0), "pose_rot_deg": (  0.0,   0.0,  0.0)},
    {"name": "Spine_Upper", "parent": "Spine_Lower", "head": (  0.0, 0.2, 118.0), "tail": (  0.0, 0.3, 146.0), "pose_rot_deg": (  0.0,   0.0,  0.0)},
    {"name": "Neck",        "parent": "Spine_Upper", "head": (  0.0, 0.5, 146.0), "tail": (  0.0, 0.5, 155.0), "pose_rot_deg": (  0.0,   0.0,  0.0)},
    {"name": "Head",        "parent": "Neck",        "head": (  0.0, 0.5, 155.0), "tail": (  0.0, 0.5, 180.0), "pose_rot_deg": (  0.0,   0.0,  0.0)},

    # Right Arm (-X) — straight vertical in rest, natural A-pose with bent forward forearm!
    {"name": "UpperArm_R",  "parent": "Spine_Upper", "head": (-20.0, 0.5, 138.0), "tail": (-20.0, 0.5, 111.0), "pose_rot_deg": (  4.0,  19.0,  0.0)},
    {"name": "ElbowPad_R",  "parent": "UpperArm_R",  "head": (-20.0, 0.5, 111.0), "tail": (-20.0, 4.5, 111.0), "pose_rot_deg": (-10.0,  -2.0,  0.0)},
    {"name": "Forearm_R",   "parent": "UpperArm_R",  "head": (-20.0, 0.5, 111.0), "tail": (-20.0, 0.5,  86.0), "pose_rot_deg": (-20.0,  -4.0,  0.0)},
    {"name": "Hand_R",      "parent": "Forearm_R",   "head": (-20.0, 0.5,  86.0), "tail": (-20.0, 0.5,  72.0), "pose_rot_deg": (  8.0, -12.0,  0.0)},

    # Left Arm (+X) — exact mirror of Right Arm
    {"name": "UpperArm_L",  "parent": "Spine_Upper", "head": ( 20.0, 0.5, 138.0), "tail": ( 20.0, 0.5, 111.0), "pose_rot_deg": (  4.0, -19.0,  0.0)},
    {"name": "ElbowPad_L",  "parent": "UpperArm_L",  "head": ( 20.0, 0.5, 111.0), "tail": ( 20.0, 4.5, 111.0), "pose_rot_deg": (-10.0,   2.0,  0.0)},
    {"name": "Forearm_L",   "parent": "UpperArm_L",  "head": ( 20.0, 0.5, 111.0), "tail": ( 20.0, 0.5,  86.0), "pose_rot_deg": (-20.0,   4.0,  0.0)},
    {"name": "Hand_L",      "parent": "Forearm_L",   "head": ( 20.0, 0.5,  86.0), "tail": ( 20.0, 0.5,  72.0), "pose_rot_deg": (  8.0,  12.0,  0.0)},

    # Right Leg (-X) — straight vertical in rest, subtle heroic outward stance + S-curve + flat boot!
    {"name": "Thigh_R",     "parent": "Pelvis",      "head": (-11.0, 0.2,  80.0), "tail": (-11.0, 0.2,  49.0), "pose_rot_deg": ( -3.5,   8.0,  0.0)},
    {"name": "KneePad_R",   "parent": "Thigh_R",     "head": (-11.0, 0.2,  49.0), "tail": (-11.0,-4.0,  49.0), "pose_rot_deg": (  6.0,  -2.2,  0.0)},
    {"name": "Shin_R",      "parent": "Thigh_R",     "head": (-11.0, 0.2,  49.0), "tail": (-11.0, 0.2,  22.0), "pose_rot_deg": ( 12.5,  -4.5,  0.0)},
    {"name": "Boot_R",      "parent": "Shin_R",      "head": (-11.0, 0.2,  22.0), "tail": (-11.0, 0.2,   0.0), "pose_rot_deg": ( -9.0,  -3.5, -5.0)},

    # Left Leg (+X) — exact mirror of Right Leg
    {"name": "Thigh_L",     "parent": "Pelvis",      "head": ( 11.0, 0.2,  80.0), "tail": ( 11.0, 0.2,  49.0), "pose_rot_deg": ( -3.5,  -8.0,  0.0)},
    {"name": "KneePad_L",   "parent": "Thigh_L",     "head": ( 11.0, 0.2,  49.0), "tail": ( 11.0,-4.0,  49.0), "pose_rot_deg": (  6.0,   2.2,  0.0)},
    {"name": "Shin_L",      "parent": "Thigh_L",     "head": ( 11.0, 0.2,  49.0), "tail": ( 11.0, 0.2,  22.0), "pose_rot_deg": ( 12.5,   4.5,  0.0)},
    {"name": "Boot_L",      "parent": "Shin_L",      "head": ( 11.0, 0.2,  22.0), "tail": ( 11.0, 0.2,   0.0), "pose_rot_deg": ( -9.0,   3.5,  5.0)},
]


def assemble(out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    bone_map = {b["name"]: b for b in BONES}

    all_parts = []
    all_parts.extend(build_head_parts())
    all_parts.append(build_torso_core())
    all_parts.extend(build_chest_rig())
    all_parts.append(build_backpack())
    all_parts.extend(build_limb_parts())
    all_parts.extend(build_gear_parts())

    arrays = {}
    parts_meta = []
    total_cells = 0
    total_polys = 0
    total_tris = 0
    total_verts = 0
    total_wedges = 0

    for idx, part in enumerate(all_parts):
        assert part.bone in bone_map, f"Part {part.name} references unknown bone {part.bone}"
        m = part.to_mesh_arrays()
        if m is None:
            print(f"  [SKIP] Empty part: {part.name}")
            continue

        prefix = f"p{idx:03d}"
        arrays[f"{prefix}_verts"] = m["verts"]
        arrays[f"{prefix}_loop_verts"] = m["loop_verts"]
        arrays[f"{prefix}_poly_starts"] = m["poly_starts"]
        arrays[f"{prefix}_poly_totals"] = m["poly_totals"]
        arrays[f"{prefix}_poly_mats"] = m["poly_mats"]
        arrays[f"{prefix}_loop_ao"] = m["loop_ao"]
        arrays[f"{prefix}_seam_edges"] = m["seam_edges"]

        w_bones = []
        for bname, warr in m["weights"].items():
            assert bname in bone_map, f"Weight bone {bname} not in skeleton (part {part.name})"
            if np.any(warr > 1e-4):
                w_bones.append(bname)
                arrays[f"{prefix}_w_{bname}"] = warr.astype(np.float32)

        nc = len(part.cells)
        nw = sum(1 for sh, _ in part.cells.values() if sh != 1)
        np_ = len(m["poly_mats"])
        nt_ = int(np.sum(m["poly_totals"] - 2))
        nv_ = len(m["verts"])
        total_cells += nc
        total_wedges += nw
        total_polys += np_
        total_tris += nt_
        total_verts += nv_

        parts_meta.append({
            "prefix": prefix,
            "name": part.name,
            "bone": part.bone,
            "loc": list(part.loc),
            "rot_deg": list(part.rot_deg),
            "weight_bones": w_bones,
            "crease_ink": part.crease_ink,
            "n_cells": nc,
            "n_wedges": nw,
            "n_polys": np_,
            "n_tris": nt_,
        })
        print(f"  {part.name:24s} | bone={part.bone:11s} | cells={nc:5d} (w={nw:3d}) | polys={np_:5d} | tris={nt_:5d}")

    print(f"\nTOTAL: {len(parts_meta)} parts, {total_cells:,} cells ({total_wedges:,} 45-deg wedges), "
          f"{total_polys:,} polys ({total_tris:,} tris), {total_verts:,} welded verts, VOX={VOX}m")

    npz_path = os.path.join(out_dir, "scene_data.npz")
    np.savez_compressed(npz_path, **arrays)

    meta = {
        "voxel_size": VOX,
        "bones": BONES,
        "parts": parts_meta,
        "palette": {
            str(k): {
                "name": v[0],
                "rgb": list(v[1]),
                "metallic": v[2],
                "roughness": v[3],
                "emission": v[4],
                "coat": v[5],
                "seam_group": v[6],
            }
            for k, v in PALETTE.items()
        },
    }
    meta_path = os.path.join(out_dir, "scene_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"Saved: {npz_path}, {meta_path}")


if __name__ == "__main__":
    assemble(os.path.dirname(os.path.abspath(__file__)))
