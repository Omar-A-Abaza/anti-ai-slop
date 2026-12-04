# 01: Prior work on rewriting text into one person's voice

Researched 2026-12-04. "[judgment]" marks my opinion rather than a source.

## Terms used below
- **Style transfer:** rewrite a text so the meaning stays but the *style* changes (formal to casual, or one author's voice to another's).
- **Authorship style transfer:** the target style is one specific person.
- **Parallel data:** pairs of (same meaning, style A) and (same meaning, style B). It almost never exists for one person, so people *make* it ("pseudo-parallel" or "synthetic" pairs).
- **LoRA (Low-Rank Adaptation):** fine-tuning that freezes the model and trains two small extra matrices per layer, which adds about 0.1-1% new weights. It is cheap, the result is a small "adapter" file, and you can merge it back in.
- **In-context learning (ICL) / few-shot prompting:** no training. You paste examples of the target style into the prompt and ask the model to imitate them.
- **Style embedding / authorship embedding:** a model that turns a text into a vector so texts by the same author land close together (LUAR, Wegmann et al.; details in file 03).
- **Away / Towards / Sim / Joint:** the standard authorship-transfer scores. *Away* measures how far the output moved from the source author. *Towards* measures how close it got to the target author (both are measured with a style embedding). *Sim* measures whether the meaning was kept. *Joint* combines the three.

## The papers and projects

