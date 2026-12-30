"""Minimal ctypes OpenGL 4.3+ loader for Windows (uses opengl32.dll + wglGetProcAddress)."""
import ctypes
from ctypes import (
    c_char, c_char_p, c_int, c_uint, c_int64, c_uint64, c_float, c_void_p,
    c_size_t, c_ssize_t, POINTER, byref, create_string_buffer,
)

# OpenGL constants
GL_FALSE = 0
GL_TRUE = 1
GL_NO_ERROR = 0

GL_DEPTH_BUFFER_BIT = 0x00000100
GL_COLOR_BUFFER_BIT = 0x00004000

GL_TRIANGLES = 0x0004

GL_LESS = 0x0201
GL_LEQUAL = 0x0203

GL_FRONT = 0x0404
GL_BACK = 0x0405
GL_CULL_FACE = 0x0B44
GL_DEPTH_TEST = 0x0B71
GL_CCW = 0x0901

GL_UNSIGNED_BYTE = 0x1401
GL_INT = 0x1404
GL_UNSIGNED_INT = 0x1405
GL_FLOAT = 0x1406

GL_RGBA = 0x1908
GL_RGBA8 = 0x8058
GL_RED_INTEGER = 0x8D94
GL_R8UI = 0x8232
GL_DEPTH_COMPONENT24 = 0x81A6

GL_TEXTURE_2D = 0x0DE1
GL_TEXTURE_3D = 0x806F
GL_TEXTURE_2D_ARRAY = 0x8C1A
GL_TEXTURE_MAG_FILTER = 0x2800
GL_TEXTURE_MIN_FILTER = 0x2801
GL_TEXTURE_WRAP_S = 0x2802
GL_TEXTURE_WRAP_T = 0x2803
GL_TEXTURE_WRAP_R = 0x8072
GL_NEAREST = 0x2600
GL_CLAMP_TO_EDGE = 0x812F
GL_TEXTURE0 = 0x84C0
GL_UNPACK_ALIGNMENT = 0x0CF5

GL_ARRAY_BUFFER = 0x8892
GL_ELEMENT_ARRAY_BUFFER = 0x8893
GL_STATIC_DRAW = 0x88E4

GL_FRAGMENT_SHADER = 0x8B30
GL_VERTEX_SHADER = 0x8B31
GL_COMPILE_STATUS = 0x8B81
GL_LINK_STATUS = 0x8B82
GL_INFO_LOG_LENGTH = 0x8B84

GL_FRAMEBUFFER = 0x8D40
GL_RENDERBUFFER = 0x8D41
GL_COLOR_ATTACHMENT0 = 0x8CE0
GL_DEPTH_ATTACHMENT = 0x8D00
GL_FRAMEBUFFER_COMPLETE = 0x8CD5

GL_TIME_ELAPSED = 0x88BF
GL_QUERY_RESULT = 0x8866

GL_VENDOR = 0x1F00
GL_RENDERER = 0x1F01
GL_VERSION = 0x1F02


