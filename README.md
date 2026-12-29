# Start/sit eval: does an AI beat the projections?

A small, reproducible evaluation harness. It asks a language model the question every fantasy manager asks on Sunday morning, "start A or B?", and scores the answer against who actually scored more.

**BLUF:** on 192 close calls from the 2026 season, nothing beat a coin flip. The public projections picked right 48% of the time. Two models given the same projections, a local 12B and Claude Haiku, copied them on every call they answered. Close calls are close for a reason, and the eval proves the models were echoing their input, not reasoning.

## What it measures

- **Test set:** 192 real decisions from 2026 weeks 1–16, PPR scoring. Each pairs two players at the same position whose projections were within 1.5 points, who both played. Three per position per week, fixed random seed.
- **Answer key:** who actually scored more that week.
- **Predictors:** a coin flip, the higher projection, and a language model asked the same question two ways: with the projections shown, and blind.
- **Scores:** hit rate with a 95% confidence interval, average points of the player you'd have started, and a breakdown by position.

## Results

See [RESULTS.md](RESULTS.md).

| Predictor | Right call | 95% CI | Avg pts of the starter | QB | RB | WR | TE | Unparsed |
|---|---|---|---|---|---|---|---|---|
| coin | **49.5%** | 42%–56% | 12.28 | 19/48 | 23/48 | 26/48 | 27/48 | 0 |
| projection | **48.4%** | 41%–55% | 12.17 | 22/48 | 27/48 | 20/48 | 24/48 | 0 |
| ollama_gemma4_12b-it-qat | **47.9%** | 41%–55% | 12.09 | 21/48 | 27/48 | 20/48 | 24/48 | 0 |
| ollama-blind_gemma4_12b-it-qat | **46.9%** | 40%–54% | 12.36 | 32/48 | 15/48 | 21/48 | 22/48 | 0 |
| litellm_claude-haiku-5-5 | **46.4%** | 39%–53% | 11.98 | 19/48 | 26/48 | 20/48 | 24/48 | 13 |

## What it shows

1. **Close calls are coin flips.** When two projections sit within 1.5 points, the higher one wins 48% of the time. The projection carries no signal at that range.
2. **Shown the numbers, both models copy them.** With projections in the prompt, the local model picked the higher one on 191 of 192 calls and Haiku on all 179 it answered. A bigger, paid model did not change the behaviour. It added cost and a confident tone, not judgment. Anchoring like this is invisible in a demo and obvious in an eval.
3. **Blind, it thinks for itself and is still a coin flip.** Without projections it disagreed with them on 93 calls and landed at 47%. It also picked "A" 58% of the time. That position bias only shows because the pairs were shuffled.
4. **QB looks interesting, and isn't proven.** The blind model went 32 of 48 on quarterbacks. With 48 cases the margin is about ±14 points, so it's the next test, not a claim.

The useful result is the negative one. A start/sit assistant built on this model would look smart and perform like a coin.

## Limits

- **Close calls only.** Wide gaps, like a star against a backup, are easy and are left out on purpose. These numbers do not say projections are useless.
- **192 decisions is a ±7-point margin.** Differences smaller than that are noise.
- **Leakage.** A model trained after the season could already know the scores. Check any model's training cutoff before adding it. The blind run scoring at coin-flip level suggests this one didn't.
- **Haiku returned 13 empty replies** even after a retry. They count as wrong calls (the lower scorer is "started"), which is why its hit rate sits a little under the projection it copied.
- **Projections are Sleeper's public weekly numbers,** pulled after the fact. They may differ slightly from what showed on game day.

## Run it

Python 3.10+, standard library only. The local model needs [Ollama](https://ollama.com).

```bash
python3 make_pairs.py                                  # fetch public Sleeper data, build data/pairs.jsonl
python3 run_eval.py coin
python3 run_eval.py projection
python3 run_eval.py ollama:gemma4:12b-it-qat           # projections shown
python3 run_eval.py ollama-blind:gemma4:12b-it-qat     # projections hidden
LITELLM_KEY=... python3 run_eval.py litellm:claude-haiku-5-5   # any OpenAI-compatible endpoint
python3 score.py                                       # writes RESULTS.md
```

The `litellm:` provider talks to any OpenAI-compatible proxy. Keys are read from the environment and never written to disk.

## Data

All inputs are public: Sleeper's weekly projections and stat lines, fetched without a login. No fantasy league, rosters or league members are involved.
