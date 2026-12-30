"""
OpenGL 4.6 GPU Benchmark comparing 6 voxel rendering techniques:
  1. naive_mesh   : All 6 faces per voxel (no culling)
  2. culled_mesh  : Internal face culling only (1x1 unit quads)
  3. greedy_mesh  : 2D greedy meshing per slice per direction
  4. slices_6dir  : 6-direction whole-slice quads + 2D texture array + Alpha Test
  5. sparse_quads : Local tight-bbox masked quads (16x16 tiles) + Alpha Test
  6. dda_raymarch : Bounding box + 3D texture Amanatides & Woo 3D DDA raymarching
"""
import ctypes
from ctypes import c_int, c_uint, c_uint64, c_float, c_void_p, byref
import json
import math
import os
import sys
import time
import numpy as np
from PIL import Image

os.environ["SDL_VIDEODRIVER"] = "windows"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame

from gl_loader import (
    GL,
    GL_FALSE, GL_TRUE, GL_TRIANGLES, GL_LESS, GL_FRONT, GL_BACK,
    GL_CULL_FACE, GL_DEPTH_TEST, GL_CCW,
    GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT,
    GL_UNSIGNED_BYTE, GL_UNSIGNED_INT, GL_FLOAT,
    GL_RGBA, GL_RGBA8, GL_RED_INTEGER, GL_R8UI, GL_DEPTH_COMPONENT24,
    GL_TEXTURE_2D, GL_TEXTURE_3D, GL_TEXTURE_2D_ARRAY,
    GL_TEXTURE_MAG_FILTER, GL_TEXTURE_MIN_FILTER,
    GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_TEXTURE_WRAP_R,
    GL_NEAREST, GL_CLAMP_TO_EDGE, GL_TEXTURE0, GL_UNPACK_ALIGNMENT,
    GL_ARRAY_BUFFER, GL_ELEMENT_ARRAY_BUFFER, GL_STATIC_DRAW,
    GL_FRAMEBUFFER, GL_RENDERBUFFER, GL_COLOR_ATTACHMENT0,
    GL_DEPTH_ATTACHMENT, GL_FRAMEBUFFER_COMPLETE,
    GL_TIME_ELAPSED, GL_QUERY_RESULT, GL_RENDERER, GL_VERSION,
)
from voxel_builders import (
    VoxelVolume,
    load_v1_worker,
    load_v54_motorbike_64,
    make_terrain_cube,
    make_fragmented_sponge,
    build_naive_mesh,
    build_culled_mesh,
    build_greedy_mesh,
    build_6dir_slices,
    build_dda_volume,
)


# ---------------------------- Math helpers ----------------------------
def perspective(fovy_deg: float, aspect: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / math.tan(math.radians(fovy_deg) * 0.5)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def look_at(eye, target, up=(0.0, 0.0, 1.0)) -> np.ndarray:
    eye = np.asarray(eye, dtype=np.float32)
    target = np.asarray(target, dtype=np.float32)
    up = np.asarray(up, dtype=np.float32)
    f = target - eye
    f /= np.linalg.norm(f)
    s = np.cross(f, up)
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4, dtype=np.float32)
    m[0, :3] = s
    m[1, :3] = u
    m[2, :3] = -f
    m[0, 3] = -np.dot(s, eye)
    m[1, 3] = -np.dot(u, eye)
    m[2, 3] = np.dot(f, eye)
    return m


def make_instance_offsets(grid_side: int, span: tuple, spacing_mul: float = 1.25) -> np.ndarray:
    """Create grid_side x grid_side instance offsets centered around origin."""
    sx, sy, sz = span
    dx = sx * spacing_mul
    dy = sy * spacing_mul
    offs = []
    half = (grid_side - 1) * 0.5
    for iy in range(grid_side):
        for ix in range(grid_side):
            offs.append(((ix - half) * dx - sx * 0.5, (iy - half) * dy - sy * 0.5, -sz * 0.5))
    return np.array(offs, dtype=np.float32)


# ---------------------------- Shaders ----------------------------
MESH_VS = """#version 430 core
layout(location = 0) in vec3 aPos;
layout(location = 1) in float aDir;
layout(location = 2) in float aColorId;
layout(location = 3) in vec3 aOffset;

uniform mat4 uVP;
flat out int vDir;
flat out int vColorId;

void main() {
    vDir = int(aDir + 0.5);
    vColorId = int(aColorId + 0.5);
    gl_Position = uVP * vec4(aPos + aOffset, 1.0);
}
"""

