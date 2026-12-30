"""Voxel datasets and geometry/texture builders for 6 rendering methods."""
from dataclasses import dataclass
import numpy as np


# 6 face directions:
# 0: +X, 1: -X, 2: +Y, 3: -Y, 4: +Z, 5: -Z
# For each direction:
#   axis: normal axis (0=X, 1=Y, 2=Z)
#   sign: +1 or -1
#   u_axis, v_axis: tangent axes such that cross(u_vec, v_vec) == outward normal (CCW winding)
DIRS = [
    # (+X): u=+Y, v=+Z => (0,1,0)x(0,0,1)=(+1,0,0)
    (0, +1, 1, 2, (1.0, 0.0, 0.0)),
    # (-X): u=+Z, v=+Y => (0,0,1)x(0,1,0)=(-1,0,0)
    (0, -1, 2, 1, (-1.0, 0.0, 0.0)),
    # (+Y): u=+Z, v=+X => (0,0,1)x(1,0,0)=(0,+1,0)
    (1, +1, 2, 0, (0.0, 1.0, 0.0)),
    # (-Y): u=+X, v=+Z => (1,0,0)x(0,0,1)=(0,-1,0)
    (1, -1, 0, 2, (0.0, -1.0, 0.0)),
    # (+Z): u=+X, v=+Y => (1,0,0)x(0,1,0)=(0,0,+1)
    (2, +1, 0, 1, (0.0, 0.0, 1.0)),
    # (-Z): u=+Y, v=+X => (0,1,0)x(1,0,0)=(0,0,-1)
    (2, -1, 1, 0, (0.0, 0.0, -1.0)),
]


@dataclass
class VoxelVolume:
    name: str
    grid: np.ndarray       # shape (Sx, Sy, Sz), uint8, 0=air, 1..255=color_id
    palette: np.ndarray    # shape (256, 3), float32 linear/sRGB [0..1]
    voxel_count: int


def _hex_to_rgb(hex_str: str):
    s = hex_str.strip().lstrip("#")
    return [int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0]


def load_v1_worker(path: str) -> VoxelVolume:
    d = np.load(path)
    xyz = d["xyz"].astype(np.int32)
    colors = d["color"].astype(np.int32) + 1  # shift to 1..N
    mins = xyz.min(axis=0)
    xyz = xyz - mins
    span = xyz.max(axis=0) + 1
    grid = np.zeros(tuple(span), dtype=np.uint8)
    grid[xyz[:, 0], xyz[:, 1], xyz[:, 2]] = colors.astype(np.uint8)

    pal = np.zeros((256, 3), dtype=np.float32)
    for i, h in enumerate(d["palette"]):
        pal[i + 1] = _hex_to_rgb(str(h))
    return VoxelVolume("v1_worker_152", grid, pal, int(np.count_nonzero(grid)))


def load_v54_motorbike_64(path: str) -> VoxelVolume:
    d = np.load(path)
    xyz = d["xyz"].astype(np.int32)
    mats = d["material"].astype(np.int32) + 1
    # Use frame 0 transforms so bike + rider are posed together cleanly, or rest grid
    # Actually rest coordinates for motorbike+rider overlap slightly without transforms;
    # transform frame 0 into integer grid for a single coherent 1M+ voxel volume.
    bones = d["bone"].astype(np.int32)
    mats4 = d["matrices"][0]  # (28, 4, 4)
    R = mats4[bones, :3, :3]
    T = mats4[bones, :3, 3]
    pts = np.einsum("nij,nj->ni", R, xyz.astype(np.float64)) + T
    ipts = np.rint(pts).astype(np.int32)
    mins = ipts.min(axis=0)
    ipts = ipts - mins
    span = ipts.max(axis=0) + 1
    grid = np.zeros(tuple(span), dtype=np.uint8)
    grid[ipts[:, 0], ipts[:, 1], ipts[:, 2]] = mats.astype(np.uint8)

    pal = np.zeros((256, 3), dtype=np.float32)
    raw_pal = d["palette"]  # (134, 4) linear RGB -> gamma to sRGB for display
    srgb = np.clip(raw_pal[:, :3], 0.0, 1.0) ** (1.0 / 2.2)
    pal[1 : 1 + len(srgb)] = srgb.astype(np.float32)
    return VoxelVolume("v54_motorbike_64", grid, pal, int(np.count_nonzero(grid)))


