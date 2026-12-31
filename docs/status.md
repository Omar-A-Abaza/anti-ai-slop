# Status (2026-12-31)

Read this first, then GOAL.md, docs/roadmap.md, docs/decision.md (Part 1) and docs/research/06-voice-sources.md.

## Where we are
- **Pivot done (2026-12-30):** the project no longer uses the owner's writing. It trains voices of public figures from published text (before Nov 2022). The Phase 1 research in docs/research/00-05 was written for the old "sounds like me" version; most of it still applies.
- **First 4 voices chosen** (the formal-to-conversational side, old vs new). The website will show this table so users know what they pick:

| Voice | Era | Style | Legal |
|---|---|---|---|
| Theodore Roosevelt | 1900s | Formal, old | Public domain |
| Ruth Bader Ginsburg | 1980-2020 | Formal, modern, plain | Public domain |
| Aaron Swartz | 2002-2012 | Semi-formal, opinionated blog | Open license CC BY-NC-SA 4.0 (non-commercial, credit) |
| Ronald Reagan | 1982-1989 | Conversational, spoken | Public domain |

- **Machines:** heavy work (downloads, data, experiments, model conversion) on the owner's laptop; training on Kaggle (or the laptop if it has an NVIDIA GPU); final hosting (API + website + quantized models) on a Raspberry Pi 5.
- **Code so far:** data collection and cleaning scripts in `src/slop/data/` (collect_roosevelt / reagan / swartz / ginsburg, clean, count). Raw and processed data are git-ignored (`data/`), so re-run the scripts to rebuild them.
- **Secrets:** the CourtListener API token goes in `.env` as `COURTLISTENER_TOKEN=...` (git-ignored). Needed for Ginsburg.

## Next steps
1. Set up the environment (conda env `anti-ai-slop`, Python 3.11, packages in environment.yml; llama.cpp built into `tools/llama.cpp`, git-ignored).
2. Re-run data collection + cleaning for all 4 voices; report documents / clean words / splits per voice; confirm the Swartz blog license.
3. Answer the remaining open questions in docs/decision.md (eval tool downloads, online detectors, which AI tools for the test set, acceptable wait time, plan changes D1-D9).
4. Baseline, one voice end to end (start with Reagan): make AI-style pairs with 2-3 open models on Kaggle -> LoRA training (Qwen2.5-0.5B / 1.5B) -> GGUF export -> rewrite -> evaluate (same-author score, meaning kept, AI-pattern score, AI detectors).
5. Experiments: training words 5k/10k/20k/50k/100k; model size; then the other voices.
6. Later: Docker + API + website on the Pi; then casual and email levels; a "personal mode" guide.

## Working rules
- Installs, downloads and deletes need the owner's OK.
- Never put the owner's name in repo files. Commits carry no AI co-author or "generated with" lines.
- Keep only each person's own words; strip others' text and third-party private details. Note the license of every source.
