"""Which functions of the game take the time? Pretends to be the editor's debugger, switches the engine's own script profiler
on and adds up what it reports.

  tools/dev/profile.sh [run.sh options] script.gd [options]      e.g. tools/dev/profile.sh -t 100 tools/dev/start.gd --full

Environment: PROFILE_ROWS=40, PROFILE_FROM / PROFILE_TO = seconds after the start to look at (default: everything).
Everything runs slower with the profiler on, small functions that are called often most of all: compare, don't quote."""
import os, socket, struct, sys, time

SIZES = {5: 8, 6: 8, 7: 16, 8: 16, 9: 12, 10: 12, 11: 24, 12: 16, 13: 16, 14: 16, 15: 16, 16: 24, 17: 36, 18: 48, 19: 64, 20: 16}


class Reader:
    def __init__(self, b):
        self.b, self.i = b, 0

    def u32(self):
        v = struct.unpack_from("<I", self.b, self.i)[0]
        self.i += 4
        return v

    def text(self):
        n = self.u32()
        s = self.b[self.i:self.i + n].decode("utf-8", "replace")
        self.i += (n + 3) & ~3
        return s

    def value(self):
        head = self.u32()
        kind, wide = head & 0xff, bool(head & 0x10000)
        if kind == 0:
            return None
        if kind == 1:
            return bool(self.u32())
        if kind == 2:
            v = struct.unpack_from("<q" if wide else "<i", self.b, self.i)[0]
            self.i += 8 if wide else 4
            return v
        if kind == 3:
            v = struct.unpack_from("<d" if wide else "<f", self.b, self.i)[0]
            self.i += 8 if wide else 4
            return v
        if kind in (4, 21):
            return self.text()
        if kind == 27:
            return {str(self.value()): self.value() for _ in range(self.u32() & 0x7fffffff)}
        if kind == 28:
            if head >> 16 & 3:
                self.u32() if (head >> 16 & 3) == 1 else self.text()
            return [self.value() for _ in range(self.u32() & 0x7fffffff)]
        if kind in SIZES:
            self.i += SIZES[kind] * (2 if wide else 1)
            return None
        raise ValueError("kind %d" % kind)


def pack(v):
    if isinstance(v, bool):
        return struct.pack("<II", 1, v)
    if isinstance(v, int):
        return struct.pack("<Iq", 2 | 0x10000, v)
    if isinstance(v, str):
        b = v.encode()
        return struct.pack("<II", 4, len(b)) + b + b"\0" * (-len(b) % 4)
    return struct.pack("<II", 28, len(v)) + b"".join(pack(x) for x in v)


def main(port):
    s = socket.socket()
    s.bind(("127.0.0.1", port))
    s.listen(1)
    s.settimeout(60)
    c, _ = s.accept()
    c.settimeout(None)
    t0 = time.time()
    names, sums, frames, asked = {}, {}, 0, False
    lo, hi = float(os.environ.get("PROFILE_FROM", 0)), float(os.environ.get("PROFILE_TO", 1e9))

    def read(n):
        b = b""
        while len(b) < n:
            d = c.recv(min(n - len(b), 1 << 20))
            if not d:
                raise EOFError
            b += d
        return b

    try:
        while True:
            b = read(struct.unpack("<I", read(4))[0])
            if not asked:
                # The first thing the game says tells us which thread is the main one.
                asked = True
                first = Reader(b).value()
                m = pack(["profiler:servers", first[1], [True, [16384, False]]])
                c.sendall(struct.pack("<I", len(m)) + m)
            try:
                msg = Reader(b).value()
            except (ValueError, struct.error):
                continue
            what, data = msg[0], msg[-1]
            if what == "servers:function_signature":
                names[data[1]] = data[0]
            elif what == "servers:profile_frame" and lo <= time.time() - t0 <= hi:
                frames += 1
                # frame, four times, script time, servers..., then the functions, five numbers each
                i = 6
                n = data[i]
                i += 1
                for _ in range(n):
                    i += 1
                    i += 1 + data[i]
                n = data[i] // 5 if data[i] % 5 == 0 and data[i] > len(data) - i - 2 else data[i]
                f = data[i + 1:]
                for k in range(0, len(f) - 4, 5):
                    q = sums.setdefault(f[k], [0, 0.0, 0.0])
                    q[0] += f[k + 1]
                    q[1] += f[k + 2]
                    q[2] += f[k + 3]
    except (EOFError, ConnectionError):
        pass
    rows = int(os.environ.get("PROFILE_ROWS", 40))
    print("%d frames, %d functions" % (frames, len(sums)))
    for title, k in (("own time", 1), ("with everything called from it", 2)):
        print("\n%s\n%9s %9s %9s" % (title, "own ms", "all ms", "calls"))
        for sig, q in sorted(sums.items(), key=lambda e: -e[1][k])[:rows]:
            print("%9.1f %9.1f %9d  %s" % (q[1] * 1000, q[2] * 1000, q[0], str(names.get(sig, sig)).replace("res://", "")))


main(int(sys.argv[1]))
