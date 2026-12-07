# Reading list: every paper used in the research

Updated 2026-12-07 (files 01-05). Each entry has: **About** (1 line), **Found** (2 lines), **For us** (1 line).
"For us" is my judgment. Papers marked ⭐ are the ones most worth reading yourself.
Sections: A = closest to our project, B = small-model methods, C = bigger models (beyond the Pi),
D = background and pitfalls, E = data (file 02), F = same-author check (file 03), G = AI detectors (file 04), H = register control (file 05).

---

## A. Closest to our project

**⭐ 1. Small Is Enough / InMyStyle (2026)**: https://arxiv.org/abs/2607.29238 · code: https://github.com/achak1987/inmystyle
- About: One author's 487 paragraphs are turned into "AI-shadow" versions by 3 local helper LLMs. LoRA adapters on Qwen2.5 0.5B/1.5B/3B/7B learn to turn them back.
- Found: Outputs read as much less AI-like ("AI tells" per paragraph fell from 11.7 to 1-3), and the overall score was flat from 0.5B to 7B.
  But the same-author score stayed at a coin flip (~0.52). LLM judges rated bigger models as more human (0.5B 6.2/10, 7B 4.5/10 AI-ness).
- For us: Nearly our exact plan. Copy their pair recipe (several helpers plus noise) and expect "more like me" to be the hard part.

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
- For us: If plain LoRA doesn't sound enough like me, a same-author reward (DPO) is the documented next step, with a length guard.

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
- For us: The upper bound. A big model fine-tuned on lots of one person's text can beat skilled humans. I have far less text, though.