| Work | Idea (one line) | Model size | Data per person | Evaluation | What worked |
|---|---|---|---|---|---|
| **InMyStyle / "Small Is Enough"** (2026) [1] | Local helper LLMs rewrite the user's paragraphs into "AI-shadow" versions. A per-user LoRA learns AI-shadow to original. | Qwen2.5-Instruct 0.5B / 1.5B / 3B / 7B | 1 user, 487 paragraphs (~290 words each, ~140k words), giving 1,461 pairs | Char n-gram authorship classifier, BERTScore (meaning), count of "AI tells", 5 LLM judges rating AI-ness. No human eval. | **Our exact setup.** Output read as less AI-like (judged AI-ness 6.85 to 5.34 on a 0-10 scale), and "AI tells" fell from 11.7 to about 1-2.7 per paragraph. **But the same-author score stayed near a coin flip (0.51-0.53).** The overall score was flat from 0.5B to 7B, though LLM judges thought bigger models sounded more human (0.5B: 6.24, 7B: 4.45). |
| **Panza** (ISTA/MIT, 2024-25) [2] | Fully local email assistant. An LLM turns each of your emails into a short instruction ("reverse instructions"), then the model is fine-tuned to write the email back. | Llama-3-8B, Mistral-7B, Phi-3-mini (3.8B) | 150-740 emails per user. **About 25 emails gave ~90% of max BLEU, and the score plateaued at ~75-100.** | BLEU, ROUGE, MAUVE (closeness of output to real text). Human studies: recognising the person, and "is this suspicious?" | Fine-tuning beat prompting plus retrieval by a lot. RoSA and full fine-tuning beat plain LoRA on style. In human tests, fakes were judged "suspicious" 28-32% of the time versus 24% for genuine emails. Runs on a laptop CPU through llama.cpp/Ollama at ~16 tok/s. |
| **STYLL** (Patel et al., 2022-24) [3] | No training. (1) Paraphrase the target's posts into neutral text, (2) have an LLM list style words for the target, (3) prompt with (neutral to original) example pairs, then rewrite. | GPT-3 6.7B, BLOOM 7.1B. Quality rises with size. | **16 Reddit posts (~500 tokens)** | Away/Towards/Sim/Joint, using the UAR (LUAR) embedding and Mutual Implication Score for meaning. Human check. | Best baseline at the time (Joint 0.29-0.40). Weak spots: hallucinated details, and some meaning loss. |
| **TinyStyler** (Horvitz et al., EMNLP-F 2024) [4] | Small T5 is trained to rebuild a text from its paraphrase *plus the author's style embedding*. To restyle, swap in the target author's embedding. | **800M** (T5) | Any number of target examples, averaged into one embedding | Same Away/Towards/Sim/Joint setup as STYLL | **A small model beat GPT-4 on authorship transfer** (Joint 0.40-0.48 vs 0.30-0.33). GPT-4 still won on formal/casual. The model is public on Hugging Face. |
| **ASTRAPOP** (Liu, Agarwal, May, 2024) [5] | Step 1: train on pseudo-pairs (GPT-3.5 paraphrase to original). Step 2: reinforcement learning (PPO/DPO/CPO) rewarded by the LUAR same-author score. | LLaMA-2-7B + LoRA (r16) | 16 posts per author at test time | Towards/Away/SBERT/Joint using LUAR | Best Joint score (0.50 vs STYLL 0.44). **Reward-only training made outputs collapse to empty or very short text**, so they added a length penalty. Code is MIT. |
| **STEER** (Hallinan et al., EMNLP-F 2023) [6] | Generates its own pairs with a "product of experts" decoder, then refines with reinforcement learning. | GPT-2-large size (~0.8B) | Many-style, not one person | Style/meaning/fluency | Beat GPT-3 175B on general style transfer while being 226x smaller. |
| **StyleRemix** (Fisher et al., EMNLP 2024) [7] | One LoRA per style axis (length, formality, grade level, ...). They are mixed at inference to *hide* an author. | Llama-3-8B and smaller | n/a (the goal is obfuscation) | Automatic plus human | Interpretable "knobs". Relevant to our later register control (file 05). |
| **StyleTunedLM** (CMU, 2024) [8] | Plain LoRA on one author's text (next-word prediction). Masks names so they aren't memorised. | Llama-2-7B | Up to 80k tokens. **Style score fell sharply below ~35% of that (~28k tokens).** | Author classifier, style-embedding cosine, linguistic stats | Fine-tuning beat 5/10-shot prompting. Masking names stopped the model copying them. |
| **"Catch Me If You Can? Not Yet"** (Wang et al., EMNLP-F 2025) [9] | Tested whether big LLMs (GPT-4o, Gemini, DeepSeek-V3 ...) can imitate ~400 everyday authors from 5 examples. | Frontier models | 5 examples | Authorship attribution/verification models, LIWC, GPTZero | **Prompting alone is not enough for informal writing.** Email and news imitate well, but blogs and forum posts don't. AA accuracy also partly tracks *topic*, not style. |
| **"Humanizer" tools** (DAMAGE audit, 2025) [10] | Commercial tools (Undetectable AI, StealthGPT, WriteHuman, ...) paraphrase AI text to dodge detectors. | Unknown | None: nothing is personal | Qualitative faithfulness plus detector tests | "**All humanizers tend to degrade the quality of the original text**": typos, wrong synonyms, made-up citations. They fool some detectors (GPTZero 99.7% to 60% detection) but not ones trained on humanized text. None aim at a specific person's voice. |

Also seen but not read: **AuthorMix** (2026), per-author adapters mixed layer by layer [11]. The PDF/HTML could not be extracted.

## Does the "make Omar's text AI-like, then reverse it" trick have a name?
Yes. It's the oldest trick in style transfer, under several names:
- **Back-translation** (machine translation): translate real target-language text *into* the source language with a machine, then train on (machine source to real target). The real side is always the *output*, which is why it works: the model learns to produce real text.
- **Inverse paraphrasing / STRAP** (Krishna et al. 2020) [12]: paraphrase stylish text to neutral, then train a per-style model to go back. STYLL, TinyStyler and ASTRAPOP all build on this.
- **Reverse instructions** (Panza [2]) and **AI-shadow pairs** (InMyStyle [1]) are the same idea with "instruction" or "AI-style rewrite" as the input side.

**Track record:** good. It is the standard way to get pairs when none exist, and every working system above uses some form of it.

