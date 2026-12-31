"""Loads what the character tools read besides the MakeHuman packs (fetch_packs.sh) and the CMU takes (fetch_cmu.sh): MPFB itself, the
motion libraries of Quaternius and Jaehyun Cho, the bones of BodyParts3D and the street rat of Poly Haven. Licences:
docs/credits_characters.md. Only what is missing, into .cache/dl/, and checked against the files our characters were made from.
It is data and stays data: nothing of it is run here. Usage: python -I fetch_sources.py"""
import hashlib
import io
import pathlib
import urllib.request
import zipfile

DL = pathlib.Path(__file__).resolve().parents[3] / ".cache" / "dl"
UA = {"User-Agent": "asset-fetch-script/1.0"}
GIT = "https://raw.githubusercontent.com/"
UAL1 = GIT + "J-Ponzo/gltf-universal-animation-library/e24c23cf2a1323488a3faa226ea7ea21f644b73e/glTF/AnimationLibrary_Godot_Standard."
UAL2 = GIT + "IAFahim/humanoid-clips/da6b21774bf831ce5aa82e0fb5d18d675f2cf64a/com.humanoid.clips/Models/UAL2_Standard.fbx"
JK = GIT + "johnisking/free-3d-game-animations/91cb9c205d4790f8d184bb271bcd97d29b7a78ff/bvh/"
MPFB = "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad"
RAT = "https://dl.polyhaven.org/file/ph-assets/Models/"
BONES = "https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/"
FILES = {
    "mpfb/mpfb.zip": ("https://extensions.blender.org/download/sha256:%s/add-on-mpfb-v2.0.18.zip" % MPFB, MPFB),
    "ual1/glTF/AnimationLibrary_Godot_Standard.gltf": (UAL1 + "gltf", "0ff075c7ad6855c5c2c37a171592ee8f0d6ab2f58259e2be77a9b63dd8027765"),
    "ual1/glTF/AnimationLibrary_Godot_Standard.bin": (UAL1 + "bin", "6e65377d81558333c4093dbb144a48fd19019343d82b1a3a7992a98ec0e0543c"),
    "humanoid_clips/com.humanoid.clips/Models/UAL2_Standard.fbx": (UAL2, "d26d0e9f4a202d473194c056045143095a605a53ba1d823ef24055be4b86851d"),
    "jk_anims/bvh/kick.bvh": (JK + "kick.bvh", "d8e8ffff0862bb302bd4e6bbbb0a4c716b808c5b622590b63e03fa84270380e1"),
    "jk_anims/bvh/knockdown.bvh": (JK + "knockdown.bvh", "0af9fd1c145917a4c750d3889aa0efffc00ee8cbeb612d0d3a0ab2ef2f456ad2"),
    "ph_room/street_rat/street_rat.gltf": (RAT + "gltf/1k/street_rat/street_rat_1k.gltf", "66d822f0828838a5ffd1f82b846bdf90c962c73781bf8f1da22b487eef6950b2"),
    "ph_room/street_rat/street_rat.bin": (RAT + "gltf/8k/street_rat/street_rat.bin", "8b7a6b9bba805537b2009a5e3f7678558edc8a365fb8e5ee2af8dc7ed0bf9f56"),
    "ph_rat/street_rat_diff_2k.jpg": (RAT + "jpg/2k/street_rat/street_rat_diff_2k.jpg", "834646d350d4f8b4598cd800ae78b67ac6fa6cd08b7fa1b3257a8221e46b5e8c"),
    "ph_rat/street_rat_height_2k.png": (RAT + "png/2k/street_rat/street_rat_height_2k.png", "37b4ffebf765eb7a8043ff73045abb65a3b751bbe0ca8551c368b907e88ff7af"),
    "bodyparts3d/partof_BP3D_4.0_obj_99.zip": (BONES + "partof_BP3D_4.0_obj_99.zip", "1fba9424c85fafa28ccebf939fd4a6b36cce216f51ae5936f790b0419cccee11"),
}
TEETH = ["FJ%d" % i for i in range(1254, 1282)]


def get(url, part=None):
    head = dict(UA, Range="bytes=%d-%d" % part) if part else UA
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=120) as r:
        if part and r.status != 206:
            raise OSError("the server sends no parts of " + url)
        return r.read(), r.headers


def put(name, data):
    p = DL / name
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_name(p.name + ".part")
    t.write_bytes(data)
    t.replace(p)


class Far(io.RawIOBase):
    """A file on a server that is only read where it is looked at."""

    def __init__(self, url):
        self.url, self.at, self.blocks = url, 0, {}
        self.size = int(get(url, (0, 0))[1]["Content-Range"].split("/")[1])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, to, whence=0):
        self.at = to + (0, self.at, self.size)[whence]
        return self.at

    def read(self, n=-1):
        end, out, step = self.size if n < 0 else min(self.at + n, self.size), b"", 1 << 17
        while self.at < end:
            k = self.at // step
            if k not in self.blocks:
                self.blocks[k] = get(self.url, (k * step, min((k + 1) * step, self.size) - 1))[0]
            b = self.blocks[k][self.at - k * step:end - k * step]
            out += b
            self.at += len(b)
        return out


def teeth():
    """The archive with the teeth is large, and only these 28 are needed of it."""
    z = zipfile.ZipFile(Far(BONES + "isa_BP3D_4.0_obj_99.zip"))
    where = {n.rsplit("/", 1)[-1]: n for n in z.namelist()}
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as o:
        for t in TEETH:
            o.writestr(t + ".obj", z.read(where[t + ".obj"]))
    put("bodyparts3d/teeth.zip", b.getvalue())


if __name__ == "__main__":
    for name, (url, sha) in FILES.items():
        if (DL / name).exists():
            print("have   ", name)
            continue
        data = get(url)[0]
        put(name, data)
        same = hashlib.sha256(data).hexdigest() == sha
        print("loaded " if same else "CHANGED", name, "%.1f MB" % (len(data) / 1e6), "" if same else "(not the file we used: %s)" % url, flush=True)
    if (DL / "bodyparts3d/teeth.zip").exists():
        print("have    bodyparts3d/teeth.zip")
    else:
        teeth()
        print("loaded  bodyparts3d/teeth.zip")
