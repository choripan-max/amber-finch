import contextlib, io, os, shutil, sys, tarfile, tempfile, traceback
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
k = os.environ.get("KEY", "").strip()
if not k: sys.exit("KEY is not set")
box = AESGCM(bytes.fromhex(k))
def unpack(p, d):
    b = open(p, "rb").read()
    with tarfile.open(fileobj=io.BytesIO(box.decrypt(b[:12], b[12:], None))) as t: t.extractall(d, filter="data")
d = tempfile.mkdtemp(); src = os.path.join(d, "src"); os.mkdir(src)
unpack("core.bin", d)
if os.path.exists("state.bin"): unpack("state.bin", src)
sys.path.insert(0, d)
log = io.StringIO(); ok = True
with contextlib.redirect_stdout(log):
    try:
        import build
        build.run(src, "new")
    except BaseException:
        ok = False; traceback.print_exc(file=log)
text = log.getvalue()
print("kept older:", text.count("OLD "), "| finished:", ok)
if not ok: sys.exit("Nothing was saved, the earlier results stay")
open(os.path.join(src, "log.txt"), "w").write(text)
shutil.rmtree("out", ignore_errors=True); shutil.move("new", "out")
m = io.BytesIO()
with tarfile.open(fileobj=m, mode="w:gz") as t:
    for f in sorted(os.listdir(src)): t.add(os.path.join(src, f), f)
iv = os.urandom(12)
open("out/state.bin", "wb").write(iv + box.encrypt(iv, m.getvalue(), None))
