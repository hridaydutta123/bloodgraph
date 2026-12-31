"""Stream rows out of a MySQL dump: a quote-aware scanner, so titles with ),( are safe."""
import gzip

def rows(path, ncols):
    with gzip.open(path, "rb") as f:
        buf, at, depth, q, esc, field, row = b"", 0, 0, False, False, bytearray(), []
        while True:
            chunk = f.read(1 << 22)
            if not chunk:
                return
            buf = chunk
            for i in range(len(buf)):
                c = buf[i:i + 1]
                if depth == 0:
                    if c == b"(":
                        depth, field, row = 1, bytearray(), []
                    continue
                if esc:
                    field += c; esc = False
                elif c == b"\\":
                    field += c; esc = True
                elif c == b"'":
                    q = not q; field += c
                elif q:
                    field += c
                elif c == b",":
                    row.append(bytes(field)); field = bytearray()
                elif c == b")":
                    row.append(bytes(field))
                    depth = 0
                    if len(row) == ncols:
                        yield row
                else:
                    field += c

def unq(b):
    b = b.strip()
    if b[:1] == b"'":
        b = b[1:-1]
    out, esc = bytearray(), False
    for ch in b:
        c = bytes([ch])
        if esc:
            out += {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"0": b"\0"}.get(c, c); esc = False
        elif c == b"\\":
            esc = True
        else:
            out += c
    return bytes(out)
