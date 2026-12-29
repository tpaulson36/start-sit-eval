"""Build close start/sit decisions from public Sleeper data (no login, no league).

For every week and position, pair players whose PPR projections are within
CLOSE points of each other and who both played. The answer key is who actually
scored more. Writes data/pairs.jsonl.

    python3 make_pairs.py            # 2026 weeks 1-16
"""
import json, random, sys, urllib.request
from pathlib import Path

SEASON, WEEKS = 2026, range(1, 17)
FLOOR = {"QB": 14, "RB": 8, "WR": 8, "TE": 6}  # only players someone would consider starting
CLOSE = 1.5            # projection gap that makes it a real decision
PER_CELL = 3           # pairs per week per position -> 16 * 4 * 3 = 192
RAW = Path("data/raw")


def get(kind, week, pos):
    """Cached GET of Sleeper's public projections or stats for one week and position."""
    f = RAW / f"{kind}-{SEASON}-w{week:02d}-{pos}.json"
    if not f.exists():
        url = (f"https://api.sleeper.app/{kind}/nfl/{SEASON}/{week}"
               f"?season_type=regular&position%5B%5D={pos}")
        req = urllib.request.Request(url, headers={"User-Agent": "start-sit-eval"})
        RAW.mkdir(parents=True, exist_ok=True)
        f.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    return json.loads(f.read_text())


def players(week, pos):
    proj = {r["player_id"]: r for r in get("projections", week, pos)}
    stats = {r["player_id"]: r["stats"] for r in get("stats", week, pos)}
    out = []
    for pid, r in proj.items():
        p, s = r["stats"].get("pts_ppr"), stats.get(pid, {})
        if p is None or p < FLOOR[pos] or not s.get("gp"):
            continue  # not a start candidate, or did not play
        pl = r["player"]
        out.append({"id": pid, "name": f'{pl["first_name"]} {pl["last_name"]}', "pos": pos,
                    "team": r.get("team"), "opp": r.get("opponent"),
                    "proj": round(p, 2), "actual": round(s.get("pts_ppr", 0.0), 2)})
    return out


def main():
    rng = random.Random(2026)  # fixed seed: the same pairs on every machine
    pairs = []
    for week in WEEKS:
        for pos in FLOOR:
            pool = players(week, pos)
            close = [(a, b) for i, a in enumerate(pool) for b in pool[i + 1:]
                     if abs(a["proj"] - b["proj"]) <= CLOSE and a["actual"] != b["actual"]]
            for a, b in rng.sample(close, min(PER_CELL, len(close))):
                if rng.random() < 0.5:
                    a, b = b, a  # no position bias: the higher projection is not always A
                pairs.append({"id": f"w{week:02d}-{pos}-{a['id']}-{b['id']}", "week": week,
                              "pos": pos, "a": a, "b": b,
                              "answer": "A" if a["actual"] > b["actual"] else "B"})
    Path("data/pairs.jsonl").write_text("".join(json.dumps(p) + "\n" for p in pairs))
    print(f"{len(pairs)} pairs -> data/pairs.jsonl")


if __name__ == "__main__":
    sys.exit(main())
