# The road to 1.0

Done: 1.0.0 is out. This page keeps the checks each version had to pass.

**What 1.0 promises:** the answers are right, the same command gives the same answer, problems are
explained, and nothing you rely on changes before 2.0.

Each version ships when every check in its list passes, not on a date. All existing checks (unit tests,
the audit against NetworkX, igraph and SciPy, the busy-CPU test, the Python tests) must pass every time.

## 1.1: the Python package does everything the command line does

Today 35 of the 83 promised commands are callable from Python. The rest fall back to shelling out or
are missing. Adding functions breaks nothing — 1.x only promises that what exists stays.

- [ ] Every computing command has a Python function that returns the same columns the CLI prints, and
      `bench/interface.py --update` records them, so the promise grows with the code.
- [ ] Every new function is differential-tested against the CLI itself on the awkward-graph fixtures
      (same command, same bytes in, same numbers out), not against NetworkX again.
- [ ] Every new function is tested on the karate club, on a disconnected network, and on a network
      with self-loops and repeated edges.
- [ ] `python/tests` runs the whole set in CI, and the docs' [Python reference](reference/python.md)
      lists one entry per command with its exact return shape.

## 0.41: clear and predictable

- [x] A wrong option, value, file or vertex gets a message that names it and says what to do.
- [x] No option is accepted and then ignored.
- [x] A damaged `.bgraph` file is refused with a message. Check: thousands of files with random damage, no crash.
- [x] Bad weights in a text file are reported with their line number.
- [x] Every command shown in the docs is run by a test.
- [x] A release no longer fails because GitHub has no free Mac.

## 0.42: the same answer every time

- [x] `--deterministic` gives identical output on every run, with any number of threads.
- [x] Without it, the docs say which analyses can differ, and by how much.
- [x] The cost in speed is measured and published.

## 0.43: missing analyses, current comparisons

- [x] Personalized PageRank and k-truss, checked against NetworkX.
- [x] Both GPU comparisons run again on the current cuGraph release. Losses are published like wins.

## 0.44: hard conditions (released as part of 0.45)

- [x] Full disk, too little memory and interrupted runs leave no half-written files and give a message.
- [x] Every file reader survives damaged input.
- [x] Networks of 100 million edges or more pass on a PC with 32 GB of memory.
- [x] Every command is timed at growing sizes, and none gets slower much faster than the network grows, except
      those that visit every pair of vertices by definition.

## 1.0 release candidate, then 1.0

- [x] Commands, options, output columns, exit codes, Python functions and the `.bgraph` format are written
      down as stable, and a test fails if one changes.
- [x] Files written by earlier versions still open.
- [x] A guide for people coming from NetworkX.
- [x] The candidate installs from PyPI on Linux, Windows and Mac. Then only fixes until 1.0.

Try it on your own networks and [tell us](https://github.com/hridaydutta123/bloodgraph/issues) what breaks. That
is the one check we cannot run ourselves.

## Not in 1.0

GPU support, running across several machines, and changing a network while it is analyzed.
