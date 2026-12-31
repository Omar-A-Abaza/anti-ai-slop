# Goal

## Primary goal
Small language models that rewrite AI-generated text so it sounds like a real human wrote it,
in a chosen **level** (kind of writing) or a chosen **person's voice**.

Input: a block of AI-sounding text. Output: the same meaning, in the chosen voice.

## The four levels
1. **Essays / papers** (academic, long-form argument)
2. **News reports / formal blogs / speeches** (formal, for a public audience)
3. **Casual: tweets / casual blogs** (short, informal)
4. **Emails** (semi-formal, person to person)

Plan: **2 people per level = 8 voices**, ideally mixing eras (older vs more recent writers).
On the website, users pick either a level or one of the available people.

## Data rules
- Only **published, public** writing. Public figures, preferably people who have died.
- Written **before ChatGPT's launch (Nov 2022)**, so none of it can be AI-written.
- Prefer public-domain or openly licensed sources (US government records, public-domain books,
  CC-BY papers). Note the license of every source.
- Keep only the person's own words. Remove other people's messages, private details of
  third parties (names, addresses, phone numbers), and anything about victims.

## How
1. Collect each person's writing and split it into train / validation / test.
2. Build training pairs: (AI-style version, real original). Open models write the AI-style
   versions; the model learns to reverse them.
3. Fine-tune a small base model with LoRA (train on free Kaggle GPUs).
   One shared base model plus one small LoRA adapter per voice.
4. Experiments: which base model, how many words of training text are needed, and which levels work best.
5. Export for fast CPU inference (quantized GGUF for llama.cpp).
6. Serve it: a Python API in Docker, a public API, and a website.

## How we judge success
- Same-author score: does the output match held-out writing from that person? (LUAR-MUD,
  StyleDistance, stylometry)
- Meaning preserved versus the input.
- Fewer common AI-writing patterns.
- AI detectors rate the output as human (local detectors first, online ones as a check).
- Blind tests: "which one is the real person?"

## Constraints
- Python, conda env `anti-ai-slop`. Docker for deployment.
- Installs, downloads and deletes need the owner's approval.

## Also in the repo: "personal mode"
The original idea was to rewrite text into *your own* voice. The repo will document how to do
that with your own writing (one worked example, the docs, the model and settings we used), but
the website only serves the public voices.
