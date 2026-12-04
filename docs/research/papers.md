# Reading list: every paper used in the research

Updated 2026-12-04. Each entry has: **About** (1 line), **Found** (2 lines), **For us** (1 line).
"For us" is my judgment. Papers marked ⭐ are the ones most worth reading yourself.
Sections: A = closest to our project, B = small-model methods, C = bigger models (beyond the Pi),
D = background and pitfalls.

---

## A. Closest to our project

**⭐ 1. Small Is Enough / InMyStyle (2026)**: https://arxiv.org/abs/2607.29238 · code: https://github.com/achak1987/inmystyle
- About: One author's 487 paragraphs are turned into "AI-shadow" versions by 3 local helper LLMs. LoRA adapters on Qwen2.5 0.5B/1.5B/3B/7B learn to turn them back.
- Found: Outputs read as much less AI-like ("AI tells" per paragraph fell from 11.7 to 1-3), and the overall score was flat from 0.5B to 7B.
  But the same-author score stayed at a coin flip (~0.52). LLM judges rated bigger models as more human (0.5B 6.2/10, 7B 4.5/10 AI-ness).
- For us: Nearly our exact plan. Copy their pair recipe (several helpers plus noise) and expect "more like Omar" to be the hard part.

**⭐ 2. Panza (ISTA/MIT, 2024-25)**: https://arxiv.org/abs/2407.10994 · code: https://github.com/IST-DASLab/PanzaMail
- About: A fully local email assistant. An LLM summarises each of your emails into an instruction, and an 8B model is fine-tuned to write the email back ("reverse instructions").
- Found: About 25 emails gave ~90% of the best score, with a plateau around 75-100. Fine-tuning beat prompting plus retrieval by a lot, and RoSA beat plain LoRA on style.
  In a human test, its fake emails were called "suspicious" only 28-32% of the time, versus 24% for real ones. Runs on a laptop CPU through llama.cpp/Ollama at ~16 tok/s.
- For us: Shows the whole private, local pipeline works end to end. Their data-size curve is a useful guide for file 02.

**3. Catch Me If You Can? Not Yet (EMNLP Findings 2025)**: https://arxiv.org/abs/2509.14543 · code: https://github.com/jaaack-wang/llms-implicit-writing-styles-imitation
- About: Tested whether GPT-4o, Gemini, DeepSeek-V3 and others can imitate ~400 everyday authors from just 5 example texts, using prompts only.
- Found: Email and news imitate reasonably well. Blogs and forum posts (casual writing) mostly fail.
  Authorship classifiers partly track *topic*, not style, so a same-author score can be fooled by shared subject matter.
- For us: Prompting a big model is not a shortcut for casual writing. Our same-author test must use samples on different topics.

---

## B. Methods that work on small models

**⭐ 4. TinyStyler (EMNLP Findings 2024)**: https://arxiv.org/abs/2406.15586 · model: https://huggingface.co/tinystyler/tinystyler
- About: An 800M T5 model learns to rebuild a text from its paraphrase plus a "style fingerprint" vector (Wegmann style embedding). Swap in your fingerprint to restyle.
- Found: On imitating a specific author it beat GPT-4 (Joint 0.40-0.48 vs 0.30-0.33).
  GPT-4 still won on plain formal/casual rewriting.
- For us: Proof that a sub-1B model can imitate a person. Feeding a style vector is an alternative or add-on to per-person LoRA.

**5. STYLL: Can Non-Famous Authors Be Imitated? (2022-24)**: https://arxiv.org/abs/2212.08986
- About: No training. Paraphrase the target's posts to neutral, have an LLM list their style traits, then prompt with (neutral to original) example pairs.
- Found: Best method of its time with only 16 Reddit posts (~500 tokens) per author, and quality grew with model size (1.5B to 7B).
  It hallucinated details (invented URLs) and lost some meaning.
- For us: Introduced the standard test setup (Away/Towards/Sim/Joint) we can reuse. Also a no-training baseline to compare against.

**6. ASTRAPOP (2024)**: https://arxiv.org/abs/2403.08043 · code (MIT): https://github.com/isi-nlp/ASTRAPOP
- About: Train LLaMA-2-7B + LoRA on (GPT-3.5 neutral paraphrase to original) pairs, then reinforcement learning rewarded by the LUAR same-author score.
- Found: Beat STYLL and STRAP on combined score (Joint 0.50 vs 0.44).
  Rewarding style alone made outputs collapse to empty or very short text, so they added a length penalty.
- For us: If plain LoRA doesn't sound enough like Omar, a same-author reward (DPO) is the documented next step, with a length guard.

**7. STRAP: Style Transfer via Paraphrasing (EMNLP 2020)**: https://aclanthology.org/2020.emnlp-main.55 · site: https://style.cs.umass.edu/
- About: The original "inverse paraphrase" paper: paraphrase stylish text to neutral, then train a model per style to go back.
- Found: Worked across 11 styles with no hand-made pairs.
  Showed common style-transfer metrics are easy to game (e.g. by copying the input).
- For us: The ancestor of our pair trick. The warning about gameable metrics applies directly to our eval.

**8. STEER (EMNLP Findings 2023)**: https://aclanthology.org/2023.findings-emnlp.506
- About: Generates its own style-transfer pairs with a "product of experts" decoder, then refines with reinforcement learning.
- Found: A model 226x smaller than GPT-3 175B beat it on general style transfer.
  Built for many styles, not one person.
- For us: More evidence small specialised models beat big general ones. Less directly useful than 4-6.

