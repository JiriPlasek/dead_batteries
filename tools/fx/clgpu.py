"""Just enough OpenCL through ctypes to run compute kernels on the graphics card. No packages to install: the
driver ships OpenCL.dll. Prefers NVIDIA, takes any GPU otherwise."""
import ctypes as C
import os

import numpy as np

_cl = C.WinDLL("OpenCL.dll") if os.name == "nt" else C.CDLL("libOpenCL.so.1")
_vp, _sz, _u32, _i32, _u64 = C.c_void_p, C.c_size_t, C.c_uint32, C.c_int32, C.c_uint64
for _n in ("clCreateContext", "clCreateCommandQueue", "clCreateProgramWithSource", "clCreateKernel", "clCreateBuffer"):
    getattr(_cl, _n).restype = _vp


def _chk(err, what):
    if err:
        raise RuntimeError(f"OpenCL error {err} in {what}")


def _info(fn, obj, what):
    n = _sz()
    fn(_vp(obj), _u32(what), _sz(0), None, C.byref(n))
    b = C.create_string_buffer(n.value)
    fn(_vp(obj), _u32(what), n, b, None)
    return b.raw


class Buffer:
    def __init__(self, ctx, nbytes):
        self.ctx, self.nbytes = ctx, int(nbytes)
        e = _i32()
        self.h = _cl.clCreateBuffer(_vp(ctx.ctx), _u64(1), _sz(self.nbytes), None, C.byref(e))
        _chk(e.value, f"clCreateBuffer({self.nbytes / 1e6:.1f} MB)")

    def release(self):
        if self.h:
            _cl.clReleaseMemObject(_vp(self.h))
            self.h = None

    def __del__(self):
        try:
            self.release()
        except Exception:
            pass


class Kernel:
    def __init__(self, ctx, prog, name):
        e = _i32()
        self.ctx, self.name = ctx, name
        self.h = _cl.clCreateKernel(_vp(prog), name.encode(), C.byref(e))
        _chk(e.value, "clCreateKernel " + name)

    def __call__(self, size, *args, local=None):
        for i, a in enumerate(args):
            if isinstance(a, Buffer):
                v = _vp(a.h)
            elif isinstance(a, (bool, int, np.integer)):
                v = _i32(int(a))
            elif isinstance(a, (float, np.floating)):
                v = C.c_float(float(a))
            elif isinstance(a, tuple):                      # int4 / float4
                a4 = tuple(a) + (0,) * (4 - len(a))
                v = (_i32 * 4)(*a4) if all(isinstance(q, (int, np.integer)) for q in a4) else (C.c_float * 4)(*[float(q) for q in a4])
            else:
                raise TypeError(f"{self.name} argument {i}: {type(a)}")
            _chk(_cl.clSetKernelArg(_vp(self.h), _u32(i), _sz(C.sizeof(v)), C.byref(v)), f"{self.name} argument {i}")
        size = (size,) if isinstance(size, int) else tuple(size)
        g = (_sz * len(size))(*size)
        l = (_sz * len(size))(*local) if local else None
        _chk(_cl.clEnqueueNDRangeKernel(_vp(self.ctx.queue), _vp(self.h), _u32(len(size)), None, g, l, 0, None, None), self.name)
        self.ctx.count += 1
        if self.ctx.count % 24 == 0:
            _cl.clFlush(_vp(self.ctx.queue))                # hand work over in small pieces: the desktop stays smooth


class Context:
    def __init__(self):
        n = _u32()
        _chk(_cl.clGetPlatformIDs(0, None, C.byref(n)), "clGetPlatformIDs")
        pl = (_vp * n.value)()
        _cl.clGetPlatformIDs(n, pl, None)
        found = []
        for p in pl:
            m = _u32()
            if _cl.clGetDeviceIDs(_vp(p), _u64(4), 0, None, C.byref(m)) or not m.value:
                continue
            dv = (_vp * m.value)()
            _cl.clGetDeviceIDs(_vp(p), _u64(4), m, dv, None)
            for d in dv:
                name = _info(_cl.clGetDeviceInfo, d, 0x102B).rstrip(b"\0").decode()
                found.append((0 if "NVIDIA" in name else 1, name, d))
        if not found:
            raise RuntimeError("no OpenCL GPU")
        _, self.name, self.dev = sorted(found, key=lambda t: t[0])[0]
        e = _i32()
        d = _vp(self.dev)
        self.ctx = _cl.clCreateContext(None, 1, C.byref(d), None, None, C.byref(e))
        _chk(e.value, "clCreateContext")
        self.queue = _cl.clCreateCommandQueue(_vp(self.ctx), d, _u64(0), C.byref(e))
        _chk(e.value, "clCreateCommandQueue")
        self.count = 0

    def build(self, src, options=""):
        e = _i32()
        b = src.encode()
        s, l = C.c_char_p(b), _sz(len(b))
        prog = _cl.clCreateProgramWithSource(_vp(self.ctx), 1, C.byref(s), C.byref(l), C.byref(e))
        _chk(e.value, "clCreateProgramWithSource")
        d = _vp(self.dev)
        err = _cl.clBuildProgram(_vp(prog), 1, C.byref(d), ("-cl-mad-enable -cl-fast-relaxed-math " + options).encode(), None, None)
        if err:
            n = _sz()
            _cl.clGetProgramBuildInfo(_vp(prog), d, _u32(0x1183), _sz(0), None, C.byref(n))
            log = C.create_string_buffer(n.value)
            _cl.clGetProgramBuildInfo(_vp(prog), d, _u32(0x1183), n, log, None)
            raise RuntimeError("OpenCL build failed\n" + log.value.decode(errors="replace"))
        return prog

    def kernel(self, prog, name):
        return Kernel(self, prog, name)

    def alloc(self, nbytes):
        return Buffer(self, nbytes)

    def floats(self, n, zero=True):
        b = Buffer(self, int(n) * 4)
        if zero:
            self.fill(b, 0.0)
        return b

    def upload(self, arr, buf=None):
        arr = np.ascontiguousarray(arr)
        buf = buf or Buffer(self, arr.nbytes)
        _chk(_cl.clEnqueueWriteBuffer(_vp(self.queue), _vp(buf.h), 1, _sz(0), _sz(arr.nbytes), arr.ctypes.data_as(_vp), 0, None, None), "write")
        return buf

    def read(self, buf, dtype=np.float32, shape=None, offset=0, nbytes=None):
        n = nbytes or buf.nbytes - offset
        out = np.empty(n // np.dtype(dtype).itemsize, dtype)
        _chk(_cl.clEnqueueReadBuffer(_vp(self.queue), _vp(buf.h), 1, _sz(offset), _sz(n), out.ctypes.data_as(_vp), 0, None, None), "read")
        return out.reshape(shape) if shape is not None else out

    def fill(self, buf, value=0.0):
        v = C.c_float(value)
        _chk(_cl.clEnqueueFillBuffer(_vp(self.queue), _vp(buf.h), C.byref(v), _sz(4), _sz(0), _sz(buf.nbytes), 0, None, None), "fill")

    def copy(self, src, dst):
        _chk(_cl.clEnqueueCopyBuffer(_vp(self.queue), _vp(src.h), _vp(dst.h), _sz(0), _sz(0), _sz(min(src.nbytes, dst.nbytes)), 0, None, None), "copy")

    def finish(self):
        _chk(_cl.clFinish(_vp(self.queue)), "clFinish")
