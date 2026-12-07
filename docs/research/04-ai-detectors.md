# 04: AI detectors: the secondary metric

Researched 2026-12-07. "[judgment]" marks my opinion rather than a source. All papers are also in `papers.md`.
GOAL.md: detectors rating the output as human is a *secondary* metric, not the target.
**Nothing has been sent to any service.** This file only lays out options.

## Terms used below
- **AI-text detector:** a tool that outputs "how likely is this AI-written?"
- **Perplexity:** how *surprised* a language model is by a text. AI text tends to be unsurprising (low perplexity), because models pick likely words. Many detectors are built on this.
- **Zero-shot detector:** uses an ordinary language model's perplexity-style scores, with no training on "AI vs human" examples (Binoculars, Fast-DetectGPT).
- **Trained classifier:** a model (often RoBERTa) trained on labelled AI and human texts. Fast, but often fails on AI models it wasn't trained on.
- **False positive (FP):** human text wrongly flagged as AI. **TPR @ 5% FPR:** the share of AI text caught when the threshold is set so only 5% of human text is wrongly flagged (the RAID convention [1]).

## Part A: local detectors (run on the Pi, nothing leaves the machine)

| Detector | How it works (one line) | Models / size | License | Pi CPU? | Reliability notes |
|---|---|---|---|---|---|
| **Binoculars** [2][3] | Compares a text's perplexity under one model with how surprising one model finds the *other* model's predictions. AI text scores low on both | Default: Falcon-7B + Falcon-7B-Instruct (two 7B models). Any pair sharing a tokenizer can be plugged in | BSD-3 | Not with 7B pairs (~28 GB fp32). **Yes with a small pair** like Qwen2.5-0.5B base + Instruct (~4 GB fp32) [judgment] | Best detector at low false-positive rates on RAID [1]. Paper: very low FP on news, essays, creative writing [2]. Fell to 28% TPR on humanized text [5]. **No published results with sub-1B pairs**, so we'd have to calibrate it ourselves. |
| **Fast-DetectGPT** [4] | Checks whether each word the text used is "more typical than typical" for a scoring model. AI text sits at the peak | Demo: gpt-neo-2.7B. Best: Llama-3-8B pair. Any causal LM works | MIT | Yes with a small model (one pass of a 0.5-1.5B model per text) | AUROC 0.93 on ChatGPT/GPT-4 text with surrogate models [4]. 340x faster than original DetectGPT. |
| **"Smaller is better" finding** [6] | Same curvature idea, testing which *scoring* model size works best | OPT-125M: AUC 0.81 on ChatGPT text; GPT-J-6B: **0.45** | — | Great news for the Pi | Small, generic models are better *universal* detectors than big ones. Supports using a 0.5B scorer. |
| **RoBERTa classifiers** (OpenAI RoBERTa, RADAR, Fakespot, SuperAnnotate, Desklib) [7][8][9] | Trained to label AI vs human | 125-355M | Mixed (RADAR: non-commercial) | Yes, fast | **Generalise poorly.** OpenAI's was built for GPT-2. RADAR caught only 3-5% of AI essays at 5% FPR [5]. A 2026 independent test put several near coin-flip on unseen data (AUROC 0.50-0.65) [9]. Cheap extra signal at most. |
| **Rule-based AI-pattern score** (already in our plan) | Counts known AI habits: "delve", "tapestry", em-dash runs, "not only X but Y", participle-clause density, nominalisations | stdlib | ours | Instant | Interpretable. Feature list backed by Reinhart et al. (PNAS 2025) [10]. Doesn't claim to be a detector, just "how many AI tells". |

## Part B: online detectors (would need my OK, not used yet)

| Service | Free programmatic use? | Storage / training on your text | Reliability |
|---|---|---|---|
| **Sapling** [11][12] | **Yes, free API trial:** 50,000 chars/day, 250,000 chars/month, no card. Trial expires (docs say 1 month). Paid: $0.005 per 1,000 chars | **Per-request `zero_retention: true`** means text "is not cached or stored". Otherwise detection cache is cleared after 3 days. No training statement found | Middling in independent reviews (not in the NBER study) |
| **Pangram** [13][14] | No free API. The 7-day trial excludes API credits. **$0.05 per 100 words** | "Submissions … are **not used to train** our AI." Stored while account is active, deleted within 30 days of account closure. Deletable from history | **Most accurate in the NBER 2025 study:** false positives ~0%, misses 2-4% [15]. Robust to humanizers (DAMAGE is their paper [5]) |
| **GPTZero** [16] | Free *web* plan: 10,000 words/month. **API is paid** (plans from ~$45/month per third-party sources) | Privacy page is vague: "retained for as long as needed", SOC2/GDPR. Full policy not read | NBER: FP <1%, misses ~0-2% [15]. Caught 60% of humanized text [5] |
| **ZeroGPT** | Free web box (15,000 chars). API pricing not read | Policy not read | No independent evidence found. Skip [judgment] |
| **Copyleaks** | Pages blocked our reader (403) | Unknown | Not evaluated. Skip for now |

## How reliable are detectors, generally?
- **Good on plain AI text, shakier on edited text.** Commercial tools had under 1% false positives in a 2025 NBER study [15]. Multiple systems hit 99% on *known* generators in the RAID shared task, but that doesn't carry over to unseen ones [1].
- **Biased against simple, plain writing.** Seven detectors flagged **61% of non-native students' TOEFL essays** as AI, but almost none of US 8th-graders' essays [17]. Low-vocabulary, predictable writing has low perplexity and looks "AI". **So my own real text may score partly AI.** We have to measure that first.
- **Short texts are unreliable** (under ~50 words) [15]. Score chunks of 150+ words.
- **Fine-tuned / base-model text looks human.** GPT-4o fine-tuned on an author was flagged 0-3% of the time vs 91-97% when prompted [18]. Base-model text passes too [19]. That's encouraging for our approach.
- **Detection is basically authorship verification** (PAN 2025-26 framing [20]): "does this match the AI's fingerprint?" vs file 03's "does this match mine?"