MESH_FS = """#version 430 core
flat in int vDir;
flat in int vColorId;

uniform vec3 uPalette[256];
out vec4 FragColor;

const vec3 NORMALS[6] = vec3[6](
    vec3( 1.0,  0.0,  0.0),
    vec3(-1.0,  0.0,  0.0),
    vec3( 0.0,  1.0,  0.0),
    vec3( 0.0, -1.0,  0.0),
    vec3( 0.0,  0.0,  1.0),
    vec3( 0.0,  0.0, -1.0)
);

void main() {
    vec3 N = NORMALS[vDir];
    vec3 L = normalize(vec3(0.55, -0.45, 0.70));
    float diff = max(dot(N, L), 0.0);
    vec3 baseCol = uPalette[vColorId];
    FragColor = vec4(baseCol * (0.35 + 0.65 * diff), 1.0);
}
"""

SLICE_VS = """#version 430 core
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec2 aUV;
layout(location = 2) in float aLayer;
layout(location = 3) in vec3 aOffset;

uniform mat4 uVP;
out vec2 vUV;
flat out int vLayer;

void main() {
    vUV = aUV;
    vLayer = int(aLayer + 0.5);
    gl_Position = uVP * vec4(aPos + aOffset, 1.0);
}
"""

SLICE_FS = """#version 430 core
in vec2 vUV;
flat in int vLayer;

uniform usampler2DArray uSliceTex;
uniform ivec2 uTexSize;
uniform int uDir;
uniform vec3 uPalette[256];
out vec4 FragColor;

const vec3 NORMALS[6] = vec3[6](
    vec3( 1.0,  0.0,  0.0),
    vec3(-1.0,  0.0,  0.0),
    vec3( 0.0,  1.0,  0.0),
    vec3( 0.0, -1.0,  0.0),
    vec3( 0.0,  0.0,  1.0),
    vec3( 0.0,  0.0, -1.0)
);

void main() {
    ivec2 uv = clamp(ivec2(floor(vUV)), ivec2(0), uTexSize - ivec2(1));
    uint cid = texelFetch(uSliceTex, ivec3(uv, vLayer), 0).r;
    if (cid == 0u) discard;
    vec3 N = NORMALS[uDir];
    vec3 L = normalize(vec3(0.55, -0.45, 0.70));
    float diff = max(dot(N, L), 0.0);
    vec3 baseCol = uPalette[cid];
    FragColor = vec4(baseCol * (0.35 + 0.65 * diff), 1.0);
}
"""

DDA_VS = """#version 430 core
layout(location = 0) in vec3 aPos;
layout(location = 3) in vec3 aOffset;

uniform mat4 uVP;
out vec3 vLocalPos;
flat out vec3 vOffset;

void main() {
    vLocalPos = aPos;
    vOffset = aOffset;
    gl_Position = uVP * vec4(aPos + aOffset, 1.0);
}
"""

DDA_FS = """#version 430 core
in vec3 vLocalPos;
flat in vec3 vOffset;

uniform usampler3D uVoxelTex;
uniform ivec3 uGridSize;
uniform vec3 uCamPos;
uniform mat4 uVP;
uniform vec3 uPalette[256];
out vec4 FragColor;

void main() {
    vec3 ro = uCamPos - vOffset;
    vec3 rd = normalize(vLocalPos - ro);
    vec3 gridF = vec3(uGridSize);

    // Safe inverse ray direction
    vec3 invRd = 1.0 / mix(rd, vec3(1e-8), lessThan(abs(rd), vec3(1e-8)));
    vec3 t0 = (vec3(0.0) - ro) * invRd;
    vec3 t1 = (gridF - ro) * invRd;
    vec3 tminV = min(t0, t1);
    vec3 tmaxV = max(t0, t1);

    float tEnter = max(max(tminV.x, tminV.y), tminV.z);
    float tExit  = min(min(tmaxV.x, tmaxV.y), tmaxV.z);
    if (tExit < max(tEnter, 0.0)) discard;

    float tStart = max(tEnter, 0.0);
    vec3 startPos = ro + rd * (tStart + 1e-4);
    ivec3 cell = clamp(ivec3(floor(startPos)), ivec3(0), uGridSize - ivec3(1));

    ivec3 stepDir = ivec3(sign(rd));
    vec3 tDelta = abs(invRd);
    vec3 nextBoundary = vec3(cell) + vec3(greaterThan(stepDir, ivec3(0)));
    vec3 tMax = (nextBoundary - ro) * invRd;

    // Initial face normal if entering from outside the AABB
    vec3 normal = vec3(0.0, 0.0, 1.0);
    if (tEnter > 0.0) {
        if (tminV.x >= tminV.y && tminV.x >= tminV.z) normal = vec3(-stepDir.x, 0.0, 0.0);
        else if (tminV.y >= tminV.z) normal = vec3(0.0, -stepDir.y, 0.0);
        else normal = vec3(0.0, 0.0, -stepDir.z);
    }

    float tHit = tStart;
    uint hitCid = 0u;
    int maxSteps = uGridSize.x + uGridSize.y + uGridSize.z + 4;

    for (int i = 0; i < maxSteps; ++i) {
        if (any(lessThan(cell, ivec3(0))) || any(greaterThanEqual(cell, uGridSize))) break;
        uint cid = texelFetch(uVoxelTex, cell, 0).r;
        if (cid != 0u) {
            hitCid = cid;
            break;
        }
        if (tMax.x < tMax.y) {
            if (tMax.x < tMax.z) {
                tHit = tMax.x;
                cell.x += stepDir.x;
                tMax.x += tDelta.x;
                normal = vec3(-stepDir.x, 0.0, 0.0);
            } else {
                tHit = tMax.z;
                cell.z += stepDir.z;
                tMax.z += tDelta.z;
                normal = vec3(0.0, 0.0, -stepDir.z);
            }
        } else {
            if (tMax.y < tMax.z) {
                tHit = tMax.y;
                cell.y += stepDir.y;
                tMax.y += tDelta.y;
                normal = vec3(0.0, -stepDir.y, 0.0);
            } else {
                tHit = tMax.z;
                cell.z += stepDir.z;
                tMax.z += tDelta.z;
                normal = vec3(0.0, 0.0, -stepDir.z);
            }
        }
    }

    if (hitCid == 0u) discard;

    // Write exact depth for proper inter-instance occlusion
    vec3 hitWorld = ro + rd * tHit + vOffset;
    vec4 clipPos = uVP * vec4(hitWorld, 1.0);
    gl_FragDepth = (clipPos.z / clipPos.w) * 0.5 + 0.5;

    vec3 L = normalize(vec3(0.55, -0.45, 0.70));
    float diff = max(dot(normal, L), 0.0);
    vec3 baseCol = uPalette[hitCid];
    FragColor = vec4(baseCol * (0.35 + 0.65 * diff), 1.0);
}
"""


