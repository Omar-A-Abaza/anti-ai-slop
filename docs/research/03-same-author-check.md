# 03: Same-author check: scoring whether a text "sounds like me"

Researched 2026-12-07. "[judgment]" marks my opinion rather than a source. All papers are also in `papers.md`.
This becomes our **main automatic test** (GOAL.md: "style similarity to held-out samples of my writing").

## Terms used below
- **Authorship verification (AV):** given two texts (or a text and a pile of someone's writing), decide "same author or not?"
- **Authorship attribution (AA):** given a text and several candidate authors, pick who wrote it.
- **Style embedding:** a model that turns a text into a list of numbers (a vector), trained so texts by the same person land close together *whatever they're about*. "Close" is usually measured by **cosine similarity** (1 = same direction, 0 = unrelated).
- **Content / topic leakage:** the main weakness of style embeddings. They partly learn "same topic" instead of "same writer", because people tend to write about the same things [5][6].
- **Stylometry:** classic, countable style features: function words ("the", "but", "just"), character n-grams (every 3-4-letter sequence, which captures spelling, punctuation and word endings), sentence length.
- **Burrows' Delta:** the best-known stylometry method. It compares how often each author uses the ~100-500 most common words.
- **AUC:** a score for how well a test separates two groups. 1.0 is perfect, 0.5 is a coin flip.

## The candidates

| Tool | How it works (one line) | Size | License | CPU on Pi? | Strengths / weaknesses |
|---|---|---|---|---|---|
| **LUAR-MUD / LUAR-CRUD** [1][2] | Reads a *batch* of one author's texts (an "episode") and outputs one 512-number fingerprint for the author | 82.5M params (~330 MB) | Apache-2.0 | Yes, small | **#1 overall on STEB 2026** (score 50.8; AV 76.5; retrieval 75.7-77.6) [3]. Standard judge in STYLL, TinyStyler and ASTRAPOP [file 01], so our numbers compare to theirs. Trained on Reddit. Needs `trust_remote_code` (custom code from the model repo runs locally). Tracks topic more than CISR/StyleDistance. |
| **STAR** [4] | RoBERTa-large trained with contrastive loss on 4.5M texts from 70k authors | ~355M (~1.4 GB) | Not stated on card; check before use | Yes, but ~3x slower and heavier | Tied #1 on STEB (50.8; best AV 77.5). STEB suggests it for **genre/register** shifts [3]. |
| **StyleDistance** [7] | RoBERTa-base trained on LLM-made paraphrase pairs that differ *only* in style (40 features) | ~125M (0.1B, bf16) | MIT | Yes, small | Built to ignore content. STEB #4 overall (49.3), best on "order alignment" (44.0 vs LUAR 20.8) and style definitions [3]. In a 2025 style-eval study it beat BLEU/ROUGE on telling styles apart (0.926) [8]. Weaker at author retrieval (49.6). Easy to use (sentence-transformers, one text at a time). |
| **Wegmann Style-Embedding (CISR)** [5] | RoBERTa-base trained on same/different-author pairs with *topic controlled* (both texts from the same conversation) | ~125M (~500 MB) | Not stated on card (check repo) | Yes, small | Content-independent. STEB 45.6 overall, **best on the "hard AV" subset (65.6)** [3]. Older than StyleDistance from the same line of work. |
| **Classic stylometry: char 1-4-gram TF-IDF + function words** (scikit-learn) | Count character patterns and common words, compare by cosine or a small classifier | KBs | BSD (sklearn) | Yes, instant | The **PAN 2022 cross-register baseline (char 4-grams) beat all neural entries** on overall score [9]. In the 2025 eval study, n-gram metrics were "unexpectedly strong" [8]. STEB: TF-IDF n-grams 41.5, ahead of every semantic embedder except E5 [3]. Already in our draft plan. |
| **faststylometry** (Burrows' Delta) [10] | Delta distance plus a calibrated "same author" probability | pip library | MIT | Yes, instant | Interpretable classic. Best for longer texts (Eder: thousands of words [file 02]). |
| **General Impostors (in R `stylo`)** [11] | Repeatedly asks "is this closer to me than to random other authors?" using random feature subsets | R package | GPL | Yes | Strong classic AV method, but it's R, not Python. Reference only. |
| General sentence embeddings (all-mpnet, E5, Qwen3-Embedding) | Built for *meaning*, not style | 100M-8B | various | — | **Bad at style** (STEB: Qwen3-Embedding-8B scored 34.7, below plain TF-IDF) [3]. Use only for "meaning kept", never "sounds like me". |
| LLM-as-judge ("does this sound like the reference?") | Ask a big LLM to compare | — | — | No (local small LLMs) | GPT-4.1 was the best single metric (0.815) [8], but small judges (3B-8B) were *at or below random* [8]. A local judge on the Pi won't work. A cloud judge means sending my text out, so it's off by default. |

PAN shared tasks: PAN 2022 (cross-register AV) is the closest match, covered in file 02 [9]. Its winner's system isn't packaged for reuse. PAN 2025-26 moved to *AI-text* detection ("LLM detection is fundamentally an authorship verification problem") [12], so that goes in file 04.

## Recommendation [judgment]
- **Primary: LUAR-MUD.** It's top on the independent 2026 benchmark, small (82.5M) and Apache-2.0. It handles "this text vs a *pile* of my writing" natively, which is exactly our setup, and the published style-transfer papers report it, so our numbers are comparable.
- **Backup / second opinion: StyleDistance.** It's MIT, small and simple to use, and designed to ignore topic, which covers LUAR's weak spot. If LUAR and StyleDistance disagree, the output probably matches my *topic*, not my *style*.
- **Always alongside: classic stylometry** (char n-gram TF-IDF + function-word rates). It costs nothing, is easy to explain, and was surprisingly hard to beat in PAN 2022.
- **Try once: STAR.** If register mix-ups show up, test it against LUAR on my validation data. It's heavier and the license is unclear.
- All three main picks run fine on the Pi CPU. They're 80-125M models, about 5-15x smaller than the rewriting model itself. [judgment, not benchmarked]

## How to use it as an eval metric [judgment, built from the sources]
1. **My profile:** embed a fixed set of my *training-split* chunks (e.g. 50-100, semi-formal register). Never use test documents for the profile.
2. **Sanity check first:** before trusting the metric, check it can tell *my real held-out writing* from *other people's similar writing*. The public **Enron email corpus** is a good "impostor" set because it's the same semi-formal email register. Report the AUC. If it's near 0.5 on my data, the metric is useless for me and we lean on stylometry and my own reads. PAN 2022 shows this can happen [9].
3. **Score each test example:** compute similarity to my profile for the *AI input*, the *model output*, and the *real original I wrote*. Report the **"gap closed"**: (output − input) / (original − input). 0% means no change, 100% means as close to me as the real thing.
4. **Impostor test:** rank the output against the impostor texts. "What % of outputs are judged closer to me than most impostors?"
5. **Controls:**
   - Compare texts of similar length, since short texts score worse [8].
   - Keep the profile topic-varied, because AA partly tracks topic [file 01, #3].
   - Report LUAR and StyleDistance side by side.
   - Copying the input can't fool it, because the input *is* the AI text.
6. **Guard against gaming:** if we later train with this score as a reward (the ASTRAPOP idea, file 01), keep a *different* scorer for evaluation. Otherwise the model learns to fool the judge.

## Downloads this would need (each needs my OK)
- `rrivera1849/LUAR-MUD` (~330 MB) and `StyleDistance/styledistance` (~250-500 MB) from Hugging Face.
- Enron email corpus subset for impostors (public; the full set is ~400 MB compressed).
- Python: `sentence-transformers`, `scikit-learn` (likely already planned), optionally `faststylometry`.

## How to explain this to someone
To check automatically whether the model's output "sounds like me", we use a small AI model that turns any text into a kind of style fingerprint, trained so the same person's writing gets similar fingerprints whatever the topic. We compare the fingerprint of the output with a fingerprint built from my real writing, and measure how much closer the output got than the AI text we started from. Since these tools can be fooled by topic, we use two different fingerprint models plus old-fashioned word counting, and first check they can actually tell me apart from strangers' emails. If they can't, my own "yeah, that's me" stays the real test.

## Sources
1. LUAR: Learning Universal Authorship Representations (EMNLP 2021): https://aclanthology.org/2021.emnlp-main.70 · code (Apache-2.0): https://github.com/llnl/luar
2. LUAR-MUD model card: https://huggingface.co/rrivera1849/LUAR-MUD · LUAR-CRUD: https://huggingface.co/rrivera1849/LUAR-CRUD
3. STEB: Style Text Embedding Benchmark (EMNLP 2026): https://arxiv.org/abs/2606.31741
4. STAR (Huertas-Tato et al. 2023): https://arxiv.org/abs/2310.11081 · model: https://huggingface.co/AIDA-UPM/star
5. Wegmann et al., Same Author or Just Same Topic? (RepL4NLP 2022): https://aclanthology.org/2022.repl4nlp-1.26 · model: https://huggingface.co/AnnaWegmann/Style-Embedding · code: https://github.com/nlpsoc/Style-Embeddings
6. Catch Me If You Can? Not Yet (topic confound in AA): https://arxiv.org/abs/2509.14543
7. StyleDistance (NAACL 2025): https://aclanthology.org/2025.naacl-long.436 · model (MIT): https://huggingface.co/StyleDistance/styledistance
8. Evaluating Style-Personalized Text Generation: Challenges and Directions (2025): https://arxiv.org/abs/2508.06374
9. PAN 2022 AV (cross-register): https://pan.webis.de/clef22/pan22-web/author-identification.html · overview: https://research.aston.ac.uk/en/publications/overview-of-the-authorship-verification-task-at-pan-2022/
10. faststylometry (MIT): https://github.com/fastdatascience/faststylometry
11. General Impostors in R stylo (Eder, 2018 post): https://groups.google.com/g/computationalstylistics/c/ZnM2rUfKo8Q
12. PAN 2025 Voight-Kampff Generative AI Detection: https://pan.webis.de/clef25/pan25-web/generated-content-analysis.html