**12. Comparing RAG and PEFT for personalization (Salemi & Zamani, 2024)**: https://arxiv.org/abs/2409.09510
- About: On the LaMP benchmark with an 11B model, compared retrieval (pasting the user's own past texts into the prompt) against per-user LoRA.
- Found: Retrieval +14.9%, LoRA +1.1%, both together +16.0%.
  LoRA helped more the more data a user had, so retrieval is better for users with little data.
- For us: Retrieval (show the model a few of my most similar passages at rewrite time) is cheap to add on top of LoRA. Worth testing in Phase 5.

**13. LaMP and LongLaMP benchmarks (2023-24)**: https://arxiv.org/abs/2304.11406 · https://arxiv.org/abs/2407.11016
- About: Public benchmarks for "write like this user" tasks (emails, reviews, titles), short and long form.
- Found: Personalising with the user's own past texts improves output (about +23% on LaMP, +30-47% ROUGE on LongLaMP).
  Most results use mid-sized models (FlanT5, ~3-11B).
- For us: A ready-made public test bed if we want to compare methods without touching my data.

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
- For us: What *not* to build. Our aim is my voice and kept meaning; beating detectors is only a side effect.

**17. Tagged Back-Translation (Caswell et al., 2019)**: https://arxiv.org/abs/1906.06442
- About: In machine translation, added a tag to machine-made training inputs so the model knows which ones are synthetic.
- Found: The tag alone gave gains as large as fancier noise tricks.
  It stops the model learning the generator's artifacts as if they were real.
- For us: A one-line idea to try if our model learns to "undo the helper model" instead of writing like me.

---

## E. Data: how much, which registers, how to clean (file 02)

**18. Eder: "Does Size Matter?" (LLC 2015) and "Short Samples" (DH 2017)**: https://doi.org/10.1093/llc/fqt066 · https://dh2017.adho.org/abstracts/341/341.pdf
- About: Measured how many words of an author's text classic stylometry needs before it can reliably tell who wrote it.
- Found: About 5,000 words in the first study, with results "disastrous" under ~3,000.
  The 2017 follow-up got this under 2,000 words, but only for authors with a clear, strong style.
- For us: A floor. Below a few thousand words of my writing, even *measuring* my style is shaky, let alone training on it.

**19. LIMA: Less Is More for Alignment (Meta, NeurIPS 2023)**: https://arxiv.org/abs/2305.11206
- About: Fine-tuned a 65B model on only 1,000 hand-picked examples to see how much data teaches a model a response *style*.
- Found: It matched or beat GPT-4 in 43% of human comparisons. Knowledge comes from pretraining; fine-tuning mostly teaches *style/format*.
  Curating the 1,000 examples carefully was the hard, expensive part.
- For us: Supports our approach (LoRA mostly teaches style), and says a smaller, cleaner personal dataset beats a bigger messy one.

**⭐ 20. PAN 2022 Authorship Verification: cross-discourse-type** · task: https://pan.webis.de/clef22/pan22-web/author-identification.html · overview: https://research.aston.ac.uk/en/publications/overview-of-the-authorship-verification-task-at-pan-2022/
- About: A shared competition: given two texts in *different registers* (essay, email, text message, memo) from ~100 young adults, decide whether they share an author.
- Found: Very hard. The best AUC was ~0.60 (0.5 is a coin flip), and a simple character-4-gram baseline had the best overall score (0.60).
  Short messages were joined into blocks with a `<new>` marker, and names were masked.
- For us: Strong evidence that "essay me" and "texting me" look like different people to machines. Tag registers, and score style within a register.

**21. Kredens, Heini & Pezik: Cross-genre variation in 112 idiolects (IAFLL 2022)**: https://research.aston.ac.uk/en/publications/cross-genre-individual-variation-in-language-use-a-study-of-112-i
- About: 112 people each wrote ~10,000 words across six genres (emails, texts, essays, spoken interviews, ...). The authors checked whether each person's style stays stable.
- Found: "Very low levels of individual stability across genres."
  (Abstract only. The full paper wasn't available online.)
- For us: The same message as PAN 2022: mixing registers without labels will likely blur the voice.

**22. Grieve: register variation explains stylometric authorship analysis (CLLT 2023)**: https://research.birmingham.ac.uk/files/183727630/10.1515_cllt_2022_0040.pdf
- About: Argues that authorship methods work *because* each author writes in their own slightly different register.
- Found: On two newspaper columnists, the features that told them apart were the same ones that mark register differences.
  So "style" and "register" are closely linked, not separate things.
- For us: Theory behind the tagging idea. My voice is partly *which register choices I make*, so keep the register visible to the model.

**23. Wang: authorship identification under domain shift (2023)**: https://arxiv.org/abs/2310.00436
- About: A review of which style features still identify authors when the topic or genre changes.
- Found: Character n-grams and function words are robust across domains.
  Content words bring in topic bias and hurt cross-domain identification.
- For us: Tells us which features our own stylometry metric (file 03) should lean on: function words and character patterns, not vocabulary.

**24. Lee et al.: Deduplicating Training Data Makes Language Models Better (ACL 2022)**: https://arxiv.org/abs/2107.06499
- About: Measured how duplicated text in training data affects language models.
- Found: Removing duplicates cut verbatim copying of training text by 10x, with no loss in quality.
  All four datasets they checked had test text that also appeared in training, which inflates scores.
- For us: Dedupe my drafts and repeated messages, and split by document so test scores are honest.

**25. Multi-domain translation with domain tags (2022)**: https://arxiv.org/abs/2210.12727 (search summary only, not read)
- About: Compared ways to train one translation model on several domains, including putting a domain tag on each input.
- Found: Tagging methods were robust even when some domain labels were wrong or uncertain.
  With lots of data, single-domain fine-tuning was still strong.
- For us: Support for one model with register tags first. Separate adapters per register later if we have enough data.

---

## F. Same-author check: style embeddings and how to evaluate (file 03)

**26. LUAR: Learning Universal Authorship Representations (EMNLP 2021)**: https://aclanthology.org/2021.emnlp-main.70 · model: https://huggingface.co/rrivera1849/LUAR-MUD
- About: Trained a small model (82.5M) to turn a batch of one author's texts into a single "author fingerprint", tested across Reddit, Amazon reviews and fanfiction.
- Found: Fingerprints transferred surprisingly well between some domains, poorly between others.
  Became the standard authorship judge used by STYLL, TinyStyler and ASTRAPOP.
- For us: **Our primary same-author scorer.** Apache-2.0, small enough for the Pi, comparable with published work.

**⭐ 27. STEB: Style Text Embedding Benchmark (EMNLP 2026)**: https://arxiv.org/abs/2606.31741
- About: An independent benchmark of 40 models (style embedders, meaning embedders, BERT-type models, LLMs, classic stylometry) on 96 style datasets.
- Found: LUAR and STAR tied for best overall (~50.8), with StyleDistance 4th. No model wins everything.
  Meaning embedders are poor at style (Qwen3-Embedding-8B 34.7, below plain TF-IDF 41.5), and content-independence is still weak everywhere.
- For us: The evidence behind our pick (LUAR primary, StyleDistance backup) and against using meaning embeddings for style.

**28. StyleDistance (NAACL 2025)**: https://aclanthology.org/2025.naacl-long.436 · model: https://huggingface.co/StyleDistance/styledistance
- About: An LLM wrote near-identical paraphrase pairs differing in just one of 40 style features, used to train a style embedding that ignores content.
- Found: More content-independent than earlier style embeddings, and better on real-world style benchmarks.
  A multilingual version exists (mStyleDistance), but it ranks much lower on STEB.
- For us: **Our backup scorer.** It checks that the "sounds like me" score isn't just "is about my topics". MIT license.

**29. Wegmann et al.: Same Author or Just Same Topic? (RepL4NLP 2022)**: https://aclanthology.org/2022.repl4nlp-1.26 · model: https://huggingface.co/AnnaWegmann/Style-Embedding
- About: Showed authorship-trained embeddings learn topic as well as style, and fixed it by training on pairs from the same conversation (topic held constant). The result is called "CISR".
- Found: Topic control made the embeddings more about *how* people write than *what* they write about.
  On STEB 2026 it's best on the hardest authorship-verification subset (65.6).
- For us: Explains the topic trap in our metric. A third option if LUAR and StyleDistance disagree.

**30. STAR: supervised contrastive authorship transformer (2023)**: https://arxiv.org/abs/2310.11081 · model: https://huggingface.co/AIDA-UPM/star
- About: A RoBERTa-large model trained to pull together texts by the same author, using 4.5M texts from 70k authors.
- Found: Competitive zero-shot on PAN attribution tasks.
  On STEB 2026 it tied LUAR for #1, with the best authorship-verification score (77.5). Suggested for genre/register shifts.
- For us: A heavier alternative (~1.4 GB) to test if register mix-ups confuse LUAR. Check the license first.

**⭐ 31. Evaluating Style-Personalized Text Generation (2025)**: https://arxiv.org/abs/2508.06374
- About: Tested which metrics can tell which of two texts is closer in style to a reference: BLEU/ROUGE, style embeddings (Wegmann, StyleDistance) and LLM judges (3B to GPT-4.1).
- Found: GPT-4.1 was the best single judge (0.815), and a mix of metrics was best overall (0.821). Small LLM judges (3B-8B) were near random.
  Every metric got much worse on the hardest case (two LLM outputs for the same request), and short references (~90 words) hurt.
- For us: Use several metrics together, never trust a small local LLM as judge, and expect the scores to be noisy on short chunks.

**32. Attribution quality: style embeddings vs LLM judge (ICDM workshop 2025)**: https://arxiv.org/abs/2510.13898 (abstract only)
- About: Compared style embeddings against a GPT-4o judge at telling human continuations from GPT-4o / Llama-70B ones across 6 domains.
- Found: Embeddings won on GPT text (82% vs 68%), the judge was slightly ahead on Llama text (85% vs 81%).
  The judge did better on fiction and academic prose, embeddings on spoken and dialogue text.
- For us: More support for mixing metric types. Neither embeddings nor judges alone are enough.

Tools (not papers): **faststylometry** (Burrows' Delta, MIT): https://github.com/fastdatascience/faststylometry ·
**R stylo / General Impostors**: https://groups.google.com/g/computationalstylistics/c/ZnM2rUfKo8Q

---

## G. AI detectors (file 04)
(DAMAGE #16, Base Models Look Human #14 and Do LLMs Write Like Humans #15 also belong here.)

**33. Binoculars (ICML 2024)**: https://arxiv.org/abs/2401.12070 · code (BSD-3): https://github.com/ahans30/Binoculars
- About: A zero-shot detector that compares how surprising a text is to one model with how surprising one model finds another model's predictions.
- Found: Very low false-positive rates on news, essays and creative writing with two 7B Falcon models, and no training needed.
  On the RAID benchmark it was the best detector when false positives must be kept very low.
- For us: A strong local detector *if* it works with a small Qwen pair on the Pi. Untested at that size, so we calibrate it ourselves.

**34. Fast-DetectGPT (ICLR 2024)**: https://arxiv.org/abs/2310.05130 · code (MIT): https://github.com/baoguangsheng/fast-detect-gpt
- About: Checks whether a text's word choices are "more typical than typical" for a scoring model, which is the mark of machine text.
- Found: AUROC 0.93 on ChatGPT/GPT-4 text, 340x faster than the original DetectGPT.
  Works with any causal LM as scorer. Llama-3-8B is best, smaller ones still work.
- For us: **Our main local detector**: one small model, one pass per text, fine on the Pi.

**⭐ 35. Smaller Language Models are Better Machine-Generated Text Detectors (EACL 2024)**: https://arxiv.org/abs/2305.09859
- About: Tested which *scoring* model size works best for zero-shot detection of text from other models.
- Found: OPT-125M scored AUC 0.81 on ChatGPT text, while GPT-J-6B scored 0.45 (worse than a coin flip).
  Small, partly-trained models generalise best across generators.
- For us: The reason a Pi-sized detector is a reasonable choice, not a compromise.

**36. RAID: robust detector benchmark (ACL 2024)**: https://arxiv.org/abs/2405.07940 · https://github.com/liamdugan/raid
- About: A benchmark of 10M+ documents from 11 models, 8 domains and 11 attacks (paraphrasing, typos, ...), scored at a fixed 5% false-positive rate.
- Found: Few detectors work below 1% false positives, and Binoculars was best at low false-positive rates.
  In the 2025 shared task, systems hit 99% on *known* generators, which doesn't carry over to new ones.
- For us: Adopt their convention: set detector thresholds at 5% false positives on human text.

**⭐ 37. Jabarian & Imas: Artificial Writing and Automated Detection (NBER 2025)**: https://www.nber.org/papers/w34223
- About: An independent economics study of Pangram, GPTZero and Originality.ai, plus an open-source RoBERTa, on human and AI texts of varied length.
- Found: The commercial tools had under 1% false positives, Pangram ~0%. Missed AI: GPTZero 0-2%, Pangram 2-4%, Originality 10-40%.
  All degrade on passages under ~50 words. Pangram was also the cheapest.
- For us: If we ever pay for one online check, Pangram is the evidence-backed pick. Score 150+-word chunks only.

**38. Liang et al.: GPT detectors are biased against non-native English writers (Patterns 2023)**: https://arxiv.org/abs/2304.02819
- About: Ran 7 popular detectors on TOEFL essays by non-native writers and on US 8th-grade essays.
- Found: 61% of the TOEFL essays were wrongly flagged as AI, versus almost none of the native essays.
  The cause: plain, predictable wording has low perplexity, which detectors read as "AI".
- For us: Detectors can flag *my real writing*, so measure my own baseline first and report results relative to it.

**39. RADAR: adversarially trained detector (NeurIPS 2023)**: https://arxiv.org/abs/2307.03838 · model: https://huggingface.co/TrustSafeAI/RADAR-Vicuna-7B
- About: A RoBERTa detector trained in a "game" against a paraphraser that tries to fool it.
- Found: Claimed robustness to paraphrasing in the original paper.
  An independent test (DAMAGE) found it caught only 3-5% of AI essays at 5% false positives.
- For us: Skip. Example of a trained classifier that doesn't generalise.

**40. Evaluating AI-text detectors on Kazakh (2026)**: https://arxiv.org/abs/2610.15870
- About: An independent test of public open-source detectors (OpenAI RoBERTa, Fakespot, HC3, Desklib) on unseen data.
- Found: AUROC 0.50-0.65, near coin-flip for several. They rarely flag humans but miss most AI text.
  A different language, so English results may be better.
- For us: More evidence that off-the-shelf RoBERTa detectors are weak. Use zero-shot ones instead.

**41. PAN 2025 "Voight-Kampff" AI detection task**: https://pan.webis.de/clef25/pan25-web/generated-content-analysis.html
- About: A shared task on detecting AI text, including obfuscated text and human-AI co-written text. Baselines include Binoculars.
- Found: On mixed human-AI text the best system reached F1 0.65 (baseline 0.48), so co-written text is hard.
  Organisers frame AI detection as authorship verification ("is this the AI's style?").
- For us: Our output is *meant* to be AI-drafted and written in my style, exactly the hard mixed case for detectors.

---

## H. Register control: formal ↔ casual (file 05, for "Later")
(StyleRemix #9 and TinyStyler #4 also belong here.)

**42. Sennrich et al.: Controlling Politeness in NMT via Side Constraints (NAACL 2016)**: https://aclanthology.org/N16-1005/
- About: Added a "polite" or "informal" tag to translation training data so the system could be told which register to produce.
- Found: The tag reliably switched the output's politeness at run time.
  One of the earliest, simplest demonstrations of control tags.
- For us: The basis for tagging my chunks by register: free now, and gives a formal/casual switch later.

**43. CTRL: Conditional Transformer Language Model (Salesforce, 2019)**: https://arxiv.org/abs/1909.05858
- About: A 1.6B model trained with "control codes" (domain/style labels) at the start of every text.
- Found: Changing the control code changed the style and domain of the generated text.
  Showed control codes scale to many styles in one model.
- For us: Confirms one model plus several tags works. No need for one model per register at first.

**44. Continuous Language Model Interpolation (2024)**: https://arxiv.org/abs/2404.07117
- About: Fine-tuned small adapters at the two extremes of each attribute (e.g. very formal / very casual), then blended the weights.
- Found: Changing the blend weights gave predictable, smooth changes in each attribute.
  Several attributes could be mixed at once.
- For us: How a "formality slider" could work later: two register adapters plus a mix weight.

**45. Konen et al.: Style Vectors for Steering Generative LLMs (Findings EACL 2024)**: https://aclanthology.org/2024.findings-eacl.52
- About: Took the difference in a model's internal activations between styles and added it during generation, with no training.
- Found: Steered sentiment and emotion styles, and the strength was more adjustable than with prompting.
  A 2026 follow-up baked such directions into the weights and combined styles linearly (https://arxiv.org/abs/2603.03324).
- For us: A no-training experiment for later, if tags feel too all-or-nothing.

**46. GYAFC formality corpus (Rao & Tetreault, NAACL 2018)**: https://aclanthology.org/N18-1012/ · data: https://github.com/raosudha89/GYAFC-corpus
- About: 110k informal↔formal sentence pairs from Yahoo Answers, with benchmarks for formality transfer.
- Found: Became the standard formality-transfer benchmark (TinyStyler and others report on it).
  Pairs are single sentences from a Q&A forum.
- For us: Public backup data for teaching the formality *knob* if my own casual/formal text is thin. Never used as my voice.

---

Seen but not read (couldn't extract): **AuthorMix (2026)**, per-author adapters mixed layer by layer:
https://arxiv.org/abs/2603.23069

## How to explain this to someone
These 46 papers fall into eight groups. A few did nearly our exact project with small models. Some invented the tricks we're using, like blurring someone's writing and teaching a model to un-blur it. Some show what happens with much bigger models: a big model fine-tuned on an author's books out-wrote trained human writers. Some warn about traps, like tools that dodge AI detectors but wreck the text. And some cover the data: how much writing you need, and why your essay voice and your texting voice look like two different people to a machine. And some are about measuring: small "style fingerprint" models that score how much a text sounds like a given person. And some test AI detectors: how they work, how often they wrongly flag real people, and which ones can run on a small computer. The last few are about adding a formal/casual switch later. The big lesson: removing the "AI feel" is easy, sounding like one specific person is the hard part, and more of your own writing plus a model trained (not just prompted) is what gets you there.