**9. StyleRemix (EMNLP 2024)**: https://aclanthology.org/2024.emnlp-main.241 · code: https://github.com/jfisher52/StyleRemix
- About: One LoRA per style "knob" (length, formality, grade level, ...), mixed at inference, aimed at *hiding* who wrote a text.
- Found: Beat larger LLMs at disguising authors while staying readable.
  Releases DiSC, a set of pairs along 7 style axes.
- For us: The model to copy for the "Later" formal/casual control (file 05).

**10. StyleTunedLM (CMU, 2024)**: https://arxiv.org/abs/2409.04574
- About: Plain LoRA on Llama-2-7B, trained on one author's text with no pairs. Names are masked so they aren't memorised.
- Found: Fine-tuning beat 5- and 10-shot prompting. Style scores dropped steeply below ~28k tokens of training text (35% of 80k).
  Masking names stopped the model reproducing them, with no style cost.
- For us: A data-size curve and the name-masking trick for our cleaning step.

---

## C. Bigger models: what you gain off the Pi

**⭐ 11. Readers Prefer AI Trained on Copyrighted Books (2025-26)**: https://arxiv.org/abs/2510.13939
- About: Fine-tuned GPT-4o on each of 30 famous authors' complete works (0.9M-11M tokens each) and pitted it against MFA-trained writers imitating the same authors.
- Found: Prompting alone lost badly to the human writers. Fine-tuning flipped it: experts preferred the AI on style fidelity 8x more often (odds ratio 8.16).
  Detectors flagged prompted output 91-97% of the time but fine-tuned output only 0-3%. Cost about $81 per author.
- For us: The upper bound. A big model fine-tuned on lots of one person's text can beat skilled humans. Omar has far less text, though.

**12. Comparing RAG and PEFT for personalization (Salemi & Zamani, 2024)**: https://arxiv.org/abs/2409.09510
- About: On the LaMP benchmark with an 11B model, compared retrieval (pasting the user's own past texts into the prompt) against per-user LoRA.
- Found: Retrieval +14.9%, LoRA +1.1%, both together +16.0%.
  LoRA helped more the more data a user had, so retrieval is better for users with little data.
- For us: Retrieval (show the model a few of Omar's most similar passages at rewrite time) is cheap to add on top of LoRA. Worth testing in Phase 5.

**13. LaMP and LongLaMP benchmarks (2023-24)**: https://arxiv.org/abs/2304.11406 · https://arxiv.org/abs/2407.11016
- About: Public benchmarks for "write like this user" tasks (emails, reviews, titles), short and long form.
- Found: Personalising with the user's own past texts improves output (about +23% on LaMP, +30-47% ROUGE on LongLaMP).
  Most results use mid-sized models (FlanT5, ~3-11B).
- For us: A ready-made public test bed if we want to compare methods without touching Omar's data.

**⭐ 14. Base Models Look Human To AI Detectors (CMU, 2026)**: https://arxiv.org/abs/2605.19516
- About: Compared base models (pretrained only) with chat/instruct versions of the same Llama-3 and Qwen-3 models, 0.6B to 70B, against GPTZero and Pangram.
- Found: Base-model text was judged human (Llama-3-8B: 97-99% human), while its instruct twin was not (17-30%).
  A follow-up found this weaker in smaller models (https://arxiv.org/abs/2609.31876).
- For us: Suggests fine-tuning from a *base* model, not the Instruct one, may give less "AI voice". An easy Phase 5 experiment.

**15. Do LLMs Write Like Humans? (PNAS 2025)**: https://arxiv.org/abs/2410.16107
- About: Measured 66 grammar features in human text versus six LLMs (GPT-4o, Llama 3 base and instruct, ...).
- Found: Instruction-tuned models overuse present-participle clauses (2-5x) and nouns made from verbs (1.5-2x), and love words like "tapestry" (150x).
  Base models were closer to humans, so the "AI style" comes mostly from instruction tuning.
- For us: A concrete list of AI-style features for our rule-based "AI pattern" scorer.

---

## D. Background and pitfalls

**16. DAMAGE: humanizer audit (Pangram Labs, 2025)**: https://arxiv.org/abs/2501.03437
- About: Tested ~19 commercial "humanizer" tools (Undetectable AI, StealthGPT, WriteHuman, ...) and built a detector robust to them.
- Found: "All humanizers tend to degrade the quality of the original text": typos, wrong synonyms, fake citations.
  They cut GPTZero's detection from 99.7% to 60%, but a detector trained on humanized text still caught 98%.
- For us: What *not* to build. Our aim is Omar's voice and kept meaning; beating detectors is only a side effect.

**17. Tagged Back-Translation (Caswell et al., 2019)**: https://arxiv.org/abs/1906.06442
- About: In machine translation, added a tag to machine-made training inputs so the model knows which ones are synthetic.
- Found: The tag alone gave gains as large as fancier noise tricks.
  It stops the model learning the generator's artifacts as if they were real.
- For us: A one-line idea to try if our model learns to "undo the helper model" instead of writing like Omar.

---

Seen but not read (couldn't extract): **AuthorMix (2026)**, per-author adapters mixed layer by layer:
https://arxiv.org/abs/2603.23069

## How to explain this to someone
These 17 papers fall into four groups. A few did nearly our exact project with small models. Some invented the tricks we're using, like blurring someone's writing and teaching a model to un-blur it. Some show what happens with much bigger models: a big model fine-tuned on an author's books out-wrote trained human writers. And some warn about traps, like tools that dodge AI detectors but wreck the text. The big lesson: removing the "AI feel" is easy, sounding like one specific person is the hard part, and more of your own writing plus a model trained (not just prompted) is what gets you there.