**Pitfalls reported:**
1. **The model learns to undo the generator, not to write like you.** If every input comes from one helper model, the system learns that model's quirks. InMyStyle used 3 different helpers plus random "AI-tell" and noise operators for this reason [1]. In translation, *tagging* synthetic data helps the model separate artifacts from signal [13]. [judgment] Real ChatGPT/Claude output looks different from a small local helper's, so our pairs should use several generators and prompts, and we must test on *real* AI text, not just held-out pairs.
2. **Copying instead of restyling.** If the AI version is close to the original, the cheapest solution is "copy the input and change a few words". Meaning metrics like BERTScore then *reward* this [1]. Krishna et al. showed style-transfer metrics are easy to game this way [12].
3. **Meaning drift / hallucination.** STYLL invented URLs and details [3]. ASTRAPOP's reward-driven training lowered meaning scores [5].
4. **Length collapse** when optimising a style score alone [5].
5. **Training is touchy.** Panza found PEFT "highly sensitive to learning rate and number of epochs" [2]. StyleTunedLM saw signs of memorisation (perfect 1.0 scores) [8].
6. **The same-author score barely moves.** InMyStyle's biggest finding: text became "less AI" much more easily than it became "more Omar" [1].

## What this means for us [judgment]
- The draft plan (Qwen2.5-1.5B + LoRA on AI-ified pairs) is **the same design as InMyStyle**, which validates it. Their result suggests 0.5B may be nearly as good as 1.5B on automatic scores, but sounds less human to judges. That supports training both and comparing.
- The likely weak point is "sounds like Omar", not "sounds less AI". Ideas from the papers that target it: an authorship-embedding reward or reranking (TinyStyler, ASTRAPOP), more varied pair generators, and masking names.
- Panza's "~25-100 samples is enough" and StyleTunedLM's "style collapses below ~28k tokens" disagree. They measured different things (email BLEU vs author classifier), and file 02 digs into this.

## How to explain this to someone
People have been trying to make a computer "write like a particular person" for years. The common trick is to take that person's real writing, have a machine blur it into bland generic text, then teach a model to turn the bland version back into the real one. The model learns the person's habits that way. A 2026 paper did almost exactly our project with the same small models. It found removing the "AI feel" is easy, but making the text truly recognisable as one person is much harder. Small models can do surprisingly well, sometimes better than GPT-4, if they're trained for the job rather than just prompted.

## Sources
1. InMyStyle, "Small Is Enough: Per-User Style Rewriting of AI-Edited Text via LoRA Adapters" (2026): https://arxiv.org/abs/2607.29238 (code: https://github.com/achak1987/inmystyle)
2. Panza (2024-25): https://arxiv.org/abs/2407.10994 (code: https://github.com/IST-DASLab/PanzaMail)
3. STYLL: https://arxiv.org/abs/2212.08986
4. TinyStyler: https://aclanthology.org/2024.findings-emnlp.781/ (model: https://huggingface.co/tinystyler/tinystyler)
5. ASTRAPOP: https://arxiv.org/abs/2403.08043 (code: https://github.com/isi-nlp/ASTRAPOP)
6. STEER: https://aclanthology.org/2023.findings-emnlp.506
7. StyleRemix: https://aclanthology.org/2024.emnlp-main.241 (code: https://github.com/jfisher52/StyleRemix)
8. StyleTunedLM: https://arxiv.org/abs/2409.04574
9. Catch Me If You Can? Not Yet: https://arxiv.org/abs/2509.14543
10. DAMAGE (humanizer audit): https://arxiv.org/abs/2501.03437
11. AuthorMix (not read): https://arxiv.org/abs/2603.23069
12. STRAP, Krishna et al. 2020: https://aclanthology.org/2020.emnlp-main.55 (site: https://style.cs.umass.edu/)
13. Tagged back-translation, Caswell et al. 2019: https://arxiv.org/abs/1906.06442
