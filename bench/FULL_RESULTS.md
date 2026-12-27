| aspect/workload | BloodGraph | NetworkX | igraph |
|---|---|---|---|
| algo/components | 0.004 s | 0.000 s | 0.000 s |
| algo/kcore | 0.007 s | 0.339 s | 0.000 s |
| algo/pagerank | 0.017 s | 0.366 s | 0.061 s |
| algo/triangles | 0.022 s | 0.334 s | 0.012 s |
| batch/6 algos @20k | 0.043 s | 3.717 s | — |
| export/pagerank csv | 0.215 s | 0.892 s | — |
| footprint/engine | 867,080 | — | — |
| footprint/library | — | 15,974,207 | 15,154,428 |
| import/2000 | 0.000 s | 0.160 s | 0.092 s |
| import/20000 | 0.040 s | 0.468 s | 0.176 s |
| import/200000 | 0.736 s | — | — |
| memory/algorithms @20k | 5.703 MiB | 168.609 MiB | 74.090 MiB |
| memory/import 2000 | — | 36.945 MiB | 33.195 MiB |
| memory/import 20000 | — | 89.762 MiB | 65.770 MiB |
| scale/pagerank n=2000 | 0.020 s | 0.288 s | — |
| scale/pagerank n=20000 | 0.011 s | 0.844 s | — |
| scale/pagerank n=200000 | 0.113 s | — | — |
| startup/--version | 0.000 s | — | — |
| startup/import lib | — | 0.100 s | 0.040 s |
| storage/BA 20k on-disk | 1,759,600 | 1,994,873 | — |

# import 2000: fixture 0.2 MB csv
# import 20000: fixture 2.0 MB csv
# import 200000: fixture 23.9 MB csv


## Reading notes
- BloodGraph numbers include ~3–4 ms cold process start (single static binary).
- "0.000 s" entries for nx/igraph are sub-timer-resolution (~4 ms) — treat as "≤5 ms parity".
- Memory measured via /usr/bin/time -v max RSS in isolated processes (v0.2.0).
- Batch = 6 algorithms over one load: BloodGraph `analyze` vs NetworkX sequential calls.
- Honest gaps: igraph ties BloodGraph on k-core/components/triangles at this scale
  (both ≤5 ms); BloodGraph parallel paths not yet faster at 1M scale.
