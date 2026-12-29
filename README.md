# Start/sit eval: does an AI beat the projections?

A small, reproducible evaluation harness. It asks a language model the question every fantasy manager asks on Sunday morning, "start A or B?", and scores the answer against who actually scored more.

**BLUF:** on 192 close calls from the 2026 season, nothing beat a coin flip. The public projections picked right 48% of the time. Given the same projections, a local 12B model and Claude Haiku copied them on 191 and 192 of 192 calls. Claude Sonnet pushed back on 43 calls and was right on 22: a coin flip with better reasons. The best score, Sonnet with the projections hidden, was 52%, inside the noise.

## What it measures

- **Test set:** 192 real decisions from 2026 weeks 1–16, PPR scoring. Each pairs two players at the same position whose projections were within 1.5 points, who both played. Three per position per week, fixed random seed.
- **Answer key:** who actually scored more that week.
- **Predictors:** a coin flip, the higher projection, and a language model asked the same question two ways: with the projections shown, and blind.
- **Scores:** hit rate with a 95% confidence interval, average points of the player you'd have started, and a breakdown by position.

## Results

See [RESULTS.md](RESULTS.md).

| Predictor | Right call | 95% CI | Avg pts of the starter | QB | RB | WR | TE | Unparsed |
|---|---|---|---|---|---|---|---|---|
| litellm-blind_claude-sonnet-5-6 | **52.1%** | 45%–59% | 12.52 | 30/48 | 19/48 | 27/48 | 24/48 | 0 |
| coin | **49.5%** | 42%–56% | 12.28 | 19/48 | 23/48 | 26/48 | 27/48 | 0 |
| litellm_claude-sonnet-5-6 | **49.0%** | 42%–56% | 12.39 | 25/48 | 21/48 | 25/48 | 23/48 | 0 |
| projection | **48.4%** | 41%–55% | 12.17 | 22/48 | 27/48 | 20/48 | 24/48 | 0 |
| litellm_claude-haiku-5-5 | **48.4%** | 41%–55% | 12.17 | 22/48 | 27/48 | 20/48 | 24/48 | 0 |
| ollama_gemma4_12b-it-qat | **47.9%** | 41%–55% | 12.09 | 21/48 | 27/48 | 20/48 | 24/48 | 0 |
| ollama-blind_gemma4_12b-it-qat | **46.9%** | 40%–54% | 12.36 | 32/48 | 15/48 | 21/48 | 22/48 | 0 |

## What it shows

1. **Close calls are coin flips.** When two projections sit within 1.5 points, the higher one wins 48% of the time. The projection carries no signal at that range.
2. **Shown the numbers, the smaller models copy them.** The local model picked the higher projection on 191 of 192 calls and Haiku on all 192. They added cost and a confident tone, not judgment. Anchoring like this is invisible in a demo and obvious in an eval.
3. **Sonnet disagrees, and the disagreements are coin flips.** Shown the projections, Sonnet overrode them on 43 calls and got 22 right. It sounds like analysis. It performs like a coin.
4. **Blind, the best score is still noise.** With projections hidden, Sonnet reached 52.1% (45–59%) and the local model 46.9%. Neither is distinguishable from a coin flip at this sample size. A score far above 50% would have been a warning sign that the model had seen the real results in training. Nothing came close.
5. **Small patterns aren't findings.** The blind local model went 32 of 48 on quarterbacks and leaned toward option A on 58% of calls. With 48 cases the margin is about ±14 points, so these are the next tests, not claims.

The useful result is the negative one. A start/sit assistant built on any of these models would look smart and perform like a coin. A bigger model changed the explanation, not the outcome.

## Limits

- **Close calls only.** Wide gaps, like a star against a backup, are easy and are left out on purpose. These numbers do not say projections are useless.
- **192 decisions is a ±7-point margin.** Differences smaller than that are noise.
- **Leakage.** A model trained after the season could already know the scores. Check any model's training cutoff before adding it. The blind run scoring at coin-flip level suggests this one didn't.
- **Thinking models need room to answer.** With a 16-token cap, Sonnet returned blank replies on most calls and Haiku on 13; the cap is now 1,024 and blank answers are retried. Every model in the table answered all 192.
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
LITELLM_KEY=... python3 run_eval.py litellm-blind:claude-sonnet-5-6
python3 score.py                                       # writes RESULTS.md
```

The `litellm:` provider talks to any OpenAI-compatible proxy. Keys are read from the environment and never written to disk.

## More evals

This harness is part of a small portfolio on how I test AI systems before I trust them, including a case study where an eval picked a winner and the live system proved it wrong: [github.com/tpaulson36/evals](https://github.com/tpaulson36/evals).

## Data

All inputs are public: Sleeper's weekly projections and stat lines, fetched without a login. No fantasy league, rosters or league members are involved.
