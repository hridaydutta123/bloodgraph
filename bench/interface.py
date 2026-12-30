#!/usr/bin/env python3
"""What programs that use bloodgraph rely on must not change by accident: commands and options, output columns, exit
statuses, Python functions, and the .bgraph files that earlier versions wrote.

interface.json holds what is promised. After adding something on purpose, run with --update and read the difference.

usage: interface.py [--update]
"""
import inspect, json, os, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
BG = os.environ.get("BG", str(ROOT / "bloodgraph"))
sys.path[:0] = [str(HERE), str(ROOT / "python" / "src")]
import scaling
PROMISED = HERE / "interface.json"


def run(cwd, *args):
    p = subprocess.run([BG, *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout


def options():
    source = (ROOT / "main.blood").read_text()
    table = source.split('const COMMANDS: str = "', 1)[1].split('"', 1)[0]
    out = {line.split()[0]: sorted(line.split()[1:]) for line in table.splitlines()}
    out["(every command)"] = sorted(source.split('const COMMON: str = "', 1)[1].split('"', 1)[0].split())
    return out


def columns(d):
    """The header of every table, and the names in tables of metrics."""
    fix = HERE / "fixtures"
    run(d, "import", fix / "karate.csv", "-o", "undirected.bgraph")
    run(d, "import", fix / "karate_weighted.csv", "--weights", "-o", "weighted.bgraph")
    run(d, "import", fix / "karate.csv", "--directed", "-o", "directed.bgraph")
    out = {}
    for name in sorted(options()):
        for o in scaling.CALLS.get(name, [""]) + (["--membership"] if "--membership" in options()[name] else []):
            if name in scaling.OTHER or name.startswith("(") or "-o " in o:
                continue
            for g in ("undirected", "weighted", "directed"):
                code, text = run(d, name, f"{g}.bgraph", *o.split(), "--format", "csv")
                lines = text.splitlines()
                if code == 0 and lines and name not in ("visualize", "report"):
                    out[f"{name} {o}".strip()] = [lines[0]] + ([x.split(",")[0] for x in lines[1:]]
                                                               if lines[0] == "metric,value" else [])
                    break
    return out


def exits(d):
    (d / "damaged.bgraph").write_bytes((d / "undirected.bgraph").read_bytes()[:60])
    calls = ["--version", "help", "info undirected.bgraph", "pagernk undirected.bgraph", "info", "info undirected.bgraph --zzz",
             "pagerank undirected.bgraph --top x", "info missing.bgraph", "info damaged.bgraph", "triad-census undirected.bgraph",
             "bfs undirected.bgraph --from nobody", "import missing.csv -o x.bgraph"]
    return {c: run(d, *c.split())[0] for c in calls}


def python():
    import bloodgraph
    out = {}
    for name in sorted(bloodgraph.__all__):
        x = getattr(bloodgraph, name)
        if inspect.isclass(x):
            out[name] = "class" if issubclass(x, Exception) else str(inspect.signature(x))
            if not issubclass(x, Exception):
                for k, f in sorted(vars(x).items()):
                    if not k.startswith("_"):
                        out[f"{name}.{k}"] = str(inspect.signature(f)) if callable(f) else type(f).__name__
        else:
            out[name] = str(inspect.signature(x)) if callable(x) else type(x).__name__
    return out


def formats(d):
    out = {}
    for f in sorted((HERE / "fixtures" / "formats").glob("*.bgraph")):
        code, edges = run(d, "edges", f, "--weighted", "--format", "csv")
        out[f.stem] = [code, *edges.splitlines()]
    return out


def main():
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        now = {"commands": options(), "columns": columns(d), "exit statuses": exits(d), "python": python(), "files": formats(d)}
    if sys.argv[1:] == ["--update"]:
        PROMISED.write_text(json.dumps(now, indent=1) + "\n")
        return 0
    promised, problems = json.loads(PROMISED.read_text()), []
    for part in now:
        for k in sorted(set(promised[part]) | set(now[part])):
            a, b = promised[part].get(k), now[part].get(k)
            if a != b:
                problems.append(f"{part}, {k}: " + ("is new, not promised yet" if a is None else "is gone" if b is None else f"was {a}, is {b}"))
    print(f"{sum(map(len, now.values()))} promises, {len(problems)} changed")
    print("\n".join(problems))
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
