# Decisions: open questions + the current plan

- **Part 1: questions.** Write an answer on each **Answer:** line. Short is fine ("yes", "B", "not sure").
- **Part 2: the technical plan.** Updated once the answers are in.

Legend: ✅ answered · ⏳ needs an answer · 🔁 later

---

# Part 1: Questions

## Already answered

**1. ✅ Whose writing?** Public figures' published writing from before Nov 2022, preferably people who have died. Not the owner's writing. (2026-12-30)

**2. ✅ How many levels?** Four: essays/papers · news/formal blogs/speeches · casual tweets/blogs · emails. (2026-12-30)

**3. ✅ How many voices?** Two people per level, so 8 voices, mixing older and more recent writers. (2026-12-30)

**4. ✅ What does a website user pick?** Either a level or one of the available people. (2026-12-30)

**5. ✅ Where does training run?** Kaggle (free GPUs). (2026-12-30)

**6. ✅ The old "sounds like me" version?** Kept in the repo as a documented "personal mode" (one worked example, docs, model and settings), not on the website. (2026-12-30)

**7. ✅ Target hardware?** Runs on the Pi first; bigger hardware is a possible add-on. (2026-12-04)

**8. ✅ Paper list?** One list, `docs/research/papers.md`. (2026-12-04)

**9b. ✅ Which machine does what?** (2026-12-31) Heavy work (downloads, data, experiments, model conversion) moves to the owner's laptop by cloning the repo when the Pi's disk gets tight; training runs on Kaggle (or the laptop if it has an NVIDIA GPU, to be checked); **the Pi does the final hosting** (API + website + quantized models). Raw data is git-ignored, so the laptop re-runs the collection scripts in src/slop/data/.

**9a. ✅ First 4 voices (the formal-to-conversational side, old vs new).** (2026-12-31)
| Voice | Era | Style | Legal |
|---|---|---|---|
| **Theodore Roosevelt** | 1900s | Formal, old (history, essays) | Public domain |
| **Ruth Bader Ginsburg** | 1980-2020 | Formal, modern, plain (Supreme Court and D.C. Circuit opinions) | Public domain |
| **Aaron Swartz** | 2002-2012 | Semi-formal, opinionated blog (*Raw Thought*) | Open license CC BY-NC-SA 4.0 (non-commercial, credit by name, share the model under the same license). License stated in the book edition; still to confirm on the blog itself |
| **Ronald Reagan** | 1982-1989 | Conversational, spoken (Saturday radio addresses) | Public domain (presidential works) |

- **The website shows this table** so users know which style they are picking.
- Present Swartz respectfully: credit him and link to his original writing.
- Considered and dropped: Antonin Scalia (replaced by Ginsburg: more famous, plainer), Roger Ebert (copyrighted, replaced by Swartz), Charles Krauthammer (copyrighted, replaced by Reagan), modern NYT writers (copyrighted, the NYT sues over AI training), VOA (many writers), pre-1931 writers like Mencken and Lippmann (too old), Cory Doctorow (open license, but alive and an AI critic).
- Casual (tweets) and email levels come later.

---

## Needed before Phase 2

**9. ⏳ Which 8 people?** Shortlist below (to be checked in Phase 1b: how many of their own words exist, license, cleanup).
Mark the ones you want, or add others.

| Level | Candidate | Era | Dead? | Source | Notes |
|---|---|---|---|---|---|
| Essays / papers | Ralph Waldo Emerson or Mark Twain (essays) | 1800s | yes | Project Gutenberg (public domain) | Safe, lots of text, but very old-fashioned |
| Essays / papers | A prolific arXiv author with CC-BY papers | 2010s | either | arXiv (CC-BY only) | Modern academic voice; strip math, tables, references |
| News / formal / speeches | John F. Kennedy (speeches) | 1960s | yes | JFK Library (US government work, public domain) | Spoken, not written; speechwriters wrote much of it |
| News / formal / speeches | FDR fireside chats, or Mark Twain's journalism | 1930s / 1800s | yes | Public domain | Alternatives for a second formal voice |
| Casual | Norm Macdonald, Anthony Bourdain or Carrie Fisher (tweets) | 2010s | yes | Archived tweets | Getting tweets is the hard part (X API is paid; archives are patchy) |
| Casual | Donald Trump (tweets) | 2009-2021 | no | Trump Twitter Archive (~56k tweets) | Easy to get; living politician (see question 10) |
| Casual | Anonymous 2004 bloggers (Blog Authorship Corpus) | 2004 | n/a | Public research dataset | "Younger" casual voice, but no famous person; MySpace data was mostly lost in 2019 |
| Emails | Jeffrey Epstein | 2000s-2010s | yes | Emails released by the House Oversight Committee / DOJ (2025) | See question 10 |
| Emails | Hillary Clinton | 2009-2013 | no | State Dept FOIA release (~30k emails, public record) | Living politician; many emails are short forwards or written by aides |
| Emails | Ken Lay (Enron) | 2000-2001 | yes | Enron email corpus (public via FERC) | Dead public figure; corpus also has thousands of living employees, so keep only his messages |
| — | Kevin Hart | — | no | none | No public dataset and his tweets are copyrighted. Suggest skipping |

Answer:

