"""kago first-run setup: fetch KataGo and its networks into engine/ if they are not there yet.

Standard library only. Run by start.bat before the server; does nothing when engine/ is already complete.

  engine/katago/   KataGo v1.18.1, OpenCL build for Windows (6 MB zip, works with a normal GPU driver)
  engine/models/   kata1-b18c384nbt network (98 MB) and the human-style network b18c384nbt-humanv0 (99 MB)

Every file is checked against its SHA-256 before it is used. A file already in downloads/ (same name) is used
instead of downloading it. Nothing is installed outside this folder.

Model licences: KataGo is MIT-licensed; the networks come from katagotraining.org and the KataGo releases, under
their own terms. kago downloads them from those sources and does not redistribute them.
"""
import hashlib
import os
import shutil
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(ROOT, "engine")
DOWNLOADS = os.path.join(ROOT, "downloads")

KATAGO = ("katago-v1.18.1-opencl-windows-x64.zip",
          "https://github.com/lightvector/KataGo/releases/download/v1.18.1/katago-v1.18.1-opencl-windows-x64.zip",
          "1710db1903ab921aa6837a9599c8474f8a59f057650217c5d9bc125ee393a9ff")
MAIN_NET = ("kata1-b18c384nbt-s9996604416-d4316597426.bin.gz",
            "https://media.katagotraining.org/uploaded/networks/models/kata1/kata1-b18c384nbt-s9996604416-d4316597426.bin.gz",
            "9d7a6afed8ff5b74894727e156f04f0cd36060a24824892008fbb6e0cba51f1d")
HUMAN_NET = ("b18c384nbt-humanv0.bin.gz",
             "https://github.com/lightvector/KataGo/releases/download/v1.15.0/b18c384nbt-humanv0.bin.gz",
             "637746e44f0efe00ad1245a50aa9bbf0716efe364c43965ead97bd6835d84ab5")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(item, folder):
    """Put a checked copy of the file in folder: copied from downloads/ if it is there, else downloaded."""
    name, url, digest = item
    os.makedirs(folder, exist_ok=True)
    path, local = os.path.join(folder, name), os.path.join(DOWNLOADS, name)
    if os.path.isfile(local) and sha256(local) == digest:
        print("  using downloads/%s" % name)
        if local != path:
            shutil.copyfile(local, path)
        return path
    print("  downloading %s" % url)
    part = path + ".part"
    req = urllib.request.Request(url, headers={"User-Agent": "kago-setup"})
    with urllib.request.urlopen(req, timeout=60) as r, open(part, "wb") as out:
        total, done = int(r.headers.get("Content-Length") or 0), 0
        while True:
            block = r.read(1 << 20)
            if not block:
                break
            out.write(block)
            done += len(block)
            if total:
                print("\r  %3d%%  %d of %d MB" % (done * 100 // total, done >> 20, total >> 20), end="", flush=True)
    print()
    if sha256(part) != digest:
        os.remove(part)
        sys.exit("  %s did not match its checksum (a broken or changed download). Run start.bat again to retry." % name)
    os.replace(part, path)
    return path


def nets(kind):
    folder = os.path.join(ENGINE, "models")
    if not os.path.isdir(folder):
        return []
    found = [f for f in os.listdir(folder) if f.endswith((".bin.gz", ".txt.gz"))]
    return [f for f in found if ("human" in f) == (kind == "human")]


def main():
    exe = os.path.join(ENGINE, "katago", "katago.exe" if os.name == "nt" else "katago")
    todo = []
    if not os.path.isfile(exe):
        todo.append("KataGo")
    if not nets("main"):
        todo.append("network")
    if not nets("human"):
        todo.append("human-style network")
    if not todo:
        return  # engine/ is complete: nothing to do
    if os.name != "nt" and not os.path.isfile(exe):
        sys.exit("Automatic setup supports Windows only. Put a KataGo build in engine/katago/ (see README.md).")
    print("First run: setting up %s in engine/ (about 200 MB, once)." % ", ".join(todo))
    os.makedirs(os.path.join(ENGINE, "models"), exist_ok=True)
    try:
        if not os.path.isfile(exe):
            print("KataGo:")
            with zipfile.ZipFile(fetch(KATAGO, DOWNLOADS)) as z:  # the 6 MB zip is kept in downloads/
                z.extractall(os.path.join(ENGINE, "katago"))
        for kind, item in (("main", MAIN_NET), ("human", HUMAN_NET)):
            if not nets(kind):
                print("Network (%s):" % item[0])
                fetch(item, os.path.join(ENGINE, "models"))
    except OSError as e:
        sys.exit("Setup failed: %s\nCheck the internet connection and run start.bat again." % e)
    print("Setup done. The first start also tunes KataGo for your GPU (a few minutes, once).")


if __name__ == "__main__":
    main()