class GL:
    """Thin wrapper binding needed OpenGL 1.1 and modern GL 3.3/4.x functions."""

    def __init__(self):
        self._lib = ctypes.windll.opengl32
        self._wglGetProcAddress = self._lib.wglGetProcAddress
        self._wglGetProcAddress.argtypes = [c_char_p]
        self._wglGetProcAddress.restype = c_void_p

        # Core 1.1 functions directly from opengl32.dll
        self._bind_core("glGetError", c_uint, [])
        self._bind_core("glGetString", c_char_p, [c_uint])
        self._bind_core("glViewport", None, [c_int, c_int, c_int, c_int])
        self._bind_core("glClearColor", None, [c_float, c_float, c_float, c_float])
        self._bind_core("glClear", None, [c_uint])
        self._bind_core("glEnable", None, [c_uint])
        self._bind_core("glDisable", None, [c_uint])
        self._bind_core("glCullFace", None, [c_uint])
        self._bind_core("glFrontFace", None, [c_uint])
        self._bind_core("glDepthFunc", None, [c_uint])
        self._bind_core("glDepthMask", None, [c_uint])
        self._bind_core("glFinish", None, [])
        self._bind_core("glFlush", None, [])
        self._bind_core("glDrawArrays", None, [c_uint, c_int, c_int])
        self._bind_core("glDrawElements", None, [c_uint, c_int, c_uint, c_void_p])
        self._bind_core("glGenTextures", None, [c_int, POINTER(c_uint)])
        self._bind_core("glDeleteTextures", None, [c_int, POINTER(c_uint)])
        self._bind_core("glBindTexture", None, [c_uint, c_uint])
        self._bind_core("glTexParameteri", None, [c_uint, c_uint, c_int])
        self._bind_core("glTexImage2D", None, [c_uint, c_int, c_int, c_int, c_int, c_int, c_uint, c_uint, c_void_p])
        self._bind_core("glPixelStorei", None, [c_uint, c_int])
        self._bind_core("glReadPixels", None, [c_int, c_int, c_int, c_int, c_uint, c_uint, c_void_p])

        # Modern GL extension functions via wglGetProcAddress
        self._bind_ext("glActiveTexture", None, [c_uint])
        self._bind_ext("glTexImage3D", None, [c_uint, c_int, c_int, c_int, c_int, c_int, c_int, c_uint, c_uint, c_void_p])

        self._bind_ext("glGenVertexArrays", None, [c_int, POINTER(c_uint)])
        self._bind_ext("glDeleteVertexArrays", None, [c_int, POINTER(c_uint)])
        self._bind_ext("glBindVertexArray", None, [c_uint])

        self._bind_ext("glGenBuffers", None, [c_int, POINTER(c_uint)])
        self._bind_ext("glDeleteBuffers", None, [c_int, POINTER(c_uint)])
        self._bind_ext("glBindBuffer", None, [c_uint, c_uint])
        self._bind_ext("glBufferData", None, [c_uint, c_ssize_t, c_void_p, c_uint])

        self._bind_ext("glEnableVertexAttribArray", None, [c_uint])
        self._bind_ext("glVertexAttribPointer", None, [c_uint, c_int, c_uint, c_uint, c_int, c_void_p])
        self._bind_ext("glVertexAttribIPointer", None, [c_uint, c_int, c_uint, c_int, c_void_p])
        self._bind_ext("glVertexAttribDivisor", None, [c_uint, c_uint])

        self._bind_ext("glDrawArraysInstanced", None, [c_uint, c_int, c_int, c_int])
        self._bind_ext("glDrawElementsInstanced", None, [c_uint, c_int, c_uint, c_void_p, c_int])

        self._bind_ext("glCreateShader", c_uint, [c_uint])
        self._bind_ext("glDeleteShader", None, [c_uint])
        self._bind_ext("glShaderSource", None, [c_uint, c_int, POINTER(c_char_p), POINTER(c_int)])
        self._bind_ext("glCompileShader", None, [c_uint])
        self._bind_ext("glGetShaderiv", None, [c_uint, c_uint, POINTER(c_int)])
        self._bind_ext("glGetShaderInfoLog", None, [c_uint, c_int, POINTER(c_int), c_char_p])

        self._bind_ext("glCreateProgram", c_uint, [])
        self._bind_ext("glDeleteProgram", None, [c_uint])
        self._bind_ext("glAttachShader", None, [c_uint, c_uint])
        self._bind_ext("glLinkProgram", None, [c_uint])
        self._bind_ext("glUseProgram", None, [c_uint])
        self._bind_ext("glGetProgramiv", None, [c_uint, c_uint, POINTER(c_int)])
        self._bind_ext("glGetProgramInfoLog", None, [c_uint, c_int, POINTER(c_int), c_char_p])

        self._bind_ext("glGetUniformLocation", c_int, [c_uint, c_char_p])
        self._bind_ext("glUniform1i", None, [c_int, c_int])
        self._bind_ext("glUniform1f", None, [c_int, c_float])
        self._bind_ext("glUniform3f", None, [c_int, c_float, c_float, c_float])
        self._bind_ext("glUniform3i", None, [c_int, c_int, c_int, c_int])
        self._bind_ext("glUniform3fv", None, [c_int, c_int, POINTER(c_float)])
        self._bind_ext("glUniformMatrix4fv", None, [c_int, c_int, c_uint, POINTER(c_float)])

        self._bind_ext("glGenFramebuffers", None, [c_int, POINTER(c_uint)])
        self._bind_ext("glDeleteFramebuffers", None, [c_int, POINTER(c_uint)])
        self._bind_ext("glBindFramebuffer", None, [c_uint, c_uint])
        self._bind_ext("glFramebufferTexture2D", None, [c_uint, c_uint, c_uint, c_uint, c_int])
        self._bind_ext("glFramebufferRenderbuffer", None, [c_uint, c_uint, c_uint, c_uint])
        self._bind_ext("glCheckFramebufferStatus", c_uint, [c_uint])

        self._bind_ext("glGenRenderbuffers", None, [c_int, POINTER(c_uint)])
        self._bind_ext("glDeleteRenderbuffers", None, [c_int, POINTER(c_uint)])
        self._bind_ext("glBindRenderbuffer", None, [c_uint, c_uint])
        self._bind_ext("glRenderbufferStorage", None, [c_uint, c_uint, c_int, c_int])

        self._bind_ext("glGenQueries", None, [c_int, POINTER(c_uint)])
        self._bind_ext("glDeleteQueries", None, [c_int, POINTER(c_uint)])
        self._bind_ext("glBeginQuery", None, [c_uint, c_uint])
        self._bind_ext("glEndQuery", None, [c_uint])
        self._bind_ext("glGetQueryObjectui64v", None, [c_uint, c_uint, POINTER(c_uint64)])

    def _bind_core(self, name, restype, argtypes):
        fn = getattr(self._lib, name)
        fn.restype = restype
        fn.argtypes = argtypes
        setattr(self, name, fn)

    def _bind_ext(self, name, restype, argtypes):
        addr = self._wglGetProcAddress(name.encode("ascii"))
        if not addr:
            raise RuntimeError(f"Failed to load OpenGL function: {name}")
        proto = ctypes.WINFUNCTYPE(restype, *argtypes)
        setattr(self, name, proto(addr))

    def check_error(self, tag=""):
        err = self.glGetError()
        if err != GL_NO_ERROR:
            raise RuntimeError(f"OpenGL error 0x{err:X} at {tag}")

    def compile_program(self, vs_src: str, fs_src: str) -> int:
        def _compile(shader_type, src):
            sid = self.glCreateShader(shader_type)
            src_b = src.encode("utf-8")
            ptr = c_char_p(src_b)
            self.glShaderSource(sid, 1, byref(ptr), None)
            self.glCompileShader(sid)
            status = c_int(0)
            self.glGetShaderiv(sid, GL_COMPILE_STATUS, byref(status))
            if not status.value:
                log_len = c_int(0)
                self.glGetShaderiv(sid, GL_INFO_LOG_LENGTH, byref(log_len))
                buf = create_string_buffer(max(1, log_len.value))
                self.glGetShaderInfoLog(sid, len(buf), None, buf)
                raise RuntimeError(f"Shader compile error:\n{buf.value.decode('utf-8', 'replace')}")
            return sid

        vs = _compile(GL_VERTEX_SHADER, vs_src)
        fs = _compile(GL_FRAGMENT_SHADER, fs_src)
        prog = self.glCreateProgram()
        self.glAttachShader(prog, vs)
        self.glAttachShader(prog, fs)
        self.glLinkProgram(prog)
        status = c_int(0)
        self.glGetProgramiv(prog, GL_LINK_STATUS, byref(status))
        if not status.value:
            log_len = c_int(0)
            self.glGetProgramiv(prog, GL_INFO_LOG_LENGTH, byref(log_len))
            buf = create_string_buffer(max(1, log_len.value))
            self.glGetProgramInfoLog(prog, len(buf), None, buf)
            raise RuntimeError(f"Program link error:\n{buf.value.decode('utf-8', 'replace')}")
        self.glDeleteShader(vs)
        self.glDeleteShader(fs)
        return prog