# ---------------------------- GPU Resource Wrappers ----------------------------
class OffscreenFBO:
    def __init__(self, gl: GL, width: int, height: int):
        self.gl = gl
        self.w = width
        self.h = height
        fbo = c_uint(0)
        gl.glGenFramebuffers(1, byref(fbo))
        self.fbo = fbo.value
        gl.glBindFramebuffer(GL_FRAMEBUFFER, self.fbo)

        tex = c_uint(0)
        gl.glGenTextures(1, byref(tex))
        self.color_tex = tex.value
        gl.glBindTexture(GL_TEXTURE_2D, self.color_tex)
        gl.glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, width, height, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        gl.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        gl.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
        gl.glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, self.color_tex, 0)

        rbo = c_uint(0)
        gl.glGenRenderbuffers(1, byref(rbo))
        self.depth_rbo = rbo.value
        gl.glBindRenderbuffer(GL_RENDERBUFFER, self.depth_rbo)
        gl.glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT24, width, height)
        gl.glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, self.depth_rbo)

        status = gl.glCheckFramebufferStatus(GL_FRAMEBUFFER)
        if status != GL_FRAMEBUFFER_COMPLETE:
            raise RuntimeError(f"FBO incomplete: 0x{status:X}")

    def bind(self):
        self.gl.glBindFramebuffer(GL_FRAMEBUFFER, self.fbo)
        self.gl.glViewport(0, 0, self.w, self.h)

    def read_rgb(self) -> np.ndarray:
        buf = np.empty((self.h, self.w, 4), dtype=np.uint8)
        self.gl.glBindFramebuffer(GL_FRAMEBUFFER, self.fbo)
        self.gl.glReadPixels(0, 0, self.w, self.h, GL_RGBA, GL_UNSIGNED_BYTE, buf.ctypes.data_as(c_void_p))
        return np.flipud(buf)[:, :, :3].copy()

    def destroy(self):
        self.gl.glDeleteFramebuffers(1, byref(c_uint(self.fbo)))
        self.gl.glDeleteTextures(1, byref(c_uint(self.color_tex)))
        self.gl.glDeleteRenderbuffers(1, byref(c_uint(self.depth_rbo)))