def make_terrain_cube(n: int) -> VoxelVolume:
    """Synthetic bumpy terrain block of size N x N x N (about 50% filled, 6 height bands)."""
    xs = np.linspace(0, 2.5 * np.pi, n, dtype=np.float32)
    ys = np.linspace(0, 2.5 * np.pi, n, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    h = (
        0.52
        + 0.22 * np.sin(X) * np.cos(Y)
        + 0.12 * np.sin(2.3 * X + 0.7)
        + 0.08 * np.cos(3.1 * Y - 0.5)
    )
    h_int = np.clip((h * n).astype(np.int32), 1, n)
    z = np.arange(n, dtype=np.int32)[None, None, :]
    filled = z < h_int[:, :, None]

    # Assign 6 height-based colors for realistic greedy meshing runs
    band = np.clip((z * 6) // n + 1, 1, 6).astype(np.uint8)
    grid = np.where(filled, band, np.uint8(0))

    pal = np.zeros((256, 3), dtype=np.float32)
    colors = [
        (0.22, 0.26, 0.34),
        (0.32, 0.42, 0.36),
        (0.38, 0.58, 0.32),
        (0.55, 0.52, 0.36),
        (0.62, 0.58, 0.55),
        (0.90, 0.92, 0.95),
    ]
    for i, c in enumerate(colors, start=1):
        pal[i] = c
    return VoxelVolume(f"terrain_{n}", grid, pal, int(np.count_nonzero(grid)))


def make_fragmented_sponge(n: int, seed: int = 42) -> VoxelVolume:
    """Worst-case fragmented porous surface (50% checkerboard/noise shell) where greedy meshing barely merges."""
    rng = np.random.default_rng(seed)
    grid = np.zeros((n, n, n), dtype=np.uint8)
    # Solid inner core with a thick 4-voxel noisy porous outer crust (like foliage/fence)
    pad = max(4, n // 8)
    grid[pad : n - pad, pad : n - pad, pad : n - pad] = 1
    crust = rng.random((n, n, n)) < 0.42
    # Multi-color foliage (4 greens) so greedy meshing can't merge adjacent faces easily
    cols = rng.integers(1, 5, size=(n, n, n), dtype=np.uint8)
    grid = np.where(crust, cols, grid)

    pal = np.zeros((256, 3), dtype=np.float32)
    pal[1] = (0.18, 0.42, 0.20)
    pal[2] = (0.26, 0.55, 0.24)
    pal[3] = (0.36, 0.64, 0.28)
    pal[4] = (0.22, 0.34, 0.16)
    return VoxelVolume(f"fragmented_{n}", grid, pal, int(np.count_nonzero(grid)))


def _quads_to_mesh_arrays(quads_list):
    """
    Convert list of (p0, p1, p2, p3, dir_id, color_id) or vectorized arrays
    into flat vertex buffer (N*4, 5) float32 [x, y, z, dir_id, color_id]
    and uint32 index buffer (N*6,).
    """
    if len(quads_list) == 0:
        return np.zeros((0, 5), dtype=np.float32), np.zeros((0,), dtype=np.uint32)
    verts = np.concatenate(quads_list, axis=0).astype(np.float32)
    n_quads = len(verts) // 4
    base = np.arange(n_quads, dtype=np.uint32) * 4
    idx = np.empty((n_quads, 6), dtype=np.uint32)
    idx[:, 0] = base
    idx[:, 1] = base + 1
    idx[:, 2] = base + 2
    idx[:, 3] = base
    idx[:, 4] = base + 2
    idx[:, 5] = base + 3
    return verts, idx.reshape(-1)


def _emit_unit_quads(xs, ys, zs, d_idx, cids):
    """Vectorized emission of unit quads for a single face direction d_idx."""
    n = len(xs)
    if n == 0:
        return np.zeros((0, 5), dtype=np.float32)
    axis, sign, u_ax, v_ax, _ = DIRS[d_idx]
    coords = np.stack([xs, ys, zs], axis=1).astype(np.float32)
    if sign > 0:
        coords[:, axis] += 1.0

    du = np.zeros((1, 3), dtype=np.float32)
    dv = np.zeros((1, 3), dtype=np.float32)
    du[0, u_ax] = 1.0
    dv[0, v_ax] = 1.0

    v0 = coords
    v1 = coords + du
    v2 = coords + du + dv
    v3 = coords + dv

    out = np.empty((n, 4, 5), dtype=np.float32)
    out[:, 0, :3] = v0
    out[:, 1, :3] = v1
    out[:, 2, :3] = v2
    out[:, 3, :3] = v3
    out[:, :, 3] = float(d_idx)
    out[:, :, 4] = cids[:, None].astype(np.float32)
    return out.reshape(n * 4, 5)


def build_naive_mesh(grid: np.ndarray):
    """Method 1: Every occupied voxel emits all 6 faces (no culling)."""
    xs, ys, zs = np.nonzero(grid)
    cids = grid[xs, ys, zs]
    parts = [_emit_unit_quads(xs, ys, zs, d, cids) for d in range(6)]
    return _quads_to_mesh_arrays(parts)


def build_culled_mesh(grid: np.ndarray):
    """Method 2: Internal face culling only (no merging)."""
    sx, sy, sz = grid.shape
    occ = grid > 0
    parts = []
    for d_idx, (axis, sign, _, _, _) in enumerate(DIRS):
        exposed = occ.copy()
        if axis == 0:
            if sign > 0:
                exposed[:-1, :, :] &= ~occ[1:, :, :]
            else:
                exposed[1:, :, :] &= ~occ[:-1, :, :]
        elif axis == 1:
            if sign > 0:
                exposed[:, :-1, :] &= ~occ[:, 1:, :]
            else:
                exposed[:, 1:, :] &= ~occ[:, :-1, :]
        else:
            if sign > 0:
                exposed[:, :, :-1] &= ~occ[:, :, 1:]
            else:
                exposed[:, :, 1:] &= ~occ[:, :, :-1]
        xs, ys, zs = np.nonzero(exposed)
        cids = grid[xs, ys, zs]
        parts.append(_emit_unit_quads(xs, ys, zs, d_idx, cids))
    return _quads_to_mesh_arrays(parts)


def _extract_exposed_masks(grid: np.ndarray):
    """
    For each direction d in 0..5, return a 3D uint8 array of shape (L, U, V)
    where mask[layer, u, v] = color_id if that face is exposed, else 0.
    """
    occ = grid > 0
    masks = []
    for axis, sign, u_ax, v_ax, _ in DIRS:
        exposed = occ.copy()
        if axis == 0:
            if sign > 0:
                exposed[:-1, :, :] &= ~occ[1:, :, :]
            else:
                exposed[1:, :, :] &= ~occ[:-1, :, :]
        elif axis == 1:
            if sign > 0:
                exposed[:, :-1, :] &= ~occ[:, 1:, :]
            else:
                exposed[:, 1:, :] &= ~occ[:, :-1, :]
        else:
            if sign > 0:
                exposed[:, :, :-1] &= ~occ[:, :, 1:]
            else:
                exposed[:, :, 1:] &= ~occ[:, :, :-1]
        col_mask = np.where(exposed, grid, np.uint8(0))
        # Transpose so axes are (axis, u_ax, v_ax)
        m = np.transpose(col_mask, (axis, u_ax, v_ax)).copy()
        masks.append(m)
    return masks


def build_greedy_mesh(grid: np.ndarray):
    """Method 3: 2D greedy meshing per slice per direction (same-color coplanar faces)."""
    masks = _extract_exposed_masks(grid)
    quads_xyz = []

    for d_idx, (axis, sign, u_ax, v_ax, _) in enumerate(DIRS):
        m = masks[d_idx]  # (L, U, V)
        L, U, V = m.shape
        rects = []  # (layer, u0, v0, w, h, cid)
        for layer in range(L):
            sl = m[layer]
            if not sl.any():
                continue
            work = sl.copy()
            for u in range(U):
                row = work[u]
                if not row.any():
                    continue
                v = 0
                while v < V:
                    cid = int(row[v])
                    if cid == 0:
                        v += 1
                        continue
                    # Expand along v
                    v_end = v + 1
                    while v_end < V and work[u, v_end] == cid:
                        v_end += 1
                    # Expand along u
                    u_end = u + 1
                    while u_end < U:
                        if np.all(work[u_end, v:v_end] == cid):
                            u_end += 1
                        else:
                            break
                    work[u:u_end, v:v_end] = 0
                    rects.append((layer, u, v, u_end - u, v_end - v, cid))
                    v = v_end

        if not rects:
            continue
        arr = np.array(rects, dtype=np.float32)
        n = len(arr)
        layer_val = arr[:, 0] + (1.0 if sign > 0 else 0.0)
        u0, v0, du_len, dv_len, cids = arr[:, 1], arr[:, 2], arr[:, 3], arr[:, 4], arr[:, 5]

        out = np.empty((n, 4, 5), dtype=np.float32)
        # Fill 4 corners: (u0,v0), (u0+du,v0), (u0+du,v0+dv), (u0,v0+dv)
        out[:, :, axis] = layer_val[:, None]
        out[:, 0, u_ax] = u0
        out[:, 1, u_ax] = u0 + du_len
        out[:, 2, u_ax] = u0 + du_len
        out[:, 3, u_ax] = u0
        out[:, 0, v_ax] = v0
        out[:, 1, v_ax] = v0
        out[:, 2, v_ax] = v0 + dv_len
        out[:, 3, v_ax] = v0 + dv_len
        out[:, :, 3] = float(d_idx)
        out[:, :, 4] = cids[:, None]
        quads_xyz.append(out.reshape(n * 4, 5))

    return _quads_to_mesh_arrays(quads_xyz)


def build_6dir_slices(grid: np.ndarray, sparse_tile: int = 0):
    """
    Method 4 (sparse_tile=0): 6-direction whole-slice quads + 2D texture arrays.
    Method 5 (sparse_tile>0): Sparse local masked quads (tile-partitioned tight bounding boxes).
    Returns:
      dir_data: list of 6 dicts, each with:
        tex_data: uint8 array shape (num_active_layers, V, U) in GL texel layout (x=u, y=v, z=layer)
        verts: float32 (N*4, 6) [x, y, z, u_texel, v_texel, layer_idx]
        indices: uint32 (N*6,)
        tex_w (U), tex_h (V), tex_layers (num_active_layers)
        opaque_pixels, total_quad_pixels (for fill efficiency stats)
    """
    masks = _extract_exposed_masks(grid)
    dir_data = []

    for d_idx, (axis, sign, u_ax, v_ax, _) in enumerate(DIRS):
        m = masks[d_idx]  # (L, U, V)
        L, U, V = m.shape
        active_layers = [l for l in range(L) if m[l].any()]
        if not active_layers:
            dir_data.append({
                "tex_data": np.zeros((1, V, U), dtype=np.uint8),
                "verts": np.zeros((0, 6), dtype=np.float32),
                "indices": np.zeros((0,), dtype=np.uint32),
                "tex_w": U, "tex_h": V, "tex_layers": 1,
                "opaque_pixels": 0, "total_quad_pixels": 0,
            })
            continue

        # Texture array layout for glTexImage3D(width=U, height=V, depth=num_active):
        # memory order is [layer, y=v, x=u]
        tex_data = np.transpose(m[active_layers], (0, 2, 1)).copy()
        rects = []  # (layer_world, tex_layer, u0, v0, u1, v1)
        opaque_px = 0
        total_px = 0

        for tex_l, world_l in enumerate(active_layers):
            sl = m[world_l]  # (U, V)
            if sparse_tile <= 0:
                # Method 4: full slice [0..U, 0..V]
                rects.append((world_l, tex_l, 0, 0, U, V))
                opaque_px += int(np.count_nonzero(sl))
                total_px += U * V
            else:
                # Method 5: partition into sparse_tile x sparse_tile blocks, take tight bbox per non-empty block
                for bu in range(0, U, sparse_tile):
                    bu1 = min(U, bu + sparse_tile)
                    for bv in range(0, V, sparse_tile):
                        bv1 = min(V, bv + sparse_tile)
                        sub = sl[bu:bu1, bv:bv1]
                        nz = np.nonzero(sub)
                        if len(nz[0]) == 0:
                            continue
                        u0 = bu + int(nz[0].min())
                        u1 = bu + int(nz[0].max()) + 1
                        v0 = bv + int(nz[1].min())
                        v1 = bv + int(nz[1].max()) + 1
                        rects.append((world_l, tex_l, u0, v0, u1, v1))
                        opaque_px += len(nz[0])
                        total_px += (u1 - u0) * (v1 - v0)

        arr = np.array(rects, dtype=np.float32)
        n = len(arr)
        layer_val = arr[:, 0] + (1.0 if sign > 0 else 0.0)
        tex_l_arr = arr[:, 1]
        u0, v0, u1, v1 = arr[:, 2], arr[:, 3], arr[:, 4], arr[:, 5]

        out = np.empty((n, 4, 6), dtype=np.float32)
        out[:, :, axis] = layer_val[:, None]
        out[:, 0, u_ax] = u0
        out[:, 1, u_ax] = u1
        out[:, 2, u_ax] = u1
        out[:, 3, u_ax] = u0
        out[:, 0, v_ax] = v0
        out[:, 1, v_ax] = v0
        out[:, 2, v_ax] = v1
        out[:, 3, v_ax] = v1
        # Texel coordinates (continuous 0..U, 0..V -> floor() in FS gives exact texel index)
        out[:, 0, 3] = u0
        out[:, 1, 3] = u1
        out[:, 2, 3] = u1
        out[:, 3, 3] = u0
        out[:, 0, 4] = v0
        out[:, 1, 4] = v0
        out[:, 2, 4] = v1
        out[:, 3, 4] = v1
        out[:, :, 5] = tex_l_arr[:, None]

        base = np.arange(n, dtype=np.uint32) * 4
        idx = np.empty((n, 6), dtype=np.uint32)
        idx[:, 0] = base
        idx[:, 1] = base + 1
        idx[:, 2] = base + 2
        idx[:, 3] = base
        idx[:, 4] = base + 2
        idx[:, 5] = base + 3

        dir_data.append({
            "tex_data": tex_data,
            "verts": out.reshape(n * 4, 6),
            "indices": idx.reshape(-1),
            "tex_w": U, "tex_h": V, "tex_layers": len(active_layers),
            "opaque_pixels": opaque_px, "total_quad_pixels": total_px,
        })

    return dir_data


def build_dda_volume(grid: np.ndarray):
    """
    Method 6: Bounding box (12 triangles) + 3D uint8 texture.
    glTexImage3D(width=Sx, height=Sy, depth=Sz) expects memory layout [z, y, x].
    """
    sx, sy, sz = grid.shape
    tex3d = np.transpose(grid, (2, 1, 0)).copy()  # (Sz, Sy, Sx)
    # Box corners [0..Sx, 0..Sy, 0..Sz], CCW outward winding
    verts = np.array([
        [0, 0, 0], [sx, 0, 0], [sx, sy, 0], [0, sy, 0],
        [0, 0, sz], [sx, 0, sz], [sx, sy, sz], [0, sy, sz],
    ], dtype=np.float32)
    indices = np.array([
        # -Z
        0, 3, 2, 0, 2, 1,
        # +Z
        4, 5, 6, 4, 6, 7,
        # -Y
        0, 1, 5, 0, 5, 4,
        # +Y
        3, 7, 6, 3, 6, 2,
        # -X
        0, 4, 7, 0, 7, 3,
        # +X
        1, 2, 6, 1, 6, 5,
    ], dtype=np.uint32)
    return tex3d, verts, indices
