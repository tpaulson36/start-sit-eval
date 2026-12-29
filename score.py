"""Score every predictor in results/ against who actually scored more. Writes RESULTS.md.

    python3 score.py
"""
import json, math
from collections import defaultdict
from pathlib import Path


def wilson(k, n, z=1.96):
    """95% confidence interval for a hit rate (Wilson score)."""
    if n == 0:
        return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return mid - half, mid + half


def score(pairs, picks):
    hits, pts, by_pos, unparsed = 0, 0.0, defaultdict(lambda: [0, 0]), 0
    for p in pairs:
        pick = picks.get(p["id"], "?")
        unparsed += pick not in "AB"
        ok = pick == p["answer"]
        hits += ok
        chosen = p["a"] if pick == "A" else p["b"]
        pts += chosen["actual"] if pick in "AB" else min(p["a"]["actual"], p["b"]["actual"])  # no answer = worse player
        by_pos[p["pos"]][0] += ok
        by_pos[p["pos"]][1] += 1
    return hits, pts / len(pairs), by_pos, unparsed


def main():
    pairs = [json.loads(l) for l in Path("data/pairs.jsonl").read_text().splitlines()]
    n, best = len(pairs), sum(max(p["a"]["actual"], p["b"]["actual"]) for p in pairs) / len(pairs)
    rows = []
    for f in sorted(Path("results").glob("*.jsonl")):
        picks = {r["id"]: r["pick"] for r in map(json.loads, f.read_text().splitlines())}
        if len(picks) < n:
            print(f"skip {f.stem}: {len(picks)}/{n} answered")
            continue
        hits, avg, by_pos, bad = score(pairs, picks)
        lo, hi = wilson(hits, n)
        rows.append((hits / n, f.stem, lo, hi, avg, by_pos, bad))
    rows.sort(reverse=True)
    out = [f"# Results\n\n{n} close start/sit calls, 2026 weeks 1-16, PPR. "
           f"Perfect hindsight averages {best:.2f} pts per start.\n",
           "| Predictor | Right call | 95% CI | Avg pts of the starter | QB | RB | WR | TE | Unparsed |",
           "|---|---|---|---|---|---|---|---|---|"]
    for acc, name, lo, hi, avg, by_pos, bad in rows:
        pos = " | ".join(f"{by_pos[k][0]}/{by_pos[k][1]}" for k in ("QB", "RB", "WR", "TE"))
        out.append(f"| {name} | **{acc:.1%}** | {lo:.0%}–{hi:.0%} | {avg:.2f} | {pos} | {bad} |")
    Path("RESULTS.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    assert [round(x, 3) for x in wilson(50, 100)] == [0.404, 0.596]  # self-check
    main()
