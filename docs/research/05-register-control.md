# 05: Register control (formal ↔ casual), for the "Later" list

Researched 2026-12-07. Short by design: this is a *Later* feature. "[judgment]" marks my opinion.
Context: the default voice is **semi-formal, email level** (my decision, 2026-12-07). This file is about adding
"make it more formal / more casual" on top of that.

## Terms used below
- **Register:** the formality "mode" of writing (essay / email / texting). See file 02.
- **Control token / tag:** a special marker put in front of the input (e.g. `<casual>`) that the model learns to obey during training.
- **Adapter mixing:** training one LoRA adapter per register, then blending them with weights (e.g. 70% email + 30% casual).
- **Steering vector:** a direction inside the model's internal numbers that corresponds to a style. Adding it at run time nudges the output, with no training.

## The options

| Method | How it works (one line) | Evidence | Fit for us (Pi, small model) |
|---|---|---|---|
| **Control tags in the input** | Label each training example with its register. At run time, pick the tag | Sennrich et al. 2016 controlled polite vs informal translation this way [1]. CTRL (2019) used "control codes" for style and domain [2] | **Best first step.** Free: we already plan register tags (file 02). No extra model or speed cost |
| **Plain instructions** ("rewrite this more formally") | Rely on the model's instruction-following | Works well in big models: GPT-4 beat a small specialist on formality [3] | Weak in a 0.5-1.5B model *unless* trained with those instructions, which is then basically the tag method [judgment] |
| **Separate adapter per register + mixing** | One LoRA per register, blended or scaled at run time for a "slider" | StyleRemix mixes per-style LoRAs [4]. Interpolating fine-tuned weights gives predictable, smooth control of attributes [5] | Good for a slider later. Needs enough data *per* register. llama.cpp can load LoRA adapters with a scale at run time [judgment: check exact flags when we get there] |
| **Steering vectors** | Record the model's internals on formal vs casual text, take the difference, add it at run time | Style vectors steer LLM output without training (EACL 2024) [6]. A 2026 method bakes a style direction into the weights, and styles can be combined [7] | Cheap to try, no training. Still research-grade and less predictable than tags. Experiment only |
| **Style-embedding conditioning** | Feed a "style fingerprint" vector as input. Blend fingerprints for in-between styles | TinyStyler blends source and target embeddings to trade style strength against meaning [3] | Needs a custom model architecture. Not for our Qwen + LoRA setup [judgment] |

**Public data if my casual/formal pairs are too few:** GYAFC, 110k informal↔formal sentence pairs (Yahoo Answers) [8].
StyleRemix's DiSC covers 7 style axes [4]. Use these only to teach the generic *knob*, never as my voice.

## Recommendation [judgment]
1. **Now (no extra work):** tag every training chunk with its register, as planned in file 02. The default tag is `<email>` / semi-formal.
2. **Later, first version:** expose the tag as a flag, e.g. `slop2me --register casual input.txt`. This only works well if I have enough casual writing.
3. **Later, slider version:** separate register adapters plus a mix weight (`--formality 0.3`).
4. **Experiment:** steering vectors, if tags turn out too all-or-nothing.

## How to explain this to someone
To let the tool write "more formal" or "more casual", the simplest trick is to label every piece of training writing with its style ("this is an email", "this is a text message"). The model learns what each label means, so you can later just pick the label you want. Fancier options let you slide smoothly between styles, by blending two separately trained add-ons or nudging the model's internals in a "more casual" direction. Those can come later, once the basic version works.

## Sources
1. Sennrich, Haddow & Birch, Controlling Politeness in NMT via Side Constraints (NAACL 2016): https://aclanthology.org/N16-1005/
2. Keskar et al., CTRL: A Conditional Transformer Language Model for Controllable Generation (2019): https://arxiv.org/abs/1909.05858
3. TinyStyler (EMNLP Findings 2024): https://arxiv.org/abs/2406.15586
4. StyleRemix (EMNLP 2024): https://aclanthology.org/2024.emnlp-main.241
5. Continuous Language Model Interpolation for Dynamic and Controllable Text Generation (2024): https://arxiv.org/abs/2404.07117
6. Konen et al., Style Vectors for Steering Generative LLMs (Findings EACL 2024): https://aclanthology.org/2024.findings-eacl.52
7. Controlling Chat Style in Language Models via Single-Direction Editing (2026): https://arxiv.org/abs/2603.03324
8. Rao & Tetreault, GYAFC formality corpus (NAACL 2018): https://aclanthology.org/N18-1012/ · data: https://github.com/raosudha89/GYAFC-corpus
