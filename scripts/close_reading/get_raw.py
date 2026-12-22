"""Fetch the 72 month files this study is fixed to, and prove each one by its git hash. usage: get_raw.py RAW_DIR
Files already there with the right hash are kept, so it can be stopped and restarted."""
import hashlib, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REV = "699a42aa5f6890b8344a182481d40bc4fd4ba447"
raw = Path(sys.argv[1]); raw.mkdir(parents=True, exist_ok=True)
want = [l.split() for l in (Path(__file__).parent / "raw-files.txt").read_text().splitlines() if l.strip()]
git = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def one(job):
    h, name = job; p = raw / name
    if p.exists() and git(p.read_bytes()) == h: return True
    for _ in range(10):
        try: b = urllib.request.urlopen(f"https://raw.githubusercontent.com/dwillis/congress-press/{REV}/data/{name[:4]}/{name}", timeout=30).read()
        except OSError: continue
        if git(b) == h: t = p.with_suffix(".part"); t.write_bytes(b); t.replace(p); return True
    print("FAILED", name); return False


with ThreadPoolExecutor(6) as ex: ok = sum(ex.map(one, want))
print(f"{ok} of {len(want)} files verified"); sys.exit(ok != len(want))