class MeshRenderer:
    def __init__(self, gl: GL, prog: int, verts: np.ndarray, indices: np.ndarray, inst_vbo: int):
        self.gl = gl
        self.prog = prog
        self.n_indices = len(indices)
        self.n_tris = self.n_indices // 3
        self.vram_bytes = verts.nbytes + indices.nbytes

        vao = c_uint(0)
        gl.glGenVertexArrays(1, byref(vao))
        self.vao = vao.value
        gl.glBindVertexArray(self.vao)

        vbo = c_uint(0)
        gl.glGenBuffers(1, byref(vbo))
        self.vbo = vbo.value
        gl.glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        gl.glBufferData(GL_ARRAY_BUFFER, verts.nbytes, verts.ctypes.data_as(c_void_p), GL_STATIC_DRAW)

        stride = 5 * 4
        gl.glEnableVertexAttribArray(0)
        gl.glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, c_void_p(0))
        gl.glEnableVertexAttribArray(1)
        gl.glVertexAttribPointer(1, 1, GL_FLOAT, GL_FALSE, stride, c_void_p(12))
        gl.glEnableVertexAttribArray(2)
        gl.glVertexAttribPointer(2, 1, GL_FLOAT, GL_FALSE, stride, c_void_p(16))

        gl.glBindBuffer(GL_ARRAY_BUFFER, inst_vbo)
        gl.glEnableVertexAttribArray(3)
        gl.glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, 12, c_void_p(0))
        gl.glVertexAttribDivisor(3, 1)

        ibo = c_uint(0)
        gl.glGenBuffers(1, byref(ibo))
        self.ibo = ibo.value
        gl.glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.ibo)
        gl.glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices.ctypes.data_as(c_void_p), GL_STATIC_DRAW)
        gl.glBindVertexArray(0)

    def draw(self, vp_col: np.ndarray, palette: np.ndarray, n_instances: int):
        gl = self.gl
        gl.glUseProgram(self.prog)
        gl.glCullFace(GL_BACK)
        gl.glUniformMatrix4fv(gl.glGetUniformLocation(self.prog, b"uVP"), 1, GL_FALSE, vp_col.ctypes.data_as(ctypes.POINTER(c_float)))
        gl.glUniform3fv(gl.glGetUniformLocation(self.prog, b"uPalette"), 256, palette.ctypes.data_as(ctypes.POINTER(c_float)))
        gl.glBindVertexArray(self.vao)
        gl.glDrawElementsInstanced(GL_TRIANGLES, self.n_indices, GL_UNSIGNED_INT, c_void_p(0), n_instances)

    def destroy(self):
        self.gl.glDeleteVertexArrays(1, byref(c_uint(self.vao)))
        self.gl.glDeleteBuffers(1, byref(c_uint(self.vbo)))
        self.gl.glDeleteBuffers(1, byref(c_uint(self.ibo)))


class SliceRenderer:
    def __init__(self, gl: GL, prog: int, dir_data: list, inst_vbo: int):
        self.gl = gl
        self.prog = prog
        self.dirs = []
        self.n_tris = 0
        self.vram_bytes = 0
        self.opaque_px = 0
        self.total_px = 0

        gl.glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        for d_idx, dd in enumerate(dir_data):
            verts = dd["verts"]
            indices = dd["indices"]
            tex_data = dd["tex_data"]
            self.n_tris += len(indices) // 3
            self.vram_bytes += verts.nbytes + indices.nbytes + tex_data.nbytes
            self.opaque_px += dd["opaque_pixels"]
            self.total_px += dd["total_quad_pixels"]

            tex = c_uint(0)
            gl.glGenTextures(1, byref(tex))
            gl.glBindTexture(GL_TEXTURE_2D_ARRAY, tex.value)
            gl.glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
            gl.glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
            gl.glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            gl.glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            gl.glTexImage3D(
                GL_TEXTURE_2D_ARRAY, 0, GL_R8UI,
                dd["tex_w"], dd["tex_h"], dd["tex_layers"],
                0, GL_RED_INTEGER, GL_UNSIGNED_BYTE,
                tex_data.ctypes.data_as(c_void_p),
            )

            vao = c_uint(0)
            gl.glGenVertexArrays(1, byref(vao))
            gl.glBindVertexArray(vao.value)

            vbo = c_uint(0)
            gl.glGenBuffers(1, byref(vbo))
            gl.glBindBuffer(GL_ARRAY_BUFFER, vbo.value)
            gl.glBufferData(GL_ARRAY_BUFFER, verts.nbytes, verts.ctypes.data_as(c_void_p), GL_STATIC_DRAW)

            stride = 6 * 4
            gl.glEnableVertexAttribArray(0)
            gl.glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, c_void_p(0))
            gl.glEnableVertexAttribArray(1)
            gl.glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, stride, c_void_p(12))
            gl.glEnableVertexAttribArray(2)
            gl.glVertexAttribPointer(2, 1, GL_FLOAT, GL_FALSE, stride, c_void_p(20))

            gl.glBindBuffer(GL_ARRAY_BUFFER, inst_vbo)
            gl.glEnableVertexAttribArray(3)
            gl.glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, 12, c_void_p(0))
            gl.glVertexAttribDivisor(3, 1)

            ibo = c_uint(0)
            gl.glGenBuffers(1, byref(ibo))
            gl.glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ibo.value)
            gl.glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices.ctypes.data_as(c_void_p), GL_STATIC_DRAW)
            gl.glBindVertexArray(0)

            self.dirs.append({
                "d_idx": d_idx, "tex": tex.value, "vao": vao.value,
                "vbo": vbo.value, "ibo": ibo.value,
                "n_indices": len(indices), "w": dd["tex_w"], "h": dd["tex_h"],
            })

    def draw(self, vp_col: np.ndarray, palette: np.ndarray, n_instances: int):
        gl = self.gl
        gl.glUseProgram(self.prog)
        gl.glCullFace(GL_BACK)
        gl.glUniformMatrix4fv(gl.glGetUniformLocation(self.prog, b"uVP"), 1, GL_FALSE, vp_col.ctypes.data_as(ctypes.POINTER(c_float)))
        gl.glUniform3fv(gl.glGetUniformLocation(self.prog, b"uPalette"), 256, palette.ctypes.data_as(ctypes.POINTER(c_float)))
        loc_tex = gl.glGetUniformLocation(self.prog, b"uSliceTex")
        loc_sz = gl.glGetUniformLocation(self.prog, b"uTexSize")
        loc_dir = gl.glGetUniformLocation(self.prog, b"uDir")
        gl.glActiveTexture(GL_TEXTURE0)
        gl.glUniform1i(loc_tex, 0)

        for d in self.dirs:
            if d["n_indices"] == 0:
                continue
            gl.glBindTexture(GL_TEXTURE_2D_ARRAY, d["tex"])
            gl.glUniform1i(loc_dir, d["d_idx"])
            gl.glUniform3i(loc_sz, d["w"], d["h"], 0) if False else None
            # uTexSize is ivec2 -> bind glUniform2i lazily or pass via 2 uniforms? Let's bind glUniform2i
            self._set_ivec2(loc_sz, d["w"], d["h"])
            gl.glBindVertexArray(d["vao"])
            gl.glDrawElementsInstanced(GL_TRIANGLES, d["n_indices"], GL_UNSIGNED_INT, c_void_p(0), n_instances)

    def _set_ivec2(self, loc, x, y):
        if not hasattr(self.gl, "glUniform2i"):
            self.gl._bind_ext("glUniform2i", None, [c_int, c_int, c_int])
        self.gl.glUniform2i(loc, x, y)

    def destroy(self):
        for d in self.dirs:
            self.gl.glDeleteTextures(1, byref(c_uint(d["tex"])))
            self.gl.glDeleteVertexArrays(1, byref(c_uint(d["vao"])))
            self.gl.glDeleteBuffers(1, byref(c_uint(d["vbo"])))
            self.gl.glDeleteBuffers(1, byref(c_uint(d["ibo"])))


