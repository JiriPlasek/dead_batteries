"""Fetches what the voice step needs: Kokoro-82M as ONNX (Apache 2.0) and Whisper small (MIT, only used to check the result).
python -I tools/audio/fetch_speech.py"""
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
W = "https://huggingface.co/Systran/faster-whisper-small/resolve/main/"
FILES = [("kokoro", K + "kokoro-v1.0.onnx", 325532387), ("kokoro", K + "voices-v1.0.bin", 28214398)] + [("whisper_small", W + n, 0) for n in ("config.json", "tokenizer.json", "vocabulary.txt", "model.bin")]


def main():
    for folder, url, size in FILES:
        d = os.path.join(ROOT, ".cache", "dl", folder)
        os.makedirs(d, exist_ok=True)
        to = os.path.join(d, url.rsplit("/", 1)[1])
        if os.path.exists(to) and (not size or os.path.getsize(to) == size):
            print("have", to)
            continue
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r, open(to + ".part", "wb") as f:
            want = int(r.headers.get("Content-Length") or 0)
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        got = os.path.getsize(to + ".part")
        if (size and got != size) or (want and got != want):
            sys.exit("%s: %d bytes, expected %d" % (url, got, size or want))
        os.replace(to + ".part", to)
        print("got", to, got, flush=True)


if __name__ == "__main__":
    main()
