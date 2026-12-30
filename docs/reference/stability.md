---
description: "What later versions of BloodGraph will not change, and the exact layout of a .bgraph file."
---

# What stays the same

From 1.0 on, scripts and programs built on BloodGraph keep working with every 1.x version. This page lists what
that covers. A test compares each item with [the recorded list](https://github.com/hridaydutta123/bloodgraph/blob/master/bench/interface.json)
on every change, and fails if one is gone or different.

| Stays | Meaning |
|---|---|
| Commands and options | Every command and option in the [cheat sheet](../COMMANDS.md) keeps its name and meaning. |
| Output columns | The columns of a table keep their names and order, in every `--format`. The same goes for the names in `metric` / `value` tables. |
| Exit statuses | 0: it worked. 1: a problem with the data or a file. 2: a wrong command or option. |
| Python | The functions and parameters in [Python](python.md). |
| `.bgraph` files | A file written by any version, back to the first on PyPI, opens in all later ones. |

New commands, options, functions and columns at the end of a table may be added.

## What may change

- The words of messages, notes and `--help`, and the spacing of the default table. Use `--format csv` or `json` in scripts.
- The last digits of scores, and which of several equally good groupings you get, between versions. Within one
  version, `--deterministic` gives [the same answer every time](../userguide/scale.md#the-same-answer-every-time).
- Figures and reports, speed and memory use.
- `--format raw`, `--from-shares` and `bloodgraph serve`, which the Python package uses internally.

## The `.bgraph` file

All numbers are little-endian. `n` is the number of vertices and `m` the number of stored arcs; an undirected edge is
stored at both ends, a self-loop once.

| Bytes | Content |
|---|---|
| 8 | `BGRAPH01` |
| 8 | `n`, unsigned |
| 8 | `m`, unsigned |
| 1 | flags: 1 directed, 2 names, 4 weights as text (up to 0.44), 8 weights as numbers |
| 7 | checksum, or zeros for none |
| 8 × (n + 1) | offsets, unsigned: the arcs of vertex `v` are numbers `offset[v]` up to `offset[v + 1]` |
| 4 × m | the vertex each arc points to, unsigned |
| 8 × m | with flag 8: the weight of each arc, as 64-bit floats |
| | with flag 4 instead: the length in bytes (8), then the weights in decimal, separated by spaces |
| | with flag 2: `n` (8), then for each vertex the length of its name (8) and the name in UTF-8 |

Reading one with NumPy:

```python
import numpy as np

raw = open("net.bgraph", "rb").read()
n, m = np.frombuffer(raw, "<u8", 2, 8).tolist()
offsets = np.frombuffer(raw, "<u8", n + 1, 32)
targets = np.frombuffer(raw, "<u4", m, 32 + 8 * (n + 1))
neighbors_of_5 = targets[offsets[5]:offsets[6]]
```

A program that writes such files may leave the checksum at zero.
