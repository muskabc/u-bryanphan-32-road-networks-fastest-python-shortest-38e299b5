"""Fastest multi-source shortest paths over up to 32 directed road networks.

Reads the single /input/<id>.in file (directories overridable through
MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR), writes one "count sum" line per
map to /output/<id>.out: the number of nodes reachable from the hubs and
the sum of their shortest distances from the nearest hub.

Speed notes:
- Parsing: the input is plain decimal integers separated by single spaces
  and newlines, so translating the separators to commas yields a JSON
  array that CPython's C JSON scanner parses in one C loop.  A split/map
  fallback covers a missing scanner or input the scanner rejects.
- Roads are packed into single integers (v << 20) | w in per-node
  adjacency lists (node ids fit in 13 bits, lengths in 20).
- Dense maps (more roads than node pairs) first collapse parallel roads
  to the shortest per pair through a matrix.
- Dijkstra runs from all hubs at once with heap entries packed as
  (distance << 13) | node, using the C accelerator _heapq so the Python
  heapq module never has to be compiled.  The search stops as soon as
  every node has settled.
"""

import os

try:
    from _heapq import heapify, heappop, heappush
except ImportError:  # pragma: no cover - CPython always ships _heapq
    from heapq import heapify, heappop, heappush

try:
    import _json
except ImportError:  # pragma: no cover - CPython always ships _json
    _json = None


class _ScannerContext:
    """Attributes CPython's C JSON scanner reads from its context."""

    object_hook = None
    object_pairs_hook = None
    parse_int = int
    parse_float = float
    parse_constant = None
    strict = True
    memo = {}


_scan = _json.make_scanner(_ScannerContext()) if _json is not None else None
_SEPARATORS_TO_COMMAS = bytes.maketrans(b" \n", b",,")


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"

    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(in_dir, name), "rb") as handle:
        data = handle.read()

    nums = None
    if _scan is not None:
        try:
            body = data[:-1] if data.endswith(b"\n") else data
            nums = _scan(
                (b"[" + body.translate(_SEPARATORS_TO_COMMAS) + b"]").decode(), 0
            )[0]
        except Exception:
            nums = None
    if nums is None:
        nums = list(map(int, data.split()))

    inf = 1 << 62
    push = heappush
    pop = heappop
    lines = []
    p = 1
    for _ in range(nums[0]):
        n = nums[p]
        m = nums[p + 1]
        s = nums[p + 2]
        hubs = nums[p + 3 : p + 3 + s]
        i = p + 3 + s
        end = i + 3 * m
        p = end
        if m == 0:
            lines.append(f"{s} 0")
            continue
        if s == n:
            lines.append(f"{n} 0")
            continue

        if m > n * n:
            # Dense map: keep only the shortest road per ordered pair.
            matrix = [[inf] * n for _ in range(n)]
            triples = iter(nums[i:end])
            for u, v, w in zip(triples, triples, triples):
                row = matrix[u]
                if w < row[v]:
                    row[v] = w
            # Real lengths are <= 10**6, far below the inf sentinel.
            adj = [
                [(v << 20) | w for v, w in enumerate(row) if w < 1048576 and v != u]
                for u, row in enumerate(matrix)
            ]
        else:
            adj = [[] for _ in range(n)]
            triples = iter(nums[i:end])
            for u, v, w in zip(triples, triples, triples):
                # A road back to its own node can never shorten that
                # node's distance (lengths are non-negative), so drop
                # self-loops here instead of paying a heap push and a
                # stale-entry check for each one during the search.
                if u != v:
                    adj[u].append((v << 20) | w)

        dist = [inf] * n
        for hub in hubs:
            dist[hub] = 0
        heap = hubs  # entries are (distance << 13) | node; hubs sit at 0
        heapify(heap)
        count = 0
        total = 0
        while heap:
            key = pop(heap)
            u = key & 8191
            d = key >> 13
            if d != dist[u]:
                continue  # outdated entry; u already settled shorter
            count += 1
            total += d
            if count == n:
                break
            for edge in adj[u]:
                nd = d + (edge & 1048575)
                v = edge >> 20
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd << 13) | v)
        lines.append(f"{count} {total}")

    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        pass
    out_path = os.path.join(out_dir, name[:-3] + ".out")
    with open(out_path, "wb") as handle:
        handle.write(("\n".join(lines) + "\n").encode())
    try:
        os.chmod(out_path, 0o644)
    except OSError:
        pass


main()
