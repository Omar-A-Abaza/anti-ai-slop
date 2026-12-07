# 02: Data: how much of my writing, what kind, and how to prepare it

Researched 2026-12-04. "[judgment]" marks my opinion rather than a source. Numbers in [brackets] point to
the source list at the bottom; every paper is also in `papers.md`.

## Terms used below
- **Register:** the "mode" you write in for a situation: a college essay, a work email and a text to a friend are three registers.
- **Idiolect:** one person's own version of a language, the habits that are "just how you write".
- **Stylometry:** measuring style with countable features (word lengths, function words like "the/of/but", punctuation, character patterns).
- **Function words:** small grammar words (the, of, and, but, just, so). People use them without thinking, which makes them one of the most reliable style fingerprints.
- **Chunk:** one training example. It is a slice of my text (a paragraph, an email, a group of texts) paired with its "AI-ified" version.
- **Train / validation / test split:** *train* is what the model learns from; *validation* is checked during training to pick settings and stop before overfitting; *test* is locked away and used once at the end.
- **Overfitting / memorisation:** the model learns to repeat its training text instead of learning the *style*. It's a big risk with small personal datasets.
- **Data leakage:** the same or near-same text ends up in both train and test, so scores look better than they really are.

## 1. How much writing is needed?

| Source | What they measured | Amount that worked |
|---|---|---|
| Eder, stylometry [1][2] | Words needed before an author's style is *recognisable* by statistics | ~5,000 words (older estimate); <2,000 if the author has a strong style |
| Panza [3] | Email assistant fine-tuned per user | ~25 emails gave 90% of max score; plateau at ~75-100 emails |
| StyleTunedLM [4] | LoRA on one author, style classifier | Fine at 56k-80k tokens; **dropped sharply at ~28k tokens and below** |
| InMyStyle [5] | Our exact setup (AI-shadow to original) | 487 paragraphs (~140k words), 1,461 pairs. Even this barely moved the same-author score |
| LIMA [6] | How many examples teach a model a *style/format* (65B model) | 1,000 carefully picked examples |
| Chakrabarty et al. [7] | Fine-tuned GPT-4o on famous authors | 0.9M-11M tokens per author (far beyond what one person has) |
| Salemi & Zamani [8] | LoRA vs retrieval per user | LoRA's benefit **grows with the amount of user data**; retrieval is better for small data |

**Takeaway [judgment]:** the sources measure different things, but they line up roughly like this:
- **Under ~10k words:** LoRA will probably memorise more than it learns. Retrieval (pasting similar passages of mine into the prompt) may beat training.
- **~20-50k words:** a workable first model (≈ 300-800 chunks of ~100-200 words). Expect "less AI" more than "clearly me".
- **100k+ words:** where the published systems sit. More data is the most reliable lever for "sounds like me".
- **Quality beats raw count** (LIMA [6]): 30k words that are clearly *my own voice* beat 100k words of group projects, forms and copied text.

## 2. Mixing registers: does it help or blur the voice?

**What the research says:**
- **A person's style changes a lot between registers.** In PAN 2022, systems had to tell whether an essay and a text message (or email, or memo) were by the same person. The best AUC was only ~0.60, where 0.5 is a coin flip, and a simple character-4-gram baseline had the best overall score [9][10]. A study of 112 people (~10k words each, across emails, texts, essays and speech) found "very low levels of individual stability across genres" [11].
- **But some habits do carry across:** function words and character patterns are the most robust cross-domain features, while content words carry topic and register, not identity [12]. Hedging words ("I think", "probably", "kind of") stayed stable across genres in a Spanish study [13].
- **Some say "style" is largely register.** Grieve argues that stylometry works partly because each author writes in their own slightly different register [14].
- **Casual writing is the hardest to imitate.** Big LLMs imitated people's emails and news reasonably well but failed on blogs and forum posts [15].
- **Tagging mixed data works in translation.** A 2022 multi-domain translation study found that a domain tag on each input lets one model handle several domains, and tolerates some wrong labels [16]. Separate per-domain models still win when data is plentiful.

**What this means for us [judgment]:**
- **Mixing without labels will probably blur the voice.** The model would average "essay me" and "text-message me" into something neither.
- **Recommended: keep everything, but tag every chunk with its register** (e.g. `<essay>`, `<email>`, `<casual>`). It costs nothing, lets the shared habits (function words, punctuation, phrasing) learn from all the data, and gives us the formal/casual switch for free later (file 05).
- **Pick the default register by what the inputs will be.** AI text is usually essay or email-like prose, so the main target is probably my *semi-formal* writing (essays, emails, longer messages). Text messages are useful as extra signal but are the furthest from the input.
- **Phase 5 experiment:** train on (a) the main register only and (b) all registers tagged, then compare on the same test set.

## 3. Cleaning steps

