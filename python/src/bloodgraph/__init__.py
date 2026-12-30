"""Fast network analysis from Python.

    import bloodgraph as bg

    g = bg.Graph([("ann", "bob"), ("bob", "cat")])   # or bg.from_networkx(G)
    g.pagerank()                                     # {"bob": 0.486..., ...}

A graph lives in a .bgraph file. The first analysis starts the bundled engine, which
loads the file and stays ready for the next one, until the graph is closed or freed.
"""
import array, itertools, json, os, struct, subprocess, sys, tempfile, threading, weakref

__all__ = ["Graph", "from_networkx", "read", "BloodGraphError"]
_BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bin", "bloodgraph" + (".exe" if os.name == "nt" else ""))


class BloodGraphError(RuntimeError):
    """The engine refused or failed; the message says why."""


def _failed(message, code):
    text = message.decode("utf-8", "replace").strip()
    if text.startswith("bloodgraph: "):
        text = text[len("bloodgraph: "):]
    return BloodGraphError(text or f"exit code {code}")


def _call(*args):
    """Run the engine once, for work that does not need a loaded graph."""
    p = subprocess.run([_BIN, *map(str, args)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise _failed(p.stderr or p.stdout, p.returncode)


class _Engine:
    """`bloodgraph serve`: one process that holds a graph and answers commands on it.

    Requests go to its stdin and framed replies come back on its stdout; `serve` in
    main.blood describes both. Closing its stdin ends it, so it never outlives Python."""

    def __init__(self, path):
        self.pid = os.getpid()
        self.process = subprocess.Popen([_BIN, "serve", path, str(min(os.cpu_count() or 1, 8))],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            self._reply()
        except EOFError:
            message = self.process.stderr.read()
            code = self.process.wait()
            self.close()
            raise _failed(message, code) from None

    def _read(self, size):
        data = bytearray(size)
        view, at = memoryview(data), 0
        while at < size:
            got = self.process.stdout.readinto(view[at:])
            if not got:
                raise EOFError
            at += got
        return data

    def _reply(self):
        output, message = [], b""
        while True:
            kind, size = struct.unpack("<QQ", self._read(16))
            if kind == 3:
                return size, output, message
            if kind == 1:
                output.append(self._read(size))
            else:
                message += self._read(size)

    def ask(self, args):
        words = [str(a).encode("utf-8", "surrogateescape") for a in args]
        if any(b"\0" in w for w in words):
            raise BloodGraphError("a zero byte is not allowed here")
        body = b"".join(w + b"\0" for w in words)
        self.process.stdin.write(struct.pack("<Q", len(body)) + body)
        self.process.stdin.flush()
        return self._reply()

    def close(self):
        p = self.process
        if self.pid == os.getpid():  # after a fork the parent still uses it
            p.kill()
            p.wait()
        for f in (p.stdin, p.stdout, p.stderr):
            try:
                f.close()
            except OSError:
                pass


def _flags(flags):
    argv = []
    for k, v in flags.items():
        if v is not None and v is not False:
            argv += ["--" + k.rstrip("_").replace("_", "-")] + ([] if v is True else [str(v)])
    return argv


def _native(kind, data):
    a = array.array(kind)
    a.frombytes(data)
    if sys.byteorder == "big":
        a.byteswap()
    return a


def _little(kind, values):
    a = array.array(kind, values)
    if sys.byteorder == "big":
        a.byteswap()
    return a.tobytes()


class Graph:
    """A graph built from edges: pairs, or (a, b, weight) triples.

    Vertices may be any hashable objects, and results are keyed by them. Pass
    `nodes` to fix the order or to add vertices without edges. A repeated edge
    counts once; the last weight wins.
    """

    def __init__(self, edges=(), *, nodes=(), directed=False):
        ids = {}
        for v in nodes:
            ids.setdefault(v, len(ids))
        adj = [{} for _ in ids]
        weighted = False
        for e in edges:
            a, b = e[0], e[1]
            for v in (a, b):
                if v not in ids:
                    ids[v] = len(ids)
                    adj.append({})
            w = 1.0
            if len(e) > 2:
                w, weighted = float(e[2]), True
            adj[ids[a]][ids[b]] = w
            if not directed:
                adj[ids[b]][ids[a]] = w
        self._names = list(ids)
        self._own_file()
        offsets, rows = [0], [sorted(x) for x in adj]
        for r in rows:
            offsets.append(offsets[-1] + len(r))
        with open(self.path, "wb") as f:
            f.write(b"BGRAPH01" + len(ids).to_bytes(8, "little") + offsets[-1].to_bytes(8, "little"))
            f.write(bytes([int(directed) | (8 if weighted else 0)]) + bytes(7))
            f.write(_little("Q", offsets))
            f.write(_little("I", (w for r in rows for w in r)))
            if weighted:
                f.write(_little("d", (x[w] for x, r in zip(adj, rows) for w in r)))
        self._header()

    # ---- the engine

    def _engine_run(self, args):
        """One command on this graph, as bytes. The engine starts with the first one."""
        with self._lock:
            if self._engine is not None and (self._engine.pid != os.getpid() or self._engine.process.poll() is not None):
                self._stop()
            if self._engine is None:
                self._engine = _Engine(self.path)
                self._stop_engine = weakref.finalize(self, self._engine.close)
            try:
                code, output, message = self._engine.ask(args)
            except BaseException as e:  # half a reply may be left, for example after Ctrl-C
                if isinstance(e, (EOFError, OSError)):
                    process = self._engine.process
                    process.kill()
                    why = process.stderr.read().decode("utf-8", "replace").strip()[-500:]
                    self._stop()
                    raise BloodGraphError("the engine stopped; the graph may need more memory than is free"
                                          + (f" ({why})" if why else "")) from None
                self._stop()
                raise
        if code:
            raise _failed(message or b"".join(output), code)
        return output[0] if len(output) == 1 else b"".join(output)

    def _stop(self):
        if self._engine is not None:
            self._stop_engine()
            self._engine = None

    def close(self):
        """Free the memory the engine holds. The next analysis loads the graph again."""
        with self._lock:
            self._stop()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def __getstate__(self):
        raise TypeError("a bloodgraph.Graph cannot be pickled; save() it and read() it instead")

    def _own_file(self):
        folder = tempfile.TemporaryDirectory(prefix="bloodgraph-")
        self._cleanup = weakref.finalize(self, folder.cleanup)
        self.path = os.path.join(folder.name, "g.bgraph")

    def _header(self):
        with open(self.path, "rb") as f:
            h = f.read(32)
        if len(h) < 32 or h[:8] != b"BGRAPH01":
            raise BloodGraphError(f"not a .bgraph file: {self.path}")
        self._n = int.from_bytes(h[8:16], "little")
        self._arcs = int.from_bytes(h[16:24], "little")
        self.directed, self.weighted, self._has_names = bool(h[24] & 1), bool(h[24] & 12), bool(h[24] & 2)
        self._weight_text = bool(h[24] & 4)
        self._labels = self._index = None
        self._engine, self._lock = None, threading.Lock()

    def __len__(self):
        return self._n

    def __repr__(self):
        kind = ("directed" if self.directed else "undirected") + (", weighted" if self.weighted else "")
        return f"<bloodgraph.Graph: {self._n} vertices, {self._arcs} arcs, {kind}>"

    def save(self, path):
        """Write to .bgraph, .graphml, .net, .dot, .json or .csv, by extension.

        Vertices are written as their numbers 0..n-1, in order of first use."""
        if str(path).endswith(".bgraph"):
            with open(self.path, "rb") as a, open(path, "wb") as b:
                b.write(a.read())
        else:
            _call("export", self.path, "-o", path)

    # ---- running commands

    def run(self, command, *args, **flags):
        """Any bloodgraph command, as a list of rows.

        g.run("kcore", top=5, threads=8) is `bloodgraph kcore g --top 5 --threads 8`.
        Vertices in these rows are the engine's own ids."""
        out = self._engine_run([command, self.path, *args, *_flags(flags), "--format", "json"])
        return json.loads(out) if out.strip() else []

    def _name(self, v):
        if self._names is not None:
            return self._names[int(v)]
        return int(v) if isinstance(v, str) and v.isdecimal() else v

    def _id(self, v):
        if self._names is None:
            return v
        try:
            return self._names.index(v)
        except ValueError:
            raise KeyError(v) from None

    def _ids(self):
        """{vertex: its position}"""
        if self._index is None:
            self._index = {v: i for i, v in enumerate(self._all_names())}
        return self._index

    def _all_names(self):
        """Every vertex, in the engine's order. A file's own names are read once."""
        if self._names is None:
            if self._labels is None:
                self._labels = self._read_labels()
            return self._labels
        return self._names

    def _read_labels(self):
        if not self._has_names:
            return range(self._n)
        with open(self.path, "rb") as f:
            f.seek(32 + 8 * (self._n + 1) + 4 * self._arcs)
            if self._weight_text:  # up to 0.44
                f.seek(int.from_bytes(f.read(8), "little"), 1)
            elif self.weighted:
                f.seek(8 * self._arcs, 1)
            data = f.read()
        names, at, size = [], 8, int.from_bytes
        for _ in range(self._n):
            end = at + 8 + size(data[at:at + 8], "little")
            names.append(data[at + 8:end])
            at = end
        return [int(b) if b.isdigit() else b.decode("utf-8") for b in names]

    def _columns(self, command, **flags):
        """(vertices, column, ...) of a per-vertex command, as arrays."""
        names = self._all_names()
        if not self._n:
            return names, [], []
        data = memoryview(self._engine_run([command, self.path, *_flags(flags), "--format", "raw"]))
        rows, some = _native("Q", data[:16])
        size, at, columns = 8 * rows, 16, []
        if some:
            ids = _native("Q", data[16:16 + size])
            if rows < self._n:  # otherwise every vertex is there, in order
                names = ids.tolist() if isinstance(names, range) else list(map(names.__getitem__, ids))
            at += size
        while at < len(data):
            kind = "d" if data[at] else "Q"
            columns.append(_native(kind, data[at + 8:at + 8 + size]))
            at += 8 + size
        return (names, *columns)

    def _scores(self, command, **flags):
        names, values = self._columns(command, **flags)[:2]
        return dict(zip(names, values))

    def _value(self, command, key=None, **flags):
        rows = {r["metric"]: r["value"] for r in self.run(command, **flags)}
        return rows if key is None else rows[key]

    # ---- centrality: {vertex: score}

    def degree(self):
        """Number of neighbors (outgoing ones on directed graphs)."""
        return self._scores("degree")

    def in_degree(self):
        """Number of incoming arcs."""
        return self._scores("degree", in_=True)

    def degree_centrality(self):
        """Degree divided by the number of other vertices."""
        return self._scores("degree", centrality=True)

    def pagerank(self, *, personalization=None, weighted=False, threads=1, deterministic=False):
        """Importance by links. `personalization` ranks as seen from some vertices: a list of them,
        or {vertex: weight} as in NetworkX.

        With several threads the last digits vary from run to run, unless deterministic=True."""
        ask = dict(weighted=weighted, threads=threads, deterministic=deterministic)
        if personalization is None:
            return self._scores("pagerank", **ask)
        if not isinstance(personalization, dict):
            personalization = dict.fromkeys([personalization] if isinstance(personalization, (str, bytes)) else personalization, 1.0)
        if not personalization:
            raise ValueError("personalization needs at least one vertex")
        if len(personalization) * 4 > self._n:
            names = self._all_names()
            weights = array.array("d", map(personalization.get, names, itertools.repeat(0.0)))
            if sum(map(personalization.__contains__, names)) < len(personalization):
                raise KeyError(next(iter(personalization.keys() - set(names))))
        else:
            weights, ids = array.array("d", bytes(8 * self._n)), self._ids()
            for v, w in personalization.items():
                weights[ids[v]] = w
        with tempfile.TemporaryDirectory(prefix="bloodgraph-") as folder:
            path = os.path.join(folder, "shares")
            with open(path, "wb") as f:
                f.write(_little("d", weights))
            return self._scores("pagerank", from_shares=path, **ask)

    def betweenness(self, *, weighted=False, samples=None, threads=1, deterministic=False):
        """Unnormalized. Exact, or estimated from `samples` source vertices.

        deterministic=True makes even the last digits independent of `threads`."""
        if samples is None and weighted:
            samples = 0
        return self._scores("betweenness", weighted=weighted, samples=samples, exact=samples is None,
                            threads=threads, deterministic=deterministic)

    def closeness(self, *, weighted=False, threads=1):
        return self._scores("closeness-weighted") if weighted else self._scores("closeness", threads=threads)

    def harmonic(self, *, weighted=False, threads=1):
        return self._scores("harmonic", weighted=weighted, threads=threads)

    def eigenvector(self, *, threads=1):
        """Scaled so the highest score is 1."""
        return self._scores("eigenvector", threads=threads)

    def katz(self, *, threads=1):
        """Katz centrality with alpha = 0.85 / largest degree, highest score 1."""
        return self._scores("katz", threads=threads)

    def hits(self, *, threads=1):
        """(hubs, authorities)"""
        names, hubs, authorities = self._columns("hits", threads=threads)
        return dict(zip(names, hubs)), dict(zip(names, authorities))

    # ---- structure

    def core_numbers(self, *, threads=1):
        return self._scores("kcore", threads=threads)

    def truss_numbers(self, *, threads=1):
        """{(a, b): k} for every edge: the largest k for which it is in the k-truss, where every
        edge is part of at least k - 2 triangles."""
        names = self._all_names()
        data = memoryview(self._engine_run(["ktruss", self.path, "--threads", threads, "--format", "raw"]))
        size = 8 * _native("Q", data[:8])[0]
        a, b, k = (_native("Q", data[8 + i * size:8 + (i + 1) * size]) for i in range(3))
        return dict(zip(zip(map(names.__getitem__, a), map(names.__getitem__, b)), k))

    def k_truss(self, k, *, threads=1):
        """The k-truss as a new Graph: the largest part where every edge is in at least k - 2 triangles."""
        g = Graph.__new__(Graph)
        g._own_file()
        self._engine_run(["ktruss", self.path, "--k", k, "-o", g.path, "--threads", threads])
        g._names = None
        g._header()
        if self._names is not None:  # the engine wrote our numbers; give back the vertices they stand for
            g._names = [self._names[i] for i in g._read_labels()]
        return g

    def components(self, *, threads=1):
        """{"components": how many, "largest": size of the largest}"""
        return self._value("components", threads=threads)

    def component_sets(self, *, threads=1):
        """List of vertex sets, largest first. Directions are ignored."""
        return _groups(*self._columns("components", membership=True, threads=threads))

    def triangles(self, *, threads=1):
        return self._value("triangles", "triangles", threads=threads)

    def vertex_triangles(self, *, threads=1):
        """{vertex: triangles through it}"""
        return self._scores("triangles", per_vertex=True, threads=threads)

    def clustering(self, *, threads=1):
        """{vertex: local clustering coefficient}"""
        return self._scores("clustering", local=True, threads=threads)

    def average_clustering(self, *, threads=1):
        """Mean of the local clustering coefficients."""
        return self._value("clustering", "average_clustering", average=True, threads=threads)

    def reciprocity(self, *, threads=1):
        """Fraction of arcs whose reverse is also in the graph."""
        return self._value("reciprocity", "reciprocity", threads=threads)

    def transitivity(self, *, threads=1):
        """Global clustering coefficient."""
        return next(iter(self._value("clustering", threads=threads).values()))

    def density(self):
        return self._value("density", "density")

    def diameter(self):
        return self._value("diameter", "diameter", exact=True)

    def distances(self, source, *, threads=1):
        """{vertex: hops from source}, for every vertex it can reach."""
        return self._scores("bfs", from_=self._id(source), threads=threads)

    def reachable(self, source, *, threads=1):
        """Set of the vertices that can be reached from source, without source itself."""
        found = set(self._columns("bfs", from_=self._id(source), threads=threads)[0])
        found.discard(source)
        return found

    def shortest_path(self, source, target):
        """Vertices on a shortest path, or None if there is none."""
        r = self._value("shortest-path", from_=self._id(source), to=self._id(target))
        if "path" not in r:
            return None
        return [self._name(v) for v in str(r["path"]).split(" -> ")]

    # ---- communities

    def communities(self, algorithm="louvain", *, threads=1, deterministic=False):
        """List of vertex sets, largest first: louvain, greedy or label-prop.

        With several threads the sets vary slightly from run to run, unless deterministic=True."""
        return _groups(*self._columns("communities", algorithm=algorithm, membership=True, threads=threads, deterministic=deterministic))


    # ---- figures

    def plot(self, kind="network", save=None, *, title=None, width="medium", height=None, theme="light", **options):
        """A publication figure: network, ego, path, circle, arc, matrix, cores, two_sides, degrees,
        ranking, compare, profile, correlation, communities, mixing, robustness, distances or clustering.

        g.plot("network", "figure.pdf") writes the file, .pdf or .svg. Without a file name the
        figure is returned; Jupyter shows it. width: "column" (3.5 inches), "medium" (5), "page"
        (7.2) or a number of inches. theme: "light" or "dark". Options are those of the
        function of the same name in bloodgraph.figures."""
        from .figures import plot
        return plot(self, kind, save, title=title, width=width, height=height, theme=theme, **options)


def __getattr__(name):
    if name == "figures":  # loaded when first used
        import importlib
        return importlib.import_module(".figures", __name__)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _groups(names, label, *_):
    groups = {}
    for v, c in zip(names, label):
        if c in groups:
            groups[c].append(v)
        else:
            groups[c] = [v]
    return sorted(map(set, groups.values()), key=len, reverse=True)


def from_networkx(G, weight=None):
    """Convert a NetworkX graph. `weight` names the edge attribute to keep."""
    if G.is_multigraph():
        raise BloodGraphError("multigraphs are not supported; use nx.Graph(G) or nx.DiGraph(G)")
    edges = G.edges() if weight is None else G.edges(data=weight, default=1.0)
    return Graph(edges, nodes=G.nodes(), directed=G.is_directed())


def read(path, *, directed=False, weighted=False, compact=True, threads=1):
    """Open a .bgraph file, or import an edge list, GraphML, Pajek, DOT or JSON file.

    The graph has the vertices that appear in the file. For edge lists with
    numeric ids, compact=False also adds every unused number below the largest
    id as an isolated vertex; that loads faster."""
    path = os.path.abspath(os.fspath(path))
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    g = Graph.__new__(Graph)
    g._names = None
    if path.endswith(".bgraph"):
        g.path = path
    else:
        g._own_file()
        known = path.lower().endswith((".graphml", ".net", ".dot", ".gv", ".json"))
        _call("convert" if known else "import", path, "-o", g.path, *["--directed"] * directed, *["--weights"] * (weighted and not known),
              *["--compact"] * (compact and not known), *(["--threads", threads] if not known else []))
    g._header()
    return g


def _main():
    if os.name == "nt":
        sys.exit(subprocess.call([_BIN, *sys.argv[1:]]))
    os.execv(_BIN, ["bloodgraph", *sys.argv[1:]])
