"""Shared pieces of the use-case measurements.

Every case answers one question that people in that field really ask, with BloodGraph and
with the tools they use today, from the same file on disk. Results go to
bench/results/usecases.jsonl, and the website is drawn from that file.
"""
import json, os, pathlib, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
BG = os.environ.get("BG", str(ROOT / "bloodgraph"))
OUT = ROOT / "bench" / "results" / "usecases.jsonl"
DATA = pathlib.Path(os.path.expanduser(os.environ.get("UCDATA", "~/.cache/bgbench/uc")))
WORK = pathlib.Path(os.environ.get("UCWORK", "/tmp/ucwork"))
WORK.mkdir(parents=True, exist_ok=True)
CASE = None


def start(case):
    global CASE
    CASE = case
    keep = [l for l in OUT.read_text().splitlines() if l.strip() and json.loads(l)["case"] != case] if OUT.exists() else []
    OUT.write_text("".join(l + "\n" for l in keep))


def write(**row):
    with open(OUT, "a") as f:
        f.write(json.dumps({"case": CASE, **row}) + "\n")
    print(json.dumps({k: v for k, v in row.items() if k != "rows"})[:200], flush=True)


def fact(key, value, note=""):
    write(kind="fact", key=key, value=value, note=note)


def answer(task, columns, rows, note=""):
    write(kind="answer", task=task, columns=columns, rows=rows, note=note)


def check(what, agrees, detail=""):
    write(kind="check", what=what, agrees=bool(agrees), detail=detail)


def time_it(task, tool, fn, reps=3, note="", limit=None):
    """Run fn reps times, keep the fastest. Records seconds, or why it could not run."""
    best, value = None, None
    for _ in range(reps):
        t = time.perf_counter()
        try:
            value = fn()
        except TimeoutError as e:
            write(kind="time", task=task, tool=tool, seconds=None, status="timeout", note=str(e) or note)
            return None, None
        except MemoryError:
            write(kind="time", task=task, tool=tool, seconds=None, status="memory", note=note)
            return None, None
        took = time.perf_counter() - t
        best = took if best is None else min(best, took)
        if limit and best > limit:
            break
    write(kind="time", task=task, tool=tool, seconds=best, status="ok", reps=reps, note=note)
    return best, value


def bg(*args, text=True):
    """One bloodgraph command. Returns its output."""
    p = subprocess.run([BG, *map(str, args)], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf-8", "replace").strip() or f"exit {p.returncode}")
    return p.stdout.decode("utf-8", "replace") if text else p.stdout


def bg_json(*args):
    out = bg(*args, "--format", "json")
    return json.loads(out) if out.strip() else []
