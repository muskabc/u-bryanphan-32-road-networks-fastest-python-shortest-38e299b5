# 32 Road Networks: Fastest Python Shortest Paths

[![make.fun · u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/muskabc/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/rank.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/muskabc/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/reward.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

For each of up to 32 directed road networks, compute how many nodes are
reachable from the dispatch hubs and the sum of their shortest distances
from the nearest hub — as fast as Python allows.

## Approach

- **Bulk parsing in C.** The input is plain decimal integers separated by
  single spaces and newlines. Translating the separators to commas turns it
  into a JSON array, which CPython's C JSON scanner (`_json`) parses into a
  list of ints in one C loop — roughly 40% faster than `split` + `map(int)`,
  which remains as a fallback if the scanner is unavailable or rejects the
  input.
- **Packed edges.** Each road is stored as one integer `(v << 20) | w`
  (node ids fit in 13 bits, lengths in 20) in a per-node adjacency list,
  built in a single pass over the parsed numbers.
- **Dense maps are pruned.** When a map has more roads than node pairs
  (`M > N*N`), parallel roads are collapsed to the shortest one per pair
  through a matrix before running Dijkstra, so the search scans at most
  `N*N` edges instead of tens of thousands of duplicates.
- **Multi-source Dijkstra with packed heap entries.** All hubs start at
  distance 0 in one heap; entries are single integers
  `(distance << 13) | node`, pushed/popped with the C accelerator `_heapq`
  (avoiding the compile cost of importing the Python `heapq` module).
  Outdated entries are skipped by comparing against the distance array,
  reachable count and distance sum are accumulated as nodes settle, and
  the search stops as soon as every node has settled.
- Trivial maps (no roads, or every node a hub) are answered directly.

## Run

The grader runs `python3 -P -s main.py` with the test mounted at
`/input/<id>.in`; the answer is written to `/output/<id>.out`, one
`count sum` line per map. For local runs the directories can be overridden:

```sh
mkdir -p /tmp/in /tmp/out
cp kit/examples/input/p1-practice.in /tmp/in/
MAKEFUN_INPUT_DIR=/tmp/in MAKEFUN_OUTPUT_DIR=/tmp/out python3 -P -s main.py
cat /tmp/out/p1-practice.out
```

Standard library only; no network.