| Step | Why | Source |
|---|---|---|
| Remove text I didn't write: email reply chains, quotes, citations, copied prompts/assignment text, group-project parts | The model learns *everyone* in the file otherwise | [judgment]; PAN removed this kind of non-author content [9] |
| Mask names and personal details with tags (`<PERSON>`, `<PLACE>`) | Stops the model memorising and leaking names; style was unaffected in tests | StyleTunedLM [4]; PAN masked named entities [9] |
| Strip boilerplate: signatures, greetings templates, headers, URLs, timestamps | Repeated boilerplate gets memorised and dominates the loss | Lee et al. [17] |
| Remove exact and near-duplicates (drafts of the same essay, repeated messages) | Duplicates cause 10x more verbatim copying, and leak into test | Lee et al. [17] |
| **Group** short fragments instead of deleting them: join consecutive text messages from one conversation into a ~50-150-word block, marking breaks (PAN used a `<new>` marker) | Single texts are too short to carry style; grouped, they're usable | PAN 2022 [9] |
| Drop chunks under ~25 words after grouping | Nothing to learn from | [judgment] |
| **Keep** my typos, slang, capitalisation habits and punctuation quirks. Don't spell-check | These *are* the voice | [judgment] |
| Only stats leave `data/`: word counts per register, chunk counts, duplicate counts | Privacy rule in GOAL.md | Project rule |

## 4. Chunk size
- Published systems used ~150-300-word units: InMyStyle used ~290-word paragraphs [5], Panza whole emails [3], TinyStyler Reddit comments of 60+ tokens [18].
- Our draft uses `max_len 512` tokens for *input + output together*. That means each side should be ≤ ~180 words. **Recommend paragraph-level chunks of ~80-200 words**, split at paragraph boundaries, never mid-sentence. [judgment]
- Longer documents become several chunks. Those chunks must stay in the same split (next section).

## 5. Train / validation / test split
- **Split by document, not by chunk.** If paragraph 3 of an essay is in train and paragraph 4 is in test, test scores are inflated. InMyStyle grouped by source paragraph for this reason [5], and Lee et al. showed train-test overlap biases results [17].
- **Proposed [judgment]:** 80% train / 10% validation / 10% test, by document, with each register represented in each split.
- **Make the test set different in topic:** authorship scores partly track topic [15]. Pick test documents on subjects not in train, or the most *recent* writing (a time-based split also checks the model still fits me's current voice).
- **The test set is never trained on and never used for tuning.** It is used once per model comparison in Phase 4/5.
- **Separate "real input" set:** 20-50 pieces of *real* ChatGPT/Claude output on varied topics (none of my text in them). There's no "correct" answer for these, but they're the true use case and where my own read happens. It also catches the "learned to undo our helper model" problem from file 01.
- **Watch for overfitting:** small sets overfit quickly. Track validation loss every epoch and stop when it rises. Panza found results very sensitive to learning rate and epoch count [3].

## 6. Open questions (Phase 3)
1. Roughly how many words of each kind do you have (essays / emails / messages / other)? Counts only.
2. Which register should be the default output: your essay voice, email voice, or casual voice?
3. Is there writing you *don't* want it to learn from (old high-school writing, writing edited by others, writing already polished with AI)? AI-polished text is especially important to exclude.

## How to explain this to someone
To teach a computer to write like you, you need a decent pile of your own writing: a few dozen pages is a start, and more is clearly better. The research says people write very differently in a school essay versus a text to a friend, so if you dump it all in together the model may learn a blurry average. The fix is to label each piece ("this is an essay", "this is a text") so the model learns both your shared habits and when to use which voice. Before training you clean out anything you didn't write yourself, hide names, and lock away a test set of writing on different topics so you can honestly check whether it works.

## Sources
1. Eder, "Does size matter? Authorship attribution, small samples, big problem" (LLC 2015): https://doi.org/10.1093/llc/fqt066
2. Eder, "Short Samples in Authorship Attribution: A New Approach" (DH 2017): https://dh2017.adho.org/abstracts/341/341.pdf
3. Panza: https://arxiv.org/abs/2407.10994
4. StyleTunedLM: https://arxiv.org/abs/2409.04574
5. InMyStyle / Small Is Enough: https://arxiv.org/abs/2607.29238
6. LIMA: Less Is More for Alignment (NeurIPS 2023): https://arxiv.org/abs/2305.11206
7. Readers Prefer AI Trained on Copyrighted Books: https://arxiv.org/abs/2510.13939
8. Salemi & Zamani, RAG vs PEFT for personalization: https://arxiv.org/abs/2409.09510
9. PAN 2022 Authorship Verification task (cross-discourse-type): https://pan.webis.de/clef22/pan22-web/author-identification.html
10. Stamatatos et al., Overview of the AV task at PAN 2022: https://research.aston.ac.uk/en/publications/overview-of-the-authorship-verification-task-at-pan-2022/
11. Kredens, Heini & Pezik, "Cross-genre individual variation in language use: a study of 112 idiolects" (IAFLL 2022): https://research.aston.ac.uk/en/publications/cross-genre-individual-variation-in-language-use-a-study-of-112-i
12. Wang, authorship identification under domain shift: https://arxiv.org/abs/2310.00436
13. Spanish cross-genre idiolect study (epistemic modality), via search summary, not read: https://link.springer.com/article/10.1007/s11196-023-10056-5
14. Grieve, register variation and stylometric authorship analysis (CLLT 2023): https://research.birmingham.ac.uk/files/183727630/10.1515_cllt_2022_0040.pdf
15. Catch Me If You Can? Not Yet: https://arxiv.org/abs/2509.14543
16. Multi-domain translation with domain tags (2022), via search summary, not read: https://arxiv.org/abs/2210.12727
17. Lee et al., Deduplicating Training Data Makes Language Models Better: https://arxiv.org/abs/2107.06499
18. TinyStyler: https://arxiv.org/abs/2406.15586
