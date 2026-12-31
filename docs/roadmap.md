# Roadmap (updated 2026-12-30 for the pivot to public voices)

Phases run in order; each ends with the owner reading the output and saying "go".

## Phase 1: Research (done, 2026-12-07)
Prior work, data size, same-author scoring, AI detectors, register control: `docs/research/`.
It was written for the original "sounds like me" version; most of it still applies
(see `docs/decision.md` for what changed).

## Phase 1b: Research for the pivot  <- NOW
1. Data sources: for each candidate person, where the text is, how many of their own words exist,
   license / legal status, and how hard it is to clean (see the shortlist in `docs/decision.md`).
2. AI detectors: confirm which local detectors still install and run, and which online ones we can use.
3. Serving: Docker on the Pi (arm64), API framework, swapping LoRA adapters per voice, hosting.

## Phase 2: Choose the model and method
Answer the open questions in `docs/decision.md`, lock in the 8 voices, base model candidates
and training setup (Kaggle).

## Phase 3: Data
Collect, clean and split each voice's writing (train / validation / test, split by document).
Count words per voice.

## Phase 4: Baseline, end to end, for ONE voice
Pairs -> train on Kaggle -> export GGUF -> rewrite on the Pi -> evaluate
(same-author score, meaning kept, AI-pattern score, detectors, blind read).

## Phase 5: Experiments (change one thing at a time, keep a results table)
- Base model: e.g. Qwen2.5-0.5B vs 1.5B vs one other family; Instruct vs base.
- Amount of data: e.g. 5k / 10k / 20k / 50k / 100k words for the same voice.
- Level: how well each of the 4 levels and 8 voices works; older vs more recent writers.
- Pair generation: one vs several helper models.

## Phase 6: Serve it
Python API (one base model + 8 LoRA adapters) in Docker, a public API with keys and rate limits,
and a website where users pick a level or a person.

## Later
- Personal mode guide: how to train your own voice, with one worked example, the docs and the
  model/settings we used.
- "How it was built" write-up.
