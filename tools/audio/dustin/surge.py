"""Surge XT as an instrument without a screen. A patch is a dictionary of Surge's own parameter names (the ones in its patch files) and
values in Surge's own units; it is written into the state of the plugin, rendered by DawDreamer, and kept.

Units: times are powers of two in seconds (-3 is 1/8 s), cutoffs are semitones from A 440, levels are linear, pitches semitones.
mod=[(source, parameter, depth)]: velocity, keytrack, wheel, macro1..8, ampeg, filtereg, lfo1..6, random.
Surge XT is GPL 3; the sound that comes out of it is not covered by that. All patches here are our own."""
import os
import re

import numpy as np

import core
from core import SR, keep

APP = os.path.join(core.DL, "surge_xt", "app", "Surge Synth Team")
VST = os.path.join(APP, "Surge XT.vst3", "Contents", "x86_64-win", "Surge XT.vst3").replace("\\", "/")
AL = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"
SOURCES = {"velocity": 1, "keytrack": 2, "bend": 5, "wheel": 6, "macro1": 7, "macro2": 8, "macro3": 9, "macro4": 10, "macro5": 11, "macro6": 12, "macro7": 13, "macro8": 14,
           "ampeg": 15, "filtereg": 16, "lfo1": 17, "lfo2": 18, "lfo3": 19, "lfo4": 20, "lfo5": 21, "lfo6": 22, "slfo1": 23, "slfo2": 24, "random": 31}
OSC = {"classic": 0, "sine": 1, "wavetable": 2, "noise": 3, "fm3": 5, "fm2": 6, "window": 7, "modern": 8, "string": 9, "twist": 10, "alias": 11}
FILT = {"none": 0, "lp12": 1, "lp24": 2, "ladder": 3, "hp12": 4, "hp24": 5, "bp12": 6, "notch12": 7, "comb": 8, "snh": 9, "vintage": 10, "obxd2": 11, "obxd4": 12, "k35lp": 13, "k35hp": 14,
        "diode": 15, "warplp": 16, "warphp": 17, "warpn": 18, "warpbp": 19, "obxdhp": 20, "obxdn": 21, "obxdbp": 22, "notch24": 23, "bp24": 24, "combneg": 25, "apf": 26, "tripole": 33}
_xml = None


def _dec(s):
    n, d = s.split(".", 1)
    v = np.array([AL.index(c) for c in d], dtype=np.uint8)
    b = ((v[:, None] >> np.arange(6)) & 1).reshape(-1)[: int(n) * 8]
    return np.packbits(b.reshape(-1, 8), axis=1, bitorder="little").tobytes()


def _enc(b):
    v = np.unpackbits(np.frombuffer(b, dtype=np.uint8), bitorder="little")
    k = (len(v) + 5) // 6
    v = np.pad(v, (0, k * 6 - len(v))).reshape(-1, 6)
    return "%d." % len(b) + "".join(AL[i] for i in (v * (1 << np.arange(6))).sum(axis=1))


def _init():
    """Surge's own empty patch (one saw), as text."""
    global _xml
    if _xml is None:
        p = os.path.join(core.WORK, "surge_init.state")
        if not os.path.exists(p):
            import dawdreamer as dd
            e = dd.RenderEngine(SR, 64)                          # has to stay alive as long as the plugin does
            q = e.make_plugin_processor("s", VST)
            q.save_state(p)
        raw = _dec(re.search(rb"<IComponent>(.*?)</IComponent>", open(p, "rb").read(), re.S).group(1).decode())
        _xml = raw[raw.find(b"<?xml"):raw.rfind(b"</patch>") + 8].decode("latin1")
    return _xml


