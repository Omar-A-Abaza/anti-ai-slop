# Goal

## Primary goal
Build a small, local language model that runs on this Raspberry Pi 5 (8 GB RAM, 4 CPU cores, no GPU)
and rewrites AI-generated text so it sounds like I wrote it.

Input: a block of AI-sounding text. Output: the same meaning, in my voice.

## How
1. Collect my own writing (I drop it in `data/my_writing/`).
2. Build a training set of pairs: (AI-style version, my original). One way is to have an LLM
   rewrite my text into generic "AI style"; then train the model to reverse that.
3. Pick a small base model that fits the Pi (roughly 0.5B to 1.5B parameters).
4. Fine-tune it (LoRA or similar). If training on the Pi is too slow, say so and suggest a
   free cloud GPU (Colab/Kaggle) for the training step only. The finished model must run on the Pi.
5. Export it for fast CPU inference (for example a quantized GGUF for llama.cpp).
6. Give me a simple way to use it: `slop2me input.txt` or paste-in, then later maybe a tiny web page.

## How we judge success
- I read outputs and say "yeah, that sounds like me" (the real test).
- Automatic checks: style similarity to held-out samples of my writing, meaning preserved
  versus the input, and outputs that no longer have common AI-writing patterns.
- Secondary: because the output sounds like me, AI-text detectors should rate it as human-written.
  Track this as a metric; it is not the main target.

## Constraints
- Python, conda env `anti-ai-slop`.
- My writing is private: it stays in `data/` (git-ignored) and is never uploaded anywhere,
  including to any API, without my explicit OK.
- Installs, downloads and deletes need my approval.
