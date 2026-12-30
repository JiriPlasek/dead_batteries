"""Gives an exported Godot exe its own icon and version information, through the Windows resource functions.

    brand_exe.py game.exe icon.ico 0.1.0 "Dead Batteries"

Godot can do this itself during export, but gives up when a virus scanner still holds the freshly written file; this waits.
"""
import ctypes, struct, sys, time
from ctypes import wintypes as w

k = ctypes.WinDLL("kernel32", use_last_error=True)
RT_ICON, RT_GROUP_ICON, RT_VERSION = 3, 14, 16
ENUMRES = ctypes.WINFUNCTYPE(w.BOOL, w.HMODULE, ctypes.c_void_p, ctypes.c_void_p, w.LPARAM)
ENUMLANG = ctypes.WINFUNCTYPE(w.BOOL, w.HMODULE, ctypes.c_void_p, ctypes.c_void_p, w.WORD, w.LPARAM)
k.LoadLibraryExW.restype = w.HMODULE
k.LoadLibraryExW.argtypes = [w.LPCWSTR, w.HANDLE, w.DWORD]
k.FreeLibrary.argtypes = [w.HMODULE]
k.EnumResourceNamesW.argtypes = [w.HMODULE, ctypes.c_void_p, ENUMRES, w.LPARAM]
k.EnumResourceLanguagesW.argtypes = [w.HMODULE, ctypes.c_void_p, ctypes.c_void_p, ENUMLANG, w.LPARAM]
k.BeginUpdateResourceW.restype = w.HANDLE
k.BeginUpdateResourceW.argtypes = [w.LPCWSTR, w.BOOL]
k.UpdateResourceW.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, w.WORD, ctypes.c_void_p, w.DWORD]
k.EndUpdateResourceW.argtypes = [w.HANDLE, w.BOOL]


def listing(exe, kind):
    """[(name or number, language)] of all resources of a kind."""
    h = k.LoadLibraryExW(exe, None, 0x22)          # As a data file, nothing runs.
    if not h:
        raise ctypes.WinError(ctypes.get_last_error())
    out = []

    def on_name(mod, typ, name, _):
        label = name if (name or 0) >> 16 == 0 else ctypes.wstring_at(name)

        def on_lang(_m, _t, _n, lang, _l):
            out.append((label, lang))
            return True
        k.EnumResourceLanguagesW(mod, typ, name, ENUMLANG(on_lang), 0)
        return True
    k.EnumResourceNamesW(h, kind, ENUMRES(on_name), 0)
    k.FreeLibrary(h)
    return out


def ico(path):
    d = open(path, "rb").read()
    n = struct.unpack_from("<HHH", d)[2]
    for i in range(n):
        wd, hg, col, res, planes, bits, size, off = struct.unpack_from("<BBBBHHII", d, 6 + i * 16)
        yield (wd, hg, col, res, planes or 1, bits or 32, size), d[off:off + size]


def pad(b):
    return b + b"\0" * (-len(b) % 4)


def block(key, value=b"", text=False, children=b""):
    head = pad(b"\0" * 6 + key.encode("utf-16-le") + b"\0\0")
    body = pad(head + value) if children else head + value
    body += children
    return struct.pack("<HHH", len(body), len(value) // (2 if text else 1), int(text)) + body[6:]


def version(v, name):
    a, b, c = (list(map(int, v.split("."))) + [0, 0, 0])[:3]
    fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, a << 16 | b, c << 16, a << 16 | b, c << 16, 0x3F, 0, 0x40004, 1, 0, 0, 0)
    words = {"CompanyName": "", "FileDescription": name, "FileVersion": v, "InternalName": name, "LegalCopyright": "", "OriginalFilename": "DeadBatteries.exe", "ProductName": name, "ProductVersion": v}
    rows = b"".join(pad(block(x, (y + "\0").encode("utf-16-le"), True)) for x, y in words.items())
    strings = block("StringFileInfo", text=True, children=block("040904B0", text=True, children=rows))
    var = block("VarFileInfo", text=True, children=block("Translation", struct.pack("<HH", 0x409, 1200)))
    return block("VS_VERSION_INFO", fixed, children=pad(strings) + var)


def main(exe, icon, v, name):
    old_icons, old_groups, old_ver = listing(exe, RT_ICON), listing(exe, RT_GROUP_ICON), listing(exe, RT_VERSION)
    images = list(ico(icon))
    keep = []

    def ref(x):
        if isinstance(x, int):
            return x
        keep.append(ctypes.create_unicode_buffer(x))
        return ctypes.addressof(keep[-1])

    for attempt in range(60):
        h = k.BeginUpdateResourceW(exe, False)
        if h:
            def put(kind, label, lang, data):
                buf = ctypes.create_string_buffer(data, len(data)) if data is not None else None
                if not k.UpdateResourceW(h, kind, ref(label), lang, buf, len(data) if data is not None else 0):
                    raise ctypes.WinError(ctypes.get_last_error())
            for label, lang in old_icons:
                put(RT_ICON, label, lang, None)
            group, lang = old_groups[0] if old_groups else ("GAME_ICON", 0x409)
            table = struct.pack("<HHH", 0, 1, len(images))
            for i, (e, data) in enumerate(images):
                put(RT_ICON, i + 1, lang, data)
                table += struct.pack("<BBBBHHIH", *e, i + 1)
            put(RT_GROUP_ICON, group, lang, table)
            for label, lang2 in old_ver:
                put(RT_VERSION, label, lang2, None)
            put(RT_VERSION, 1, 0x409, version(v, name))
            if k.EndUpdateResourceW(h, False):
                print("  branded %s: %d icon sizes, version %s" % (exe.replace("\\", "/").rsplit("/", 1)[-1], len(images), v))
                return
        time.sleep(0.5)
    raise SystemExit("could not write to %s: %s" % (exe, ctypes.WinError(ctypes.get_last_error())))


main(*sys.argv[1:5])
