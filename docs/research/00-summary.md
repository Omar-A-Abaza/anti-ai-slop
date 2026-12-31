# 00: Phase 1 summary (one page)

> **Note (2026-12-30):** this research was written for the original version of the project (rewriting text into the owner's own voice). The project now trains public figures' voices instead. Most findings still apply; see `docs/decision.md` for what changed.

Researched 2026-12-04 to 2026-12-07. Details are in files 01-05; every source is in `papers.md` (46 papers).
Open questions and the plan are tracked in **`docs/decision.md`**.

## Top findings
1. **Someone already built almost exactly our plan, and it half-worked.** InMyStyle (2026) used Qwen2.5 0.5B-7B with LoRA, trained on local "AI-shadow" rewrites of one author's paragraphs. Outputs became clearly *less AI-like*, but the same-author score stayed near a coin flip. **"Less AI" is easy; "sounds like me" is the hard part.** (01, #1)
2. **Our pair trick is standard and proven** (back-translation / inverse paraphrasing / reverse instructions). Its main traps: learning to undo *one* helper model's quirks, copying the input, and meaning drift. Fixes: several different helpers, noise, and testing on *real* ChatGPT/Claude text. (01)
3. **Trained beats prompted, and small can beat big.** An 800M model (TinyStyler) beat GPT-4 at imitating authors. Fine-tuned GPT-4o beat expert human writers, while prompting alone lost badly. The 0.5B vs 1.5B gap was small on automatic scores in InMyStyle. (01, #4 #11)
4. **More of my own clean writing is the strongest lever.** Rough guide: under ~10k words the model memorises, ~20-50k words gives a workable first model, and published systems used ~100k+. Clean beats big. (02)
5. **Registers look like different people to machines** (essay vs text message is near coin-flip in PAN 2022). With my semi-formal "email" default, train mostly on that and tag any other registers. (02)
6. **Main automatic test: LUAR-MUD** (82.5M, Apache-2.0, #1 on the 2026 STEB benchmark), with **StyleDistance** as a topic-blind backup and classic stylometry alongside. All run on the Pi. Sanity-check the scorer first against strangers' emails (Enron). (03)
7. **Detectors run locally:** Fast-DetectGPT / Binoculars with a *small* scoring model ("smaller is better" for detection). Detectors also flag plain human writing (61% of non-native essays), so my real text is the baseline. Online checks only via my fixed AI-probe protocol. (04)
8. **Base models sound less "AI" than chat models.** Instruction tuning creates most of the AI style (PNAS 2025), and base-model text passes detectors (2026). That's a cheap experiment for us. (C #14-15)

## Proposed changes to `docs/decision.md` (for Phase 2, not applied yet)
The main ones (D1-D10 in full in `docs/decision.md`):
- **D1:** make pairs with 2-3 different small helper models, not one.
- **D2:** add a test set of *real* ChatGPT/Claude text.
- **D7:** "sounds like me" score = LUAR-MUD + StyleDistance + stylometry.
- **D8:** replace the GPT-2-era detector with Fast-DetectGPT + Binoculars on the Pi.
- **D4:** later experiment: train from Qwen's *base* model instead of the chat model.

## Open questions
The ones needed before Phase 2: where training runs (#5), local vs API pair generation (#6), eval-tool downloads (#7), and the detector protocol (#8).

## Read these 5 yourself (in this order)
1. **InMyStyle / Small Is Enough (2026)**: our project, already tried. Read their limits section. https://arxiv.org/abs/2607.29238
2. **Panza (2024-25)**: a full private, local pipeline, plus how much data is enough. https://arxiv.org/abs/2407.10994
3. **TinyStyler (2024)**: how a small model beat GPT-4 at imitating people. https://arxiv.org/abs/2406.15586
4. **Readers Prefer AI Trained on Copyrighted Books (2025-26)**: what's possible with big models and lots of data. https://arxiv.org/abs/2510.13939
5. **Evaluating Style-Personalized Text Generation (2025)**: why measuring "sounds like me" is hard, and which metrics hold up. https://arxiv.org/abs/2508.06374

## Gaps in this research
- Several papers were read from their HTML or first ~40k characters plus a summary of the rest. Key numbers come from the verbatim parts where possible.
- Not read: AuthorMix (2026), the Copyleaks and ZeroGPT policies, the GPTZero full privacy policy, and STAR's license.
- **Not measured on the Pi:** all speeds and "runs on CPU" claims for the eval and detector models are estimates. Benchmark after installs.

## How to explain this to someone
We spent Phase 1 reading what others have tried. Someone recently built almost the same tool with the same small models and found that stripping the "AI feel" out of text is easy, but making it truly sound like one specific person is hard. What helps most is more of that person's own writing and training (not just prompting) the model. We now know how to measure "sounds like me" with small style-fingerprint models that run on the Pi, and how to check AI detectors privately on the Pi too. Next we use this to lock in the model and method choices.