## My idea: only send "AI-in, model-out" text, the same fixed set each time
This works, and it's the safest way to use an online detector. [judgment, building on the sources]
1. **Fixed probe set:** we make ~20 *AI-generated* texts on neutral topics (~200 words each, ~4,000 words / ~24,000 characters total). None of my writing goes in.
2. **Send once:** the raw AI probes, as a baseline (pure AI text, no privacy cost).
3. **Send per model version:** the model's rewrites of those same 20 probes. They contain my *style* but none of my *content*. The same inputs every time make versions directly comparable.
4. **Never send:** my originals, training pairs, or rewrites of text derived from mine.
5. **Before sending, check outputs automatically** for leaked names/places (masked names from file 02 showing up, or anything memorised from training). Hold back any output that fails.
6. **Budget:** one run ≈ 24k characters, so Sapling's free trial (50k/day) covers a run a day, and ~10 runs/month fit the 250k monthly limit. Use `zero_retention: true`. Optionally a Pangram cross-check: ≈ 4,000 words ≈ **$2 per run**, not used for training.
- **The remaining privacy cost:** the vendor briefly sees 20 short texts *in my style*. With Sapling zero-retention they're not stored. A style alone can't easily identify someone without a reference sample to match against, but it isn't zero.

## Recommendation [judgment]
- **Main secondary metric: local, on the Pi.** Fast-DetectGPT (MIT) with a small scoring model (Qwen2.5-0.5B base). It's one model and fast, and backed by "smaller is better" [6]. Binoculars (BSD-3) with a Qwen2.5-0.5B base + Instruct pair as the second local opinion. Plus our rule-based AI-pattern count.
- **Calibrate before trusting:** score (a) my real held-out text and Enron emails (human), and (b) real ChatGPT/Claude text (AI). Set thresholds at 5% FPR [1]. If my real writing already scores "AI", report detector numbers *relative to my own baseline*.
  - Caveat: our rewriter is also Qwen-based, which could skew Qwen-based detectors. So also try a different-family scorer (e.g. a small OPT or Llama) [judgment].
- **Optional online check (needs my OK):** my fixed-probe protocol above with **Sapling (free, zero-retention)**. Add **Pangram** (~$2/run, most accurate) only for milestone models, if you're willing to pay.
- **Report:** % of outputs judged human, next to the raw AI inputs and my real text. Never optimise the model *against* a detector (that's what humanizers do, and quality drops [5]).

## How to explain this to someone
AI detectors guess whether text was written by a machine, mostly by checking how predictable the words are. We can run free ones on the Pi itself, using small models, which research says work as well as or better than big ones, so nothing leaves the machine. Online detectors are more accurate, so the plan is to optionally send them only a fixed set of 20 AI-written test passages after our model rewrites them: they carry my style but none of my real writing, and one service can be told not to store anything. Detectors also wrongly flag plain human writing, so we first check how they score my real writing and compare against that.

## Sources
1. RAID benchmark (ACL 2024): https://arxiv.org/abs/2405.07940 · leaderboard/code: https://github.com/liamdugan/raid · GenAI detection task 3 (2025): https://arxiv.org/abs/2501.08913
2. Binoculars (ICML 2024): https://arxiv.org/abs/2401.12070
3. Binoculars code (BSD-3): https://github.com/ahans30/Binoculars
4. Fast-DetectGPT (ICLR 2024): https://arxiv.org/abs/2310.05130 · code (MIT): https://github.com/baoguangsheng/fast-detect-gpt
5. DAMAGE (humanizers vs detectors): https://arxiv.org/abs/2501.03437
6. Smaller Language Models are Better Machine-Generated Text Detectors (EACL 2024): https://arxiv.org/abs/2305.09859
7. OpenAI RoBERTa detector: https://huggingface.co/openai-community/roberta-base-openai-detector
8. RADAR (NeurIPS 2023): https://arxiv.org/abs/2307.03838 · model: https://huggingface.co/TrustSafeAI/RADAR-Vicuna-7B
9. Evaluating AI-text detectors on Kazakh (2026, independent test of public detectors): https://arxiv.org/abs/2610.15870
10. Reinhart et al., Do LLMs write like humans? (PNAS 2025): https://arxiv.org/abs/2410.16107
11. Sapling API pricing and trial limits: https://sapling.ai/docs/api/pricing/ · rate limits: https://sapling.ai/docs/rate_limits/
12. Sapling data handling: https://sapling.ai/docs/data/
13. Pangram privacy: https://www.pangram.com/data-privacy · https://www.pangram.com/privacy-policy
14. Pangram pricing: https://www.pangram.com/pricing
15. Jabarian & Imas, Artificial Writing and Automated Detection (NBER WP 34223, 2025): https://www.nber.org/papers/w34223 · summary: https://www.chicagobooth.edu/review/2025/december/do-ai-detectors-work-well-enough-trust
16. GPTZero privacy & security: https://gptzero.me/privacy-and-security · pricing: https://gptzero.me/pricing
17. Liang et al., GPT detectors are biased against non-native English writers (Patterns 2023): https://arxiv.org/abs/2304.02819
18. Readers Prefer AI Trained on Copyrighted Books: https://arxiv.org/abs/2510.13939
19. Base Models Look Human To AI Detectors (2026): https://arxiv.org/abs/2605.19516
20. PAN 2025 Voight-Kampff AI detection: https://pan.webis.de/clef25/pan25-web/generated-content-analysis.html
