"""Read batches with Claude Code on the signed-in plan. usage: run.py BATCH_DIR ANSWER_DIR --model MODEL [--conds A,T,F] [--workers 3] [--max-batches N]
A folder made by review.py build is reviewed instead of read; nothing else changes.

- Never uses a paid API key: the key variables are removed from every child process.
- Resumes: a batch whose answer file passes check.py is skipped, so a stop at any point loses at most the batches in flight.
- A usage limit stops the run cleanly (exit 75). Start the same command again later. It never waits in a loop.
- Each answer is written whole or not at all, then logged with its model, tokens and time in RUNLOG.jsonl.
"""
import argparse, concurrent.futures as cf, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
import check, common, review

ap = argparse.ArgumentParser()
ap.add_argument("batches"); ap.add_argument("answers"); ap.add_argument("--model", required=True)
ap.add_argument("--workers", type=int, default=3); ap.add_argument("--max-batches", type=int, default=10**9)
ap.add_argument("--conds", default="")
ap.add_argument("--timeout", type=int, default=900)
a = ap.parse_args()
bdir, adir = Path(a.batches), Path(a.answers); adir.mkdir(parents=True, exist_ok=True)
exe = shutil.which("claude") or sys.exit("claude is not on PATH")
REVIEW = (bdir / "REVIEWER.md").exists()
if REVIEW:
    system = (bdir / "REVIEWER.md").read_text(encoding="utf-8"); good = system == review.instrument()
    errors = lambda md, lines, key: review.check_batch(lines, key)[1]
else:
    system = (bdir / "INSTRUMENT.md").read_text(encoding="utf-8"); good = common.sha(system) == common.rules_sha()
    system += "\n" + (common.HERE / "ANSWER-FORMAT.md").read_text(encoding="utf-8")
    errors = lambda md, lines, key: check.check_batch(md, lines, key)[1]
if not good: sys.exit("The batches were built with other rules. Rebuild them.")
pin = adir / "INSTRUMENT.json"; me = {"rules_sha256": common.rules_sha(), "model": a.model} | ({"task": "review", "review_sha256": common.sha(system)} if REVIEW else {})
if pin.exists() and json.loads(pin.read_text()) != me: sys.exit(f"{pin} was started with another model or other rules. Use a new answer folder.")
pin.write_text(json.dumps(me))
env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX")}
stop, lock = threading.Event(), threading.Lock()
LIMIT = re.compile(r"usage limit|limit reached|hit your .*limit|rate.?limit|out of (extra )?usage", re.I)


def todo():
    for kf in sorted(bdir.glob("KEY-*.json")):
        if a.conds and kf.stem[4:] not in a.conds.split(","): continue
        for bid, key in json.loads(kf.read_text(encoding="utf-8")).items():
            f = adir / f"{bid}.jsonl"; md = (bdir / f"{bid}.md").read_text(encoding="utf-8")
            if f.exists() and not errors(md, f.read_text(encoding="utf-8").splitlines(), key): continue
            yield bid, key, md


def read(job):
    bid, key, md = job
    for attempt in range(3):
        if stop.is_set(): return bid, "stopped"
        t = time.time()
        with tempfile.TemporaryDirectory() as cwd:   # an empty folder: no project files, hooks or memory reach the reader
            try: p = subprocess.run([exe, "-p", "--model", a.model, "--tools", "", "--strict-mcp-config", "--setting-sources", "",
                                "--no-session-persistence", "--output-format", "json", "--system-prompt-file", str((bdir / "SYSTEM.md").resolve())],
                               input=md, capture_output=True, text=True, encoding="utf-8", cwd=cwd, env=env, timeout=a.timeout)
            except subprocess.TimeoutExpired: continue
        try: r = json.loads(p.stdout)
        except ValueError: r = {"is_error": True, "result": (p.stdout + p.stderr)[-400:]}
        text = r.get("result") or ""
        if r.get("is_error"):
            if LIMIT.search(text): stop.set(); return bid, "limit: " + text[:160]
            if "sign" in text.lower() or "auth" in text.lower(): stop.set(); return bid, "sign-in: " + text[:160]
            continue
        errs = errors(md, text.splitlines(), key)
        with lock, open(adir / "RUNLOG.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"batch": bid, "attempt": attempt, "ok": not errs, "errors": errs[:5], "seconds": round(time.time() - t, 1),
                                "usage": r.get("usage"), "models": list((r.get("modelUsage") or {}).keys()), "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
        if not errs:
            tmp = adir / f"{bid}.tmp"; tmp.write_text(text.strip() + "\n", encoding="utf-8"); tmp.replace(adir / f"{bid}.jsonl")
            return bid, "ok"
    return bid, "refused after 3 tries"


(bdir / "SYSTEM.md").write_text(system, encoding="utf-8")
jobs = list(todo())[:a.max_batches]; done = {}
print(f"{len(jobs)} batches to read with {a.model}", flush=True)
with cf.ThreadPoolExecutor(a.workers) as ex:
    for i, (bid, res) in enumerate((f.result() for f in cf.as_completed([ex.submit(read, j) for j in jobs])), 1):
        done[res.split(":")[0]] = done.get(res.split(":")[0], 0) + 1
        if res != "ok" or i % 25 == 0: print(i, bid, res, flush=True)
print(json.dumps(done)); sys.exit(75 if stop.is_set() else 0 if set(done) <= {"ok"} else 1)