class DDARenderer:
    def __init__(self, gl: GL, prog: int, tex3d: np.ndarray, verts: np.ndarray, indices: np.ndarray, grid_shape: tuple, inst_vbo: int):
        self.gl = gl
        self.prog = prog
        self.grid_shape = grid_shape
        self.n_indices = len(indices)
        self.n_tris = self.n_indices // 3
        self.vram_bytes = tex3d.nbytes + verts.nbytes + indices.nbytes

        gl.glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        tex = c_uint(0)
        gl.glGenTextures(1, byref(tex))
        self.tex = tex.value
        gl.glBindTexture(GL_TEXTURE_3D, self.tex)
        gl.glTexParameteri(GL_TEXTURE_3D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        gl.glTexParameteri(GL_TEXTURE_3D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
        gl.glTexParameteri(GL_TEXTURE_3D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        gl.glTexParameteri(GL_TEXTURE_3D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        gl.glTexParameteri(GL_TEXTURE_3D, GL_TEXTURE_WRAP_R, GL_CLAMP_TO_EDGE)
        sx, sy, sz = grid_shape
        gl.glTexImage3D(
            GL_TEXTURE_3D, 0, GL_R8UI, sx, sy, sz, 0,
            GL_RED_INTEGER, GL_UNSIGNED_BYTE,
            tex3d.ctypes.data_as(c_void_p),
        )

        vao = c_uint(0)
        gl.glGenVertexArrays(1, byref(vao))
        self.vao = vao.value
        gl.glBindVertexArray(self.vao)

        vbo = c_uint(0)
        gl.glGenBuffers(1, byref(vbo))
        self.vbo = vbo.value
        gl.glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        gl.glBufferData(GL_ARRAY_BUFFER, verts.nbytes, verts.ctypes.data_as(c_void_p), GL_STATIC_DRAW)
        gl.glEnableVertexAttribArray(0)
        gl.glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 12, c_void_p(0))

        gl.glBindBuffer(GL_ARRAY_BUFFER, inst_vbo)
        gl.glEnableVertexAttribArray(3)
        gl.glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, 12, c_void_p(0))
        gl.glVertexAttribDivisor(3, 1)

        ibo = c_uint(0)
        gl.glGenBuffers(1, byref(ibo))
        self.ibo = ibo.value
        gl.glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.ibo)
        gl.glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices.ctypes.data_as(c_void_p), GL_STATIC_DRAW)
        gl.glBindVertexArray(0)

    def draw(self, vp_col: np.ndarray, cam_pos: np.ndarray, palette: np.ndarray, n_instances: int):
        gl = self.gl
        gl.glUseProgram(self.prog)
        # Render back faces of the bounding box so raymarching works both outside and inside AABB
        gl.glCullFace(GL_FRONT)
        gl.glUniformMatrix4fv(gl.glGetUniformLocation(self.prog, b"uVP"), 1, GL_FALSE, vp_col.ctypes.data_as(ctypes.POINTER(c_float)))
        gl.glUniform3f(gl.glGetUniformLocation(self.prog, b"uCamPos"), float(cam_pos[0]), float(cam_pos[1]), float(cam_pos[2]))
        gl.glUniform3i(gl.glGetUniformLocation(self.prog, b"uGridSize"), *self.grid_shape)
        gl.glUniform3fv(gl.glGetUniformLocation(self.prog, b"uPalette"), 256, palette.ctypes.data_as(ctypes.POINTER(c_float)))
        gl.glActiveTexture(GL_TEXTURE0)
        gl.glBindTexture(GL_TEXTURE_3D, self.tex)
        gl.glUniform1i(gl.glGetUniformLocation(self.prog, b"uVoxelTex"), 0)
        gl.glBindVertexArray(self.vao)
        gl.glDrawElementsInstanced(GL_TRIANGLES, self.n_indices, GL_UNSIGNED_INT, c_void_p(0), n_instances)
        gl.glCullFace(GL_BACK)

    def destroy(self):
        self.gl.glDeleteTextures(1, byref(c_uint(self.tex)))
        self.gl.glDeleteVertexArrays(1, byref(c_uint(self.vao)))
        self.gl.glDeleteBuffers(1, byref(c_uint(self.vbo)))
        self.gl.glDeleteBuffers(1, byref(c_uint(self.ibo)))


