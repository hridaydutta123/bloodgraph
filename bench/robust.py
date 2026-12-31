#!/usr/bin/env python3
"""Bad input must end in a message, never in a crash or a silent wrong answer.

1. Wrong commands, options, values and files: exit status and a message that names the problem.
2. Damaged .bgraph files: refused, whatever byte is wrong.
3. Damaged GraphML, Pajek, DOT, JSON and edge lists: a result or a message, no crash.
4. Every `$ bloodgraph ...` line in the docs runs.

usage: robust.py [--damage N] [--seed S]
"""
import argparse, concurrent.futures as cf, os, pathlib, random, re, resource, shlex, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BG = os.environ.get("BG", str(ROOT / "bloodgraph"))
JOBS = min(8, os.cpu_count() or 1)
problems = []


def limit():
    resource.setrlimit(resource.RLIMIT_AS, (8 << 30, 8 << 30))  # a runaway command must not take the PC with it


def run(cwd, *args, timeout=60):
    p = subprocess.run([BG, *map(str, args)], cwd=cwd, capture_output=True, timeout=timeout, preexec_fn=limit)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def crashed(code, err):
    return code not in (0, 1, 2) or "blood trap" in err or "internal" in err


def messages(d):
    k = "k.bgraph"
    (d / "empty").write_text("")
    (d / "note.txt").write_text("hello world\n")
    (d / "one.csv").write_text("a,b\nc\n")
    (d / "weight.csv").write_text("a,b,1\nb,c,x\n")
    (d / "nan.csv").write_text("a,b,1\nb,c,nan\n")
    (d / "types.csv").write_text("a,b,friend\nb,c,colleague\n")
    (d / "bad.toml").write_text('graph = "k.bgraph"\nalgorthms = ["kcore"]\n')
    (d / "bad2.toml").write_text('graph = "k.bgraph"\nthreads = many\nalgorithms = ["kcore"]\n')
    (d / "bad3.toml").write_text('graph = "k.bgraph"\nalgorithms = ["kcoer"]\n')
    (d / "good.toml").write_text('graph = "k.bgraph" # the club\ntop = 1\nthreads = 2\nalgorithms = ["kcore", "pagerank"]\n')
    (d / "minus.csv").write_text("a,b,1\nb,c,-2\n")
    run(d, "import", "minus.csv", "-o", "minus.bgraph")
    cases = [
        (2, "Did you mean 'pagerank'", "pagernk", k),
        (2, "Did you mean '--top'", "pagerank", k, "--tpo", 3),
        (2, "no option --timeout", "pagerank", k, "--timeout", 3),
        (2, "'abc'", "pagerank", k, "--top", "abc"),
        (2, "'-1'", "pagerank", k, "--top", "-1"),
        (2, "at least 1", "pagerank", k, "--threads", 0),
        (2, "'xml'", "pagerank", k, "--format", "xml"),
        (2, "needs a value", "pagerank", k, "--top"),
        (2, "needs a file", "pagerank"),
        (2, "> file", "pagerank", k, "-o", "x.csv"),
        (2, "'zzz'", "pagerank", k, "zzz"),
        (2, "no vertex 999", "bfs", k, "--from", 999),
        (2, "--from", "bfs", k),
        (2, "'zzz'", "communities", k, "--algorithm", "zzz"),
        (2, "'zzz'", "robustness", k, "--strategy", "zzz"),
        (2, "'zzz'", "generate", "--model", "zzz", "--nodes", 9, "-o", "x"),
        (2, "0 to 1", "generate", "--model", "erdos-renyi", "--nodes", 9, "--prob", 7, "-o", "x"),
        (2, "limit", "generate", "--model", "complete", "--nodes", 9999999, "-o", "x"),
        (1, "nope: No such file", "pagerank", "nope"),
        (1, "directory", "pagerank", "."),
        (1, "No such file", "import", "k.csv", "-o", "none/x"),
        (1, "damaged", "info", "empty"),
        (1, "not a .bgraph", "pagerank", "note.txt"),
        (1, "line 2", "import", "one.csv", "-o", "x"),
        (1, "line 2: the weight 'x'", "import", "weight.csv", "-o", "x"),
        (1, "line 2: the weight 'nan'", "import", "nan.csv", "-o", "x"),
        (0, "not a number and is ignored", "import", "types.csv", "-o", "x"),
        (1, "line 1: the weight 'friend'", "import", "types.csv", "--weights", "-o", "x"),
        (1, "zero or more", "dijkstra", "minus.bgraph", "--from", "a"),
        (2, "line 2: unknown setting 'algorthms'", "run", "bad.toml"),
        (2, "'many'", "run", "bad2.toml"),
        (2, "Did you mean 'kcore'", "run", "bad3.toml"),
        (0, "pipeline complete", "run", "good.toml"),
    ]
    for code, text, *args in cases:
        got, _, err = run(d, *args)
        if got != code or text not in err:
            problems.append(f"{' '.join(map(str, args))}: exit {got}, expected {code} with \"{text}\": {err.strip()[:150]}")
    return len(cases)


