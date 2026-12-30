#!/usr/bin/env python3
"""Hard conditions: a full disk, too little memory, Ctrl-C while a file is being saved. Each must end with a message,
leave the old file as it was, and leave nothing half-written.  Linux.

usage: hard.py [--rounds N]
"""
import argparse, os, pathlib, resource, signal, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BG = os.environ.get("BG", str(ROOT / "bloodgraph"))
problems = []


def start(args, cwd, memory=0, file_size=0):
    def limits():
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        if memory:
            resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
        if file_size:
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)  # so that the write fails, as on a full disk
            resource.setrlimit(resource.RLIMIT_FSIZE, (file_size, file_size))
    return subprocess.Popen([BG, *map(str, args)], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, preexec_fn=limits)


def finish(p):
    out, err = p.communicate(timeout=120)
    return p.returncode, err.decode("utf-8", "replace")


def check(what, ok, seen):
    if not ok:
        problems.append(f"{what}: {seen}")


def files(d):
    return sorted(x.name for x in d.iterdir())


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--rounds", type=int, default=6)
    rounds = a.parse_args().rounds
    count = interrupted = 0
    with tempfile.TemporaryDirectory() as tmp:
        top = pathlib.Path(tmp)
        big, text = top / "big.bgraph", top / "big.csv"
        for args in (["generate", "--nodes", 600000, "--m", 10, "-o", big], ["export", big, "-o", text]):
            code, err = finish(start(args, top))
            check(args[0], code == 0, err)
        few = top / "few.csv"
        with open(text) as f, open(few, "w") as g:
            g.writelines(line for _, line in zip(range(300000), f))
        code, err = finish(start(["import", few, "-o", "few.bgraph"], top))
        check("import", code == 0, err)

        # a full disk
        for args in (["import", text, "-o"], ["filter", big, "--min-degree", 1, "-o"], ["export", big, "-o"]):
            for old in (False, True):
                d = pathlib.Path(tempfile.mkdtemp(dir=top))
                name = "out.csv" if args[0] == "export" else "out.bgraph"
                if old:
                    (d / name).write_bytes(b"old")
                code, err = finish(start([*args, name], d, file_size=1 << 20))
                count += 1
                kept = files(d) == ([name] if old else []) and (not old or (d / name).read_bytes() == b"old")
                check(f"full disk, {args[0]}", code == 1 and name in err and "trap" not in err and kept, (code, err[:200], files(d)))

        # too little memory
        size = big.stat().st_size
        for args in (["info", big], ["pagerank", big, "--top", 1], ["generate", "--nodes", 10**9, "--m", 9, "-o", "x.bgraph"]):
            d = pathlib.Path(tempfile.mkdtemp(dir=top))
            code, err = finish(start(args, d, memory=size * 3 // 2))
            count += 1
            check(f"little memory, {args[0]}", code == 1 and "needs at least" in err and not files(d), (code, err[:200], files(d)))

        # Ctrl-C, or a request to stop, as soon as the new file is seen
        for threads in (1, 2, 8, 28):
            for sig in (signal.SIGINT, signal.SIGTERM):
                for old in (False, True):
                    for _ in range(rounds):
                        d = pathlib.Path(tempfile.mkdtemp(dir=top))
                        if old:
                            (d / "out.bgraph").write_bytes(b"old")
                        p = start(["import", few, "--threads", threads, "-o", "out.bgraph"], d)
                        while p.poll() is None:
                            if any(n.startswith(".out") for n in os.listdir(d)):
                                p.send_signal(sig)
                                break
                        code, err = finish(p)
                        count += 1
                        what = f"{sig.name} with {threads} threads"
                        if code == 0:  # it was done before the signal came
                            check(what, files(d) == ["out.bgraph"] and (d / "out.bgraph").stat().st_size == (top / "few.bgraph").stat().st_size, files(d))
                        else:
                            interrupted += 1
                            kept = files(d) == (["out.bgraph"] if old else []) and (not old or (d / "out.bgraph").read_bytes() == b"old")
                            check(what, code == 128 + sig and "interrupted" in err and kept, (code, err[:200], files(d)))
        check("interrupts", interrupted > 0, "no run was interrupted, so nothing was tested")

        # what a killed run leaves is cleared by the next save, and nothing else is
        d = pathlib.Path(tempfile.mkdtemp(dir=top))
        for n in (".out.bgraph.bloodgraph-999999999", ".out.bgraph.bloodgraph-notes", ".other"):
            (d / n).write_text("")
        code, err = finish(start(["filter", big, "--min-degree", 1, "-o", "out.bgraph"], d))
        check("leftovers", code == 0 and files(d) == [".other", ".out.bgraph.bloodgraph-notes", "out.bgraph"], (code, err, files(d)))
    print(f"{count} hard conditions ({interrupted} interrupted saves), {len(problems)} problems")
    print("\n".join(problems[:20]))
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
