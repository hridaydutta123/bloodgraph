"""A small vector canvas that writes SVG and PDF. No dependencies.

Units are points (1/72 inch) and y grows downwards.
"""
import math
import zlib
from xml.sax.saxutils import escape

# Helvetica's character widths for ASCII 32-126, in 1/1000 of the font size
_W = [int(x) for x in (
    "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 "
    "1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 "
    "333 556 556 500 556 556 278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584").split()]


def text_width(s, size, bold=False):
    return sum(_W[ord(c) - 32] if 32 <= ord(c) < 127 else 600 for c in s) * size / 1000 * (1.06 if bold else 1)


def _n(x):
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _rgb(c):
    return " ".join(f"{int(c[i:i + 2], 16) / 255:.3f}" for i in (1, 3, 5))


class Figure:
    """A drawing. Shown by itself in Jupyter; save() writes .svg or .pdf."""

    def __init__(self, width, height, surface="#ffffff"):
        self.width, self.height, self.surface = width, height, surface
        self.items = []

    # ---- drawing. A path is a list of ("M", x, y), ("L", x, y), ("C", x1, y1, x2, y2, x, y) and ("Z",)

    def path(self, d, *, fill=None, stroke=None, width=1.0, opacity=1.0, dash=None, tip=None):
        self.items.append(("path", d, fill, stroke, width, opacity, dash, tip))

    def line(self, *points, **style):
        self.path([("L" if i else "M", x, y) for i, (x, y) in enumerate(points)], **style)

    def rect(self, x, y, w, h, r=0, **style):
        """r: corner radius, or four of them from the top left, clockwise."""
        a, b, c, d = (min(q, abs(w) / 2, abs(h) / 2) for q in (r if isinstance(r, tuple) else (r,) * 4))
        k = 0.4477
        p = [("M", x + a, y), ("L", x + w - b, y)]
        if b:
            p.append(("C", x + w - b * k, y, x + w, y + b * k, x + w, y + b))
        p.append(("L", x + w, y + h - c))
        if c:
            p.append(("C", x + w, y + h - c * k, x + w - c * k, y + h, x + w - c, y + h))
        p.append(("L", x + d, y + h))
        if d:
            p.append(("C", x + d * k, y + h, x, y + h - d * k, x, y + h - d))
        p.append(("L", x, y + a))
        if a:
            p.append(("C", x, y + a * k, x + a * k, y, x + a, y))
        self.path([*p, ("Z",)], **style)

    def circle(self, x, y, r, **style):
        self.items.append(("circle", x, y, r, style))

    def text(self, x, y, s, *, size=8, color="#191919", bold=False, anchor="start", angle=0, halo=None):
        """y is the baseline; halo is a color drawn around the letters."""
        self.items.append(("text", x, y, str(s), size, color, bold, anchor, angle, halo))

    def place(self, other, x, y):
        """Draw another figure at (x, y)."""
        self.items.append(("group", other, x, y))

    # ---- output

    def save(self, path):
        path = str(path)
        kind = path.lower().rsplit(".", 1)[-1]
        if kind not in ("svg", "pdf"):
            raise ValueError(f"cannot write {path!r}: use .svg or .pdf")
        with open(path, "wb") as f:
            f.write(self.svg().encode("utf-8") if kind == "svg" else self.pdf())
        return self

    def _repr_svg_(self):
        return self.svg()

    def svg(self):
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{_n(self.width)}pt" height="{_n(self.height)}pt" '
               f'viewBox="0 0 {_n(self.width)} {_n(self.height)}" font-family="Helvetica, Arial, \'Liberation Sans\', sans-serif">\n']
        if self.surface:
            out.append(f'<rect width="100%" height="100%" fill="{self.surface}"/>\n')
        self._svg(out)
        return "".join(out) + "</svg>\n"

    def _svg(self, out):
        def finish(tag, fill, stroke, width, opacity, dash, tip):
            s = f'<{tag} fill="{fill or "none"}"'
            if stroke:
                s += f' stroke="{stroke}" stroke-width="{_n(width)}" stroke-linejoin="round" stroke-linecap="{"butt" if dash else "round"}"'
            if dash:
                s += f' stroke-dasharray="{" ".join(map(_n, dash))}"'
            if opacity < 1:
                s += f' opacity="{opacity:.2f}"'
            name = tag.split()[0]
            out.append(s + (f"><title>{escape(tip)}</title></{name}>\n" if tip else "/>\n"))

        for kind, *a in self.items:
            if kind == "path":
                d = "".join(p[0] + " ".join(map(_n, p[1:])) for p in a[0])
                finish(f'path d="{d}"', *a[1:])
            elif kind == "circle":
                x, y, r, s = a
                finish(f'circle cx="{_n(x)}" cy="{_n(y)}" r="{_n(r)}"', s.get("fill"), s.get("stroke"), s.get("width", 1.0),
                       s.get("opacity", 1.0), s.get("dash"), s.get("tip"))
            elif kind == "text":
                x, y, s, size, color, bold, anchor, angle, halo = a
                out.append(f'<text x="{_n(x)}" y="{_n(y)}" font-size="{_n(size)}" fill="{color}"'
                           + (' font-weight="bold"' if bold else "") + (f' text-anchor="{anchor}"' if anchor != "start" else "")
                           + (f' transform="rotate({_n(angle)} {_n(x)} {_n(y)})"' if angle else "")
                           + (f' stroke="{halo}" stroke-width="2.4" stroke-linejoin="round" paint-order="stroke"' if halo else "")
                           + f">{escape(s)}</text>\n")
            else:
                other, x, y = a
                out.append(f'<g transform="translate({_n(x)} {_n(y)})">\n')
                other._svg(out)
                out.append("</g>\n")

    def pdf(self):
        alphas = {}
        body = [f"1 0 0 -1 0 {_n(self.height)} cm 1 j"]
        if self.surface:
            body.append(f"{_rgb(self.surface)} rg 0 0 {_n(self.width)} {_n(self.height)} re f")
        self._pdf(body, alphas)
        data = zlib.compress("\n".join(body).encode("cp1252", "replace"))
        states = " ".join(f"/A{i} << /ca {a:.2f} /CA {a:.2f} >>" for a, i in alphas.items())
        objects = [
            b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {_n(self.width)} {_n(self.height)}] /Contents 4 0 R /Resources << "
             f"/Font << /F0 5 0 R /F1 6 0 R >> /ExtGState << {states} >> >> >>").encode(),
            f"<< /Length {len(data)} /Filter /FlateDecode >>\nstream\n".encode() + data + b"\nendstream",
            *(f"<< /Type /Font /Subtype /Type1 /BaseFont /{f} /Encoding /WinAnsiEncoding >>".encode() for f in ("Helvetica", "Helvetica-Bold"))]
        out, at = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
        for i, o in enumerate(objects, 1):
            at.append(len(out))
            out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
        start = len(out)
        out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode() + b"".join(b"%010d 00000 n \n" % x for x in at)
        out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
        return bytes(out)

    def _pdf(self, out, alphas):
        def paint(d, fill=None, stroke=None, width=1.0, opacity=1.0, dash=None, tip=None):
            if not fill and not stroke:
                return
            s = ["q"]
            if opacity < 1:
                s.append(f"/A{alphas.setdefault(round(opacity, 2), len(alphas))} gs")
            if fill:
                s.append(_rgb(fill) + " rg")
            if stroke:
                s.append(f"{_rgb(stroke)} RG {_n(width)} w {0 if dash else 1} J")
            if dash:
                s.append(f"[{' '.join(map(_n, dash))}] 0 d")
            for p in d:
                s.append("h" if p[0] == "Z" else " ".join(map(_n, p[1:])) + {"M": " m", "L": " l", "C": " c"}[p[0]])
            out.append(" ".join([*s, "B" if fill and stroke else "f" if fill else "S", "Q"]))

        for kind, *a in self.items:
            if kind == "path":
                paint(*a)
            elif kind == "circle":
                x, y, r, style = a
                k = 0.5523 * r
                paint([("M", x + r, y), ("C", x + r, y + k, x + k, y + r, x, y + r), ("C", x - k, y + r, x - r, y + k, x - r, y),
                       ("C", x - r, y - k, x - k, y - r, x, y - r), ("C", x + k, y - r, x + r, y - k, x + r, y), ("Z",)], **style)
            elif kind == "text":
                x, y, s, size, color, bold, anchor, angle, halo = a
                shift = {"start": 0, "middle": 0.5, "end": 1}[anchor] * text_width(s, size, bold)
                t = math.radians(angle)
                c, z = math.cos(t), math.sin(t)
                where = f"{c:.4f} {z:.4f} {z:.4f} {-c:.4f} {_n(x - shift * c)} {_n(y - shift * z)} Tm"
                shown = "(" + s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").replace("\n", " ").replace("\r", " ") + ") Tj"
                font = f"/F{int(bold)} {_n(size)} Tf"
                if halo:
                    out.append(f"q BT {font} 1 Tr {_rgb(halo)} RG 2.4 w {where} {shown} ET Q")
                out.append(f"BT {font} {_rgb(color)} rg {where} {shown} ET")
            else:
                other, x, y = a
                out.append(f"q 1 0 0 1 {_n(x)} {_n(y)} cm")
                other._pdf(out, alphas)
                out.append("Q")