# ---------------------------- Benchmark Runner ----------------------------
def time_method(gl: GL, fbo: OffscreenFBO, draw_fn, warmup: int = 12, iters: int = 50):
    q = c_uint(0)
    gl.glGenQueries(1, byref(q))
    qid = q.value
    fbo.bind()

    for _ in range(warmup):
        gl.glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        draw_fn()
    gl.glFinish()

    times_ms = []
    for _ in range(iters):
        gl.glBeginQuery(GL_TIME_ELAPSED, qid)
        gl.glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        draw_fn()
        gl.glEndQuery(GL_TIME_ELAPSED)
        ns = c_uint64(0)
        gl.glGetQueryObjectui64v(qid, GL_QUERY_RESULT, byref(ns))
        times_ms.append(ns.value / 1e6)

    gl.glDeleteQueries(1, byref(q))
    arr = np.array(times_ms, dtype=np.float64)
    return float(np.median(arr)), float(np.percentile(arr, 95))


def run_benchmark_suite(vol: VoxelVolume, gl: GL, fbo: OffscreenFBO, progs: dict, scenarios: list, save_strip_path=None, skip_naive=False):
    print(f"\n=== Dataset: {vol.name} | shape={vol.grid.shape} | voxels={vol.voxel_count:,} ===")
    t0 = time.perf_counter()
    culled_v, culled_i = build_culled_mesh(vol.grid)
    t_culled = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    greedy_v, greedy_i = build_greedy_mesh(vol.grid)
    t_greedy = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    slices_d = build_6dir_slices(vol.grid, sparse_tile=0)
    t_slices = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    sparse_d = build_6dir_slices(vol.grid, sparse_tile=16)
    t_sparse = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    dda_tex, dda_v, dda_i = build_dda_volume(vol.grid)
    t_dda = (time.perf_counter() - t0) * 1000

    naive_v = naive_i = None
    t_naive = 0.0
    if not skip_naive:
        t0 = time.perf_counter()
        naive_v, naive_i = build_naive_mesh(vol.grid)
        t_naive = (time.perf_counter() - t0) * 1000

    # Create instance VBO (will be updated per scenario)
    inst_vbo = c_uint(0)
    gl.glGenBuffers(1, byref(inst_vbo))

    renderers = {}
    if not skip_naive:
        renderers["naive_mesh"] = MeshRenderer(gl, progs["mesh"], naive_v, naive_i, inst_vbo.value)
    renderers["culled_mesh"] = MeshRenderer(gl, progs["mesh"], culled_v, culled_i, inst_vbo.value)
    renderers["greedy_mesh"] = MeshRenderer(gl, progs["mesh"], greedy_v, greedy_i, inst_vbo.value)
    renderers["slices_6dir"] = SliceRenderer(gl, progs["slice"], slices_d, inst_vbo.value)
    renderers["sparse_quads"] = SliceRenderer(gl, progs["slice"], sparse_d, inst_vbo.value)
    renderers["dda_raymarch"] = DDARenderer(gl, progs["dda"], dda_tex, dda_v, dda_i, vol.grid.shape, inst_vbo.value)

    build_ms = {
        "naive_mesh": t_naive,
        "culled_mesh": t_culled,
        "greedy_mesh": t_greedy,
        "slices_6dir": t_slices,
        "sparse_quads": t_sparse,
        "dda_raymarch": t_dda,
    }

    stats = {}
    for name, r in renderers.items():
        extra = {}
        if isinstance(r, SliceRenderer) and r.total_px > 0:
            extra["fill_efficiency"] = round(r.opaque_px / r.total_px, 4)
        stats[name] = {
            "triangles": r.n_tris,
            "vram_mb": round(r.vram_bytes / (1024 * 1024), 3),
            "build_ms": round(build_ms[name], 1),
            **extra,
        }
        fe_str = f" | fill_eff={extra['fill_efficiency']*100:.1f}%" if "fill_efficiency" in extra else ""
        print(f"  [Geo] {name:14s}: tris={r.n_tris:9,d} | VRAM={stats[name]['vram_mb']:6.2f} MB | build={stats[name]['build_ms']:6.1f} ms{fe_str}")

    scenario_results = {}
    sx, sy, sz = vol.grid.shape
    diag = math.sqrt(sx * sx + sy * sy + sz * sz)

    for sc_idx, sc in enumerate(scenarios):
        sc_name = sc["name"]
        grid_side = sc["grid_side"]
        n_inst = grid_side * grid_side
        dist_mul = sc["dist_mul"]
        offs = make_instance_offsets(grid_side, vol.grid.shape, spacing_mul=sc.get("spacing", 1.2))

        gl.glBindBuffer(GL_ARRAY_BUFFER, inst_vbo.value)
        gl.glBufferData(GL_ARRAY_BUFFER, offs.nbytes, offs.ctypes.data_as(c_void_p), GL_STATIC_DRAW)

        spread = diag * (1.0 + 0.65 * (grid_side - 1))
        cam_pos = np.array([0.75 * spread * dist_mul, -1.05 * spread * dist_mul, 0.55 * spread * dist_mul], dtype=np.float32)
        target = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        P = perspective(45.0, fbo.w / fbo.h, max(0.5, spread * 0.01), spread * 15.0)
        V = look_at(cam_pos, target)
        VP = (P @ V).T.copy()  # column-major for OpenGL

        sc_out = {}
        images = {}
        print(f"  -- Scenario: {sc_name} ({n_inst}x instances, {fbo.w}x{fbo.h}) --")
        for name, r in renderers.items():
            if name == "dda_raymarch":
                fn = lambda r=r: r.draw(VP, cam_pos, vol.palette, n_inst)
            else:
                fn = lambda r=r: r.draw(VP, vol.palette, n_inst)
            med_ms, p95_ms = time_method(gl, fbo, fn, warmup=12, iters=50)
            fps = 1000.0 / med_ms if med_ms > 0 else 0.0
            sc_out[name] = {"median_ms": round(med_ms, 4), "p95_ms": round(p95_ms, 4), "fps": round(fps, 1)}
            if sc_idx == 0 and name != "naive_mesh":
                images[name] = fbo.read_rgb()

        # Check pixel equivalence against culled_mesh on first scenario
        if sc_idx == 0 and "culled_mesh" in images:
            ref = images["culled_mesh"].astype(np.int16)
            for name, img in images.items():
                diff = np.abs(img.astype(np.int16) - ref).max(axis=2)
                mismatch_pct = float(np.mean(diff > 2) * 100.0)
                sc_out[name]["diff_pct"] = round(mismatch_pct, 3)

            if save_strip_path:
                order = ["culled_mesh", "greedy_mesh", "slices_6dir", "sparse_quads", "dda_raymarch"]
                # Crop center square of each and downscale to 480x270 strip
                tiles = []
                for k in order:
                    im = Image.fromarray(images[k]).resize((480, 270), Image.NEAREST)
                    tiles.append(im)
                strip = Image.new("RGB", (480 * len(tiles), 270))
                for i, im in enumerate(tiles):
                    strip.paste(im, (i * 480, 0))
                strip.save(save_strip_path)

        for name, res in sc_out.items():
            d_str = f" | diff={res['diff_pct']:.3f}%" if "diff_pct" in res else ""
            print(f"     {name:14s}: {res['median_ms']:7.3f} ms (p95={res['p95_ms']:7.3f} ms, {res['fps']:7.1f} FPS){d_str}")
        scenario_results[sc_name] = sc_out

    for r in renderers.values():
        r.destroy()
    gl.glDeleteBuffers(1, byref(inst_vbo))
    return {"shape": list(vol.grid.shape), "voxels": vol.voxel_count, "geometry": stats, "scenarios": scenario_results}