def damaged_stores(d, count, rng):
    """A changed byte anywhere is noticed."""
    jobs = []
    files = [(d / f).read_bytes() for f in ("k.bgraph", "w.bgraph", "d.bgraph")]
    for i in range(count):
        good = files[i % len(files)]
        b = bytearray(good)
        kind = i % 4
        if kind == 0:
            b = b[:rng.randrange(len(b))]
        elif kind == 1:
            b += bytes(rng.randrange(1, 9))
        else:
            for _ in range(rng.choice([1, 1, 2, 8])):
                at = rng.randrange(len(b) if kind == 2 else 40)
                b[at] = (b[at] + rng.randrange(1, 256)) % 256
        if bytes(b) != good:
            jobs.append((i, bytes(b)))

    def one(job):
        i, data = job
        f = d / f"damaged{i}"
        f.write_bytes(data)
        code, _, err = run(d, ("pagerank", "kcore", "triangles")[i % 3], f.name, "--threads", 1 + i % 3)
        f.unlink()
        return f"damaged store {i}: exit {code} {err.strip()[:100]}" if code != 1 or crashed(code, err) else None

    with cf.ThreadPoolExecutor(JOBS) as pool:
        problems.extend(filter(None, pool.map(one, jobs)))
    return len(jobs)


def damaged_text(d, count, rng):
    """The readers survive files that are cut off or have wrong characters."""
    kinds = ["csv", "graphml", "net", "dot", "json"]
    for x in kinds:
        run(d, "export", "w.bgraph", "-o", f"t.{x}")
    good = {x: (d / f"t.{x}").read_bytes() for x in kinds}
    marks = b"<>[]{}\",;:=-*0179 \n\x00\xff/&"
    jobs = []
    for i in range(count):
        x = kinds[i % len(kinds)]
        b = bytearray(good[x])
        if i % 3 == 0:
            b = b[:rng.randrange(len(b))]
        for _ in range(rng.choice([0, 1, 2, 10]) if i % 3 == 0 else rng.choice([1, 2, 10])):
            if b:
                at = rng.randrange(len(b))
                if rng.random() < 0.5:
                    b[at] = rng.choice(marks)
                else:
                    del b[at:at + rng.randrange(1, 12)]
        jobs.append((i, x, bytes(b)))

    def one(job):
        i, x, data = job
        f, out = d / f"text{i}.{x}", d / f"text{i}.bgraph"
        f.write_bytes(data)
        try:
            code, _, err = run(d, "import", f.name, "-o", out.name, timeout=20)
        except subprocess.TimeoutExpired:
            code, err = -1, "did not finish"
        if crashed(code, err) or code == 2 or code and not err.strip():
            shutil.copy(f, tempfile.gettempdir())
            return f"damaged {x} {i}: exit {code} {err.strip()[:140]} (copy in {tempfile.gettempdir()}/{f.name})"
        if code == 0:
            code, _, err = run(d, "info", out.name)
            if code:
                return f"damaged {x} {i} was imported as a file that does not open: {err.strip()[:100]}"
        f.unlink()
        out.unlink(missing_ok=True)

    with cf.ThreadPoolExecutor(JOBS) as pool:
        problems.extend(filter(None, pool.map(one, jobs)))
    return len(jobs)


def documented():
    """Runs the command lines of the docs, page by page, with stand-ins for the reader's files."""
    pages = [ROOT / "README.md", ROOT / "python/README.md", *sorted((ROOT / "docs").rglob("*.md"))]

    def page(path):
        found, count = [], 0
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t)
            text = path.read_text()
            for name in re.findall(r'^graph = "([^"]+)"', text, re.M):
                shutil.copy(STORE / "k.bgraph", d / name)
            for block in re.findall(r"^ *```toml\n(.*?)```", text, re.M | re.S):
                block = re.sub(r"^ +", "", block, flags=re.M)
                name = re.match(r"# (\S+\.toml)", block)
                (d / (name[1] if name else "pipeline.toml")).write_text(block)
            blocks = re.findall(r"^ *```(?:console|sh|bash)\n(.*?)```", text, re.M | re.S)
            # the flags a page uses decide which stand-in file suits it
            page_words = {w for b in blocks for w in b.split()}
            for block in blocks:
                for line in block.replace("\\\n", " ").splitlines():
                    line = re.sub(r"^\s*(\$ )?(\./)?", "", line)
                    if not line.startswith("bloodgraph "):
                        continue
                    if re.search(r"[<>]\w|\.\.\.|\[", line):
                        continue  # a pattern to fill in, not a command
                    if line.rstrip().endswith(NEEDS_OWN_DATA):
                        continue  # real command, but its vertices live in the reader's own network
                    words = shlex.split(re.split(r"\s[|>]\s?|\s#\s|&&", line)[0], comments=True)[1:]
                    outs = {i + 1 for i, w in enumerate(words) if w in ("-o", "--output")}
                    for i, w in enumerate(words):
                        if i and i not in outs and "." in w and not w.startswith("-") and not (d / w).exists():
                            stand_in(d / w, words, page_words)
                    code, _, err = run(d, *words)
                    count += 1
                    if code:
                        found.append(f"{path.relative_to(ROOT)}: {line.strip()}: exit {code} {err.strip()[:140]}")
        return found, count

    for script in sorted((ROOT / "examples").glob("*.sh")):
        p = subprocess.run(["sh", str(script)], env={**os.environ, "BG": BG}, capture_output=True, text=True)
        if p.returncode:
            problems.append(f"{script.name}: exit {p.returncode} {p.stderr.strip()[-140:]}")
    with cf.ThreadPoolExecutor(JOBS) as pool:
        done = list(pool.map(page, pages))
    for found, _ in done:
        problems.extend(found)
    return sum(c for _, c in done)


