"""Run one predictor over every start/sit pair and save its picks.

    python3 run_eval.py coin
    python3 run_eval.py projection
    python3 run_eval.py ollama:gemma4:12b-it-qat
    python3 run_eval.py ollama-blind:gemma4:12b-it-qat   # same, projections hidden
    LITELLM_KEY=... python3 run_eval.py litellm:claude-haiku-5-5

Keys are read from the environment only; nothing secret is written to disk.
Answers are appended to results/<predictor>.jsonl, so an interrupted run resumes.
"""
import json, os, random, re, sys, urllib.error, urllib.request
from pathlib import Path

SYSTEM = ("You are a fantasy football analyst. PPR scoring. "
          "Pick the player who will score more fantasy points this week. Answer with one letter: A or B.")


def prompt(p, blind=False):
    """blind=True hides the projections, to test what the model knows on its own."""
    line = lambda k, x: (f'{k}: {x["name"]} ({x["pos"]}, {x["team"]} vs {x["opp"]})'
                         + ("" if blind else f', projected {x["proj"]} pts'))
    return "\n".join([f"Week {p['week']}, 2026 NFL season.", line("A", p["a"]), line("B", p["b"]),
                      "Who should I start? Answer A or B."])


def post(url, body, headers=None):
    req = urllib.request.Request(url, json.dumps(body).encode(),
                                 {"Content-Type": "application/json", **(headers or {})})
    return json.load(urllib.request.urlopen(req, timeout=180))


def ask(predictor, p, rng):
    if predictor == "coin":
        return rng.choice("AB"), ""
    if predictor == "projection":
        return ("A" if p["a"]["proj"] >= p["b"]["proj"] else "B"), ""
    kind, model = predictor.split(":", 1)
    blind = kind.endswith("-blind")
    kind = kind.removesuffix("-blind")
    msg = prompt(p, blind)
    if kind == "ollama":
        r = post(os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/generate",
                 {"model": model, "system": SYSTEM, "prompt": msg, "stream": False,
                  "think": False, "options": {"temperature": 0}})
        text = r["response"]
    elif kind == "litellm":  # any OpenAI-compatible proxy; the key comes from the environment
        for _ in range(2):  # an empty reply gets one retry, then counts as unparsed
            r = post(os.environ.get("LITELLM_URL", "http://localhost:4000") + "/v1/chat/completions",
                     {"model": model, "temperature": 0, "max_tokens": 1024,  # room for a model that thinks before it answers
                      "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": msg}]},
                     {"Authorization": "Bearer " + os.environ["LITELLM_KEY"]})
            text = r["choices"][0]["message"]["content"] or ""
            if text.strip():
                break
    else:
        sys.exit(f"unknown predictor {predictor}")
    m = re.search(r"\b([AB])\b", text.strip().upper())
    return (m.group(1) if m else "?"), text.strip()[:80]


def main(predictor):
    pairs = [json.loads(l) for l in Path("data/pairs.jsonl").read_text().splitlines()]
    out = Path("results") / (re.sub(r"[^A-Za-z0-9.-]+", "_", predictor) + ".jsonl")
    # a blank or unreadable answer is retried on the next run; score.py keeps the latest answer per pair
    rows = [json.loads(l) for l in out.read_text().splitlines()] if out.exists() else []
    done = {r["id"] for r in rows if r["pick"] in ("A", "B")}
    rng = random.Random(7)
    with out.open("a") as f:
        for i, p in enumerate(pairs):
            if p["id"] in done:
                if predictor == "coin":
                    rng.choice("AB")  # keep the coin's draws aligned with pair order on resume
                continue
            pick, raw = ask(predictor, p, rng)
            f.write(json.dumps({"id": p["id"], "pick": pick, "raw": raw}) + "\n")
            f.flush()
            if i % 24 == 0:
                print(f"{predictor}: {i + 1}/{len(pairs)}", flush=True)
    print(f"done -> {out}")


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) > 1 else "projection")
    except urllib.error.HTTPError as e:
        sys.exit(f"{e.code} from the model endpoint" + (": check LITELLM_KEY" if e.code in (401, 403) else ""))
    except KeyError as e:
        sys.exit(f"missing environment variable {e}")