**10. ⏳ Sensitive voices: Epstein, Clinton, Trump.** Nothing here is illegal to train on as a private experiment. The risks are about publishing them:
- **Epstein:** his emails mention victims and living people, so only his own sentences can be kept and names have to be removed. A public "Epstein voice" button may look bad on a portfolio site or in interviews, and some hosting or ad platforms may object. His own writing may also be mostly very short one-liners (to be checked).
- **Clinton / Trump:** both are living politicians. A tool that writes "in their voice" can be used for fake quotes and misinformation, and many platforms' rules ban impersonating real people.
- Options:
  - A) Train them as experiments but keep them off the public website.
  - B) Put them on the website with a clear "parody / style imitation" label and refuse prompts that look like fake statements.
  - C) Skip them.
- Recommended: A for now, and decide on B once we see the results.

Answer:

**11. ⏳ OK to download the evaluation tools and datasets in Phase 3-4?**
LUAR-MUD (~330 MB), StyleDistance (~250-500 MB), a small scoring model for local AI detectors (Qwen2.5-0.5B, ~1 GB), plus each voice's data (mostly small, from tens of MB to a few hundred MB). A full list with sizes comes before anything is downloaded.

Answer:

**12. ⏳ AI detectors: local only, or online too?** No private text is involved anymore, so sending outputs online is fine privacy-wise.
- A) Local only: Fast-DetectGPT + Binoculars on the Pi.
- B) A + Sapling's free API.
- C) B + Pangram (most accurate; ~$0.05 per 100 words, paid) for milestone models.

Recommended: B.

Answer:

**13. ⏳ Which AI tools should the "real input" test set come from?** (ChatGPT, Claude, Gemini, ...)
These are the AI texts we feed in to test the models. Using several makes the test fair.

Answer:

**14. ⏳ How long is OK to wait for one rewrite on the website?**
Estimate on the Pi: ~10-15 s (0.5B) to ~30 s (1.5B) for 200 words, one user at a time. A cloud server can come later if there are many users.

Answer:

**15. ⏳ Accept the plan changes D1-D9 in Part 2?** Answer "all", "none", or list them.

Answer:

---

## Later

**16. 🔁 Public API: open to anyone, or keys with a free quota?** (Phase 6)

Answer:

**17. 🔁 Where the website is hosted: the Pi behind a Cloudflare tunnel (like other projects), or a cloud server?** (Phase 6)

Answer:

---

# Part 2: Technical plan (draft)

## How training pairs are made (plain version)
For each real paragraph by a person (say, JFK), we need an "AI-sounding" version of the same
paragraph. The model learns: AI version in, real person's version out. Thousands of these AI
versions have to be written by some AI:
- **Free open models on Kaggle's GPUs** (e.g. Qwen2.5-7B, Llama-3.1-8B, Mistral-7B), in the same
  Kaggle sessions we train in. **Chosen**: free and fast, and using several models avoids
  learning one model's quirks.
- Not Claude (the API or a Claude subscription): Anthropic's terms restrict using Claude output to
  train other AI models, and the API costs money. Claude/ChatGPT text is still fine for the
  **test set** (testing only, no training).

## Model
- Base candidates: Qwen2.5-0.5B and 1.5B (Apache-2.0, run on the Pi at ~25 / ~10 tok/s at Q4_K_M,
  estimated), plus one other family for comparison in Phase 5.
- One shared base model and **one LoRA adapter per voice** (~10-40 MB each). llama.cpp can load an
  adapter per request, so the website needs only one model in RAM.
- Training: LoRA r=16 on Kaggle (free T4 GPUs, ~30 GPU-hours/week), early stopping on validation loss.

## Changes carried over from the Phase 1 research
| # | Change | Why |
|---|---|---|
| D1 | Make pairs with 2-3 different helper models, plus random noise edits | Stops the model learning one generator's quirks |
| D2 | A "real input" test set of genuine ChatGPT/Claude/Gemini texts | It's the real use case |
| D3 | Tag every chunk with its level and person; chunks of ~80-200 words; split by document; dedup | Gives level/person control |
| D4 | Phase 5 experiment: LoRA on the Qwen *base* model instead of Instruct | Base models sound less "AI" |
| D5 | Compare 0.5B vs 1.5B; small gaps were found in prior work | InMyStyle |
| D6 | Early stopping + a small learning-rate/epoch sweep | Results are sensitive to both |
| D7 | Style score = LUAR-MUD + StyleDistance + stylometry, vs held-out text of that person and impostors (other voices) | File 03 |
| D8 | Detectors: Fast-DetectGPT + Binoculars with small scoring models; drop the GPT-2-era RoBERTa detector | File 04 |
| D9 | Meaning score (all-MiniLM) is always reported next to the style score | It rewards copying the input |

## Experiments (Phase 5)
- **How many words:** train the same voice on 5k / 10k / 20k / 50k / 100k words; plot score vs words.
- **Which model:** 0.5B vs 1.5B vs another family; Instruct vs base.
- **Which level:** compare all 8 voices and 4 levels on the same metrics; older vs newer writers.

## Serving (Phase 6)
- Python API (FastAPI) + llama.cpp server, in Docker (arm64 images run on the Pi).
- Endpoints: `POST /rewrite {text, level | person}`, `GET /voices`.
- Website on top of the same API; API keys and rate limits for outside users.

## Eval tools
Rule-based AI-pattern score (no download), LUAR-MUD, StyleDistance, sklearn stylometry,
all-MiniLM-L6-v2 for meaning, Fast-DetectGPT and Binoculars for detection.