def asked_for(words):
    """The vertices a documented command names, so a stand-in can contain them."""
    want = []
    for i, w in enumerate(words[:-1]):
        if w in ("--from", "--to"):
            v = words[i + 1]
            if "/" not in v and not v.endswith((".csv", ".bgraph", ".txt")):
                want += [x for x in v.split(",") if x]
    return want


def named_graph(path, words, want, directed):
    """A small graph that really holds the vertices the page talks about."""
    ring = list(dict.fromkeys(want)) + ["spare1", "spare2"]
    text = "".join(f"{a},{b},{1 + i % 5}\n" for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])))
    source = path.with_suffix(".stand-in.csv")
    source.write_text(text)
    simple = "--simple" in words
    code, _, err = run(path.parent, "import", source.name, "-o", path.name, "--compact",
                       *(["--directed"] if directed else []), *(["--unweighted"] if simple else ["--weights"]),
                       *(["--simple"] if simple else []))
    assert code == 0, err


NEEDS_OWN_DATA = "needs the page's own data"


def stand_in(path, words, page_words=frozenset()):
    kind = path.suffix
    path.parent.mkdir(parents=True, exist_ok=True)
    if kind == ".bgraph":
        directed = bool({"strongly-connected", "triad-census", "has-cycle"} & set(words)) or path.stem.startswith(("d", "web"))
        two = "bipartite" in " ".join(words)
        want = asked_for(words)
        # karate is numbered 0..33; anything else named needs a graph of its own
        if want and not all(v.isdecimal() and int(v) < 34 for v in want):
            named_graph(path, words, want, directed)
            return
        shutil.copy(STORE / ("two.bgraph" if two else "d.bgraph" if directed else "k.bgraph"), path)
    elif kind in (".graphml", ".xml", ".net", ".paj", ".dot", ".gv", ".json"):
        real = {".xml": ".graphml", ".paj": ".net", ".gv": ".dot"}.get(kind, kind)
        run(STORE, "export", "w.bgraph", "-o", f"s{real}")
        shutil.copy(STORE / f"s{real}", path)
    elif kind == ".csv" and "--simple" in page_words and "--unweighted" not in page_words:
        shutil.copy(STORE / "k.csv", path)   # --simple cannot merge weighted links
    else:
        shutil.copy(STORE / "w.csv", path)


def main():
    global STORE
    a = argparse.ArgumentParser()
    a.add_argument("--damage", type=int, default=1500)
    a.add_argument("--seed", type=int, default=1)
    o = a.parse_args()
    rng = random.Random(o.seed)
    with tempfile.TemporaryDirectory() as t:
        STORE = d = pathlib.Path(t)
        shutil.copy(ROOT / "bench/fixtures/karate.csv", d / "k.csv")
        links = [l.split(",")[:2] for l in (d / "k.csv").read_text().split() if l[0].isdigit()]
        (d / "w.csv").write_text("".join(f"{x},{y},{1 + (i % 5) / 2}\n" for i, (x, y) in enumerate(links)))
        (d / "two.csv").write_text("".join(f"a{x},b{y}\n" for x, y in links))
        for name, src, *flags in (("k", "k"), ("w", "w", "--weights"), ("d", "k", "--directed"), ("two", "two")):
            code, _, err = run(d, "import", f"{src}.csv", "-o", f"{name}.bgraph", *flags)
            assert code == 0, err
        report = [f"{messages(d)} messages", f"{damaged_stores(d, o.damage, rng)} damaged network files",
                  f"{damaged_text(d, o.damage, rng)} damaged text files", f"{documented()} documented commands"]
    for p in problems[:40]:
        print("PROBLEM", p)
    print(f"{', '.join(report)}: {len(problems)} problems")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