def main():
    W, H = 1920, 1080
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.abspath(os.path.join(script_dir, "..", ".."))
    out_dir = os.path.join(repo_root, "build", "voxel-bench")
    os.makedirs(out_dir, exist_ok=True)

    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 4)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.set_mode((64, 64), pygame.OPENGL | pygame.HIDDEN)

    gl = GL()
    renderer_name = gl.glGetString(GL_RENDERER).decode("utf-8", "replace")
    gl_ver = gl.glGetString(GL_VERSION).decode("utf-8", "replace")
    print(f"OpenGL Renderer: {renderer_name}")
    print(f"OpenGL Version : {gl_ver}")
    print(f"Benchmark FBO  : {W}x{H}")

    gl.glEnable(GL_DEPTH_TEST)
    gl.glDepthFunc(GL_LESS)
    gl.glEnable(GL_CULL_FACE)
    gl.glFrontFace(GL_CCW)
    gl.glCullFace(GL_BACK)
    gl.glClearColor(0.10, 0.11, 0.14, 1.0)

    progs = {
        "mesh": gl.compile_program(MESH_VS, MESH_FS),
        "slice": gl.compile_program(SLICE_VS, SLICE_FS),
        "dda": gl.compile_program(DDA_VS, DDA_FS),
    }
    fbo = OffscreenFBO(gl, W, H)
    gl.check_error("init")

    all_results = {
        "gpu": renderer_name,
        "gl_version": gl_ver,
        "resolution": [W, H],
        "datasets": {},
    }

    # 1. Project V1 Worker (152-voxel character)
    v1_path = os.path.join(repo_root, "assets", "v1", "worker_v2.npz")
    vol_v1 = load_v1_worker(v1_path)
    all_results["datasets"]["v1_worker_152"] = run_benchmark_suite(
        vol_v1, gl, fbo, progs,
        scenarios=[
            {"name": "1x_normal", "grid_side": 1, "dist_mul": 1.05},
            {"name": "1x_closeup", "grid_side": 1, "dist_mul": 0.45},
            {"name": "64x_crowd", "grid_side": 8, "dist_mul": 0.85},
            {"name": "256x_crowd", "grid_side": 16, "dist_mul": 0.80},
        ],
        save_strip_path=os.path.join(out_dir, "verify_v1_worker.png"),
    )

    # 2. Project V5.4 Motorbike + Rider (64-level, >1M voxels)
    v54_path = os.path.join(repo_root, "assets", "v5", "motorbike-ultra", "v54", "V5.4-motorbike-ultra-64.npz")
    vol_bike = load_v54_motorbike_64(v54_path)
    all_results["datasets"]["v54_motorbike_64"] = run_benchmark_suite(
        vol_bike, gl, fbo, progs,
        scenarios=[
            {"name": "1x_normal", "grid_side": 1, "dist_mul": 1.05},
            {"name": "1x_closeup", "grid_side": 1, "dist_mul": 0.50},
            {"name": "16x_fleet", "grid_side": 4, "dist_mul": 0.85},
        ],
        save_strip_path=os.path.join(out_dir, "verify_v54_motorbike.png"),
        skip_naive=True,  # 1.1M voxels * 12 tris = 13.5M tris, skip to keep RAM/build fast
    )

    # 3. Scaling test: Terrain cube N = 32, 64, 128, 256
    for n in [32, 64, 128, 256]:
        vol_t = make_terrain_cube(n)
        all_results["datasets"][f"terrain_{n}"] = run_benchmark_suite(
            vol_t, gl, fbo, progs,
            scenarios=[
                {"name": "1x_fullframe", "grid_side": 1, "dist_mul": 0.90},
                {"name": "16x_grid", "grid_side": 4, "dist_mul": 0.80},
            ],
            skip_naive=(n >= 256),
        )

    # 4. Worst-case fragmented porous surface (foliage/sponge) N = 64, 128
    for n in [64, 128]:
        vol_f = make_fragmented_sponge(n)
        all_results["datasets"][f"fragmented_{n}"] = run_benchmark_suite(
            vol_f, gl, fbo, progs,
            scenarios=[
                {"name": "1x_fullframe", "grid_side": 1, "dist_mul": 0.95},
                {"name": "1x_distant_subpixel", "grid_side": 1, "dist_mul": 4.50},
                {"name": "64x_forest", "grid_side": 8, "dist_mul": 0.85},
            ],
            save_strip_path=os.path.join(out_dir, f"verify_fragmented_{n}.png") if n == 64 else None,
            skip_naive=(n >= 128),
        )

    out_json = os.path.join(out_dir, "results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved full benchmark results to {out_json}")

    fbo.destroy()
    for p in progs.values():
        gl.glDeleteProgram(p)
    pygame.quit()


if __name__ == "__main__":
    main()
