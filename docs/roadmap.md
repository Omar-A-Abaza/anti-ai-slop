# Roadmap (Omar's plan, written down 2026-12-04)

Status: DRAFT, being walked through with Omar. Phases run in order; each ends with Omar reading
the output and saying "go" before the next starts.

## Phase 1: Research  <- NOW
Learn what exists before building. Output lives in `docs/research/`.
1. Prior work: papers and projects on rewriting text into one person's style
   (authorship style transfer, personalized LLMs, "humanizers"), and what worked on small models.
2. Data: what kind and how much of Omar's writing helps (college essays, texts/messages, etc.),
   how to clean it, and whether mixing formal and casual writing helps or hurts.
3. Same-author checking: tools/models/repos that score whether two texts come from the same
   writer (authorship verification, style embeddings). This becomes our main automatic test.
4. AI detectors: free APIs (GPTZero, etc.) and open-source local detectors, with limits and
   privacy notes. This is the secondary goal: output should score lower as AI-written.
5. Register control (formal vs casual): how others do it, for later.

## Phase 2: Choose the model and the method
Use the research to confirm or change the first draft in `docs/decision.md`
(Qwen2.5-1.5B primary / 0.5B fallback, LoRA, local pair generation). Decide where training runs.

## Phase 3: Data
Go through Omar's writing together (Omar reads and judges the content himself).
Pick what goes in, clean it, split into train / validation / test (test held out, never trained on).

## Phase 4: Iteration 1, end to end (the baseline)
One model, one dataset, all the way through: pairs -> train -> export -> `slop2me input.txt` ->
evaluate (same-author score, meaning kept, AI-pattern score, detector score, Omar's own read).
This first run is the baseline everything later is compared to.

## Phase 5: Experiments
Change one thing at a time against the baseline: other base models, other training data,
other pair-generation prompts, other test sets. Keep a results table.

## Later
- Levels / registers: "rewrite this formal" vs "rewrite this casual".
- Tiny web page for paste-in.
- "How I built it" write-up (tools, process, what worked), for interviews and curious readers.
  Written near the end; until then the build process stays out of the public repo.
