---
description: "How BloodGraph compares with CPU libraries and with NVIDIA's GPU libraries, wins and losses."
---

# Overview

BloodGraph runs on the CPU only. We compared it with five CPU libraries, and with NVIDIA's
two GPU libraries, on one desktop PC with an Intel i7-14700 and an NVIDIA RTX 4060.

<!-- bench:score -->

- **Coming from a CPU library?** BloodGraph was the fastest in every test.
  [Compared with CPU libraries](cpu.md)
- **Wondering if you need a GPU?** Often not. BloodGraph is close to the GPU and sometimes ahead,
  but for many single analyses the GPU is faster. [Compared with GPUs](gpu.md)
- **Want to check our numbers?** Hardware, datasets, rules and scripts are public.
  [How we test](method.md)

## One network, six analyses

Time to analyze LiveJournal, a social network with 35 million friendships, once it is loaded.
Shorter is better.

<!-- bench:chart livejournal -->

## Which one should you use?

| Your situation | Best choice |
|---|---|
| No NVIDIA GPU | BloodGraph |
| Finding communities, k-cores or connected groups in large networks | BloodGraph, in most of our tests |
| Starting from a text file and wanting one answer | BloodGraph, or level with the GPU |
| The network does not fit in GPU memory | BloodGraph |
| Many calls on a network that is already in GPU memory | cuGraph, for most analyses |
| HITS, eigenvector or reciprocity scores as fast as possible | cuGraph |

The GPU advice is based on an RTX 4060 with 8 GB, an entry-level card. A larger GPU holds bigger
networks and should be faster.