def state(patch, mod=(), bpm=174.0):
    x = _init()
    routes = {}
    for m in mod:
        src, name, depth = m[:3]
        routes.setdefault(name, []).append('<modrouting source="%d" depth="%.6f" muted="0" source_index="0" source_scene="0" />' % (SOURCES[src], depth))
    seen = set()

    def put(m):
        n = m.group(1)
        seen.add(n)
        if n not in patch and n not in routes:
            return m.group(0)
        v = patch.get(n, float(m.group(3)))
        if isinstance(v, str):
            v = OSC[v] if "_osc" in n else FILT[v]
        rest = m.group(4)
        for e in ("extend_range", "deactivated", "temposync", "deform_type", "absolute"):
            if n + ":" + e in patch:
                rest = re.sub(r'\s%s="[^"]*"' % e, "", rest) + ' %s="%s"' % (e, patch[n + ":" + e])
                seen.add(n + ":" + e)
        body = "".join(routes.get(n, []))
        val = "%d" % v if m.group(2) == "0" else "%.10f" % v
        head = '<%s type="%s" value="%s"%s' % (n, m.group(2), val, rest.rstrip(" /"))
        return head + (">" + body + "</%s>" % n if body else " />")
    a, b = x.find("<parameters>"), x.find("</parameters>")
    p = re.sub(r'<([A-Za-z0-9_]+) type="(\d)" value="([^"]*)"([^>]*?)/>', put, x[a:b])
    miss = (set(patch) | set(routes)) - seen
    if miss:
        raise KeyError("Surge has no parameter " + ", ".join(sorted(miss)))
    x = x[:a] + p + x[b:]
    x = re.sub(r'(<tempoOnSave v=")[^"]*', r"\g<1>%.6f" % bpm, x)
    raw = x.encode("latin1")
    raw = b"sub3" + len(raw).to_bytes(4, "little") + b"\0" * 24 + raw
    doc = '<?xml version="1.0" encoding="UTF-8"?> <VST3PluginState><IComponent>%s</IComponent></VST3PluginState>' % _enc(raw)
    d = doc.encode() + b"\0"
    return b"VC2!" + (len(d) - 1).to_bytes(4, "little") + d


_hosts = {}


def _host(fs, block):
    """One engine and one Surge per sample rate, kept alive: starting the plugin takes seconds, a new patch does not."""
    if (fs, block) not in _hosts:
        import dawdreamer as dd
        e = dd.RenderEngine(fs, block)
        p = e.make_plugin_processor("s", VST)
        e.load_graph([(p, [])])
        _hosts[(fs, block)] = (e, p, {p.get_parameter_name(i): i for i in range(780)})
    return _hosts[(fs, block)]


def _load(e, p, data):
    """Surge takes a patch over in its next audio block, and DawDreamer then writes the old values back. So: load, run, load."""
    f = os.path.join(core.WORK, "patch_%d.state" % os.getpid())
    with open(f, "wb") as h:
        h.write(data)
    p.clear_midi()
    p.load_state(f)
    e.render(0.03)
    p.load_state(f)
    e.render(0.03)
    os.remove(f)


def play(patch, notes, sec, mod=(), auto=None, bpm=174.0, block=64, os_=1):
    """notes: [(midi note, velocity 1..127, start s, length s)]. auto: {host parameter name: curve 0..1, any length, stretched over sec}.
    Returns stereo at 44.1 kHz. os_: renders at a multiple of the rate, for harsh patches."""
    auto = auto or {}

    def make():
        fs = SR * os_
        e, p, names = _host(fs, block)
        e.set_bpm(bpm)
        _load(e, p, state(patch, mod, bpm))
        n = int(sec * fs)
        for k, c in auto.items():
            c = np.asarray(c, dtype=np.float64)
            p.set_automation(names[k], np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(c)), c).astype(np.float32))
        for m, v, t, d in sorted(notes, key=lambda q: q[2]):
            p.add_midi_note(int(m), int(v), float(t), float(d))
        e.render(sec)
        y = e.get_audio().T.astype(np.float64)
        return core.down(y, os_)
    a = tuple((k, core.tag(np.asarray(v, dtype=np.float32))) for k, v in sorted(auto.items()))
    return keep("surge", (3, sorted((k, v) for k, v in patch.items()), tuple(mod), [tuple(round(float(q), 6) for q in n) for n in notes], round(sec, 6), a, bpm, block, os_), make).astype(np.float64)


def text(patch, names):
    """What Surge itself shows for these host parameters, to check that a patch means what it should mean."""
    e, p, ix = _host(SR, 64)
    _load(e, p, state(patch))
    return {n: p.get_parameter_text(ix[n]) for n in names}


def value(patch, name):
    e, p, ix = _host(SR, 64)
    _load(e, p, state(patch))
    return p.get_parameter(ix[name])
