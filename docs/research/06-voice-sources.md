# 06: Where to get the text for the first 4 voices

Researched 2026-12-31. Word counts are **estimates** until we download and count. "[judgment]" marks my opinion.
Target per voice: ~100k clean words for the "how many words" experiments (5k-100k); everything beyond that is spare.

## Summary

| Voice | Era | Legal status | Main source | Est. own words | Effort |
|---|---|---|---|---|---|
| Theodore Roosevelt | 1880s-1919 | Public domain everywhere | Project Gutenberg, Wikisource | 2M+ | Easy |
| Antonin Scalia | 1986-2016 | Public domain (court opinions) | CourtListener API (Free Law Project) | 2-4M | Medium (strip citations) |
| Roger Ebert | 1967-2013 | **Copyrighted** (Ebert Digital / rogerebert.com) | rogerebert.com archive | 4-7M | Medium (scrape politely, check terms) |
| Ronald Reagan | 1982-1989 | Public domain (presidential works) | Reagan Library radio addresses; American Presidency Project | ~230k (radio) + millions (other speeches) | Easy |
| Aaron Swartz | 2002-2012 | Open license CC BY-NC-SA 4.0 | aaronsw.com blog archive; book PDF | 300-500k (est.) | Easy |
| ~~Roger Ebert~~ | dropped 2026-12-31 (copyrighted, replaced by Swartz) | | | | |
| ~~Charles Krauthammer~~ | dropped 2026-12-31 (copyrighted, replaced by Reagan) | | | | |

All four have far more than 100k words, so data volume is not the risk. Cleaning and legal care are.

## 1. Theodore Roosevelt
- **Where:** Project Gutenberg author page lists dozens of his books: *An Autobiography*, *The Naval War of 1812*, *The Winning of the West*, *The Rough Riders*, *African Game Trails*, *Americanism*, and *Roosevelt in the Kansas City Star: War-time Editorials* (actual newspaper writing). Wikisource has *The Works of Theodore Roosevelt* (14-18 volumes). The Theodore Roosevelt Center points to HathiTrust/Gutenberg for most of his published work.
- **Cleaning:** drop anthologies that list him as one author among many (e.g. *The Oxford Book of American Essays*), co-authored books, Gutenberg headers/footers, footnotes, and quoted letters/documents by others. Prefer his essays, editorials and histories over hunting narratives for the "formal" voice [judgment].
- **Download size:** tens of MB of plain text.

## 2. Antonin Scalia (replaced 2026-12-31 by Ruth Bader Ginsburg: same source and method, CourtListener API, author = Ginsburg; Supreme Court 1993-2020, plus D.C. Circuit 1980-1993 if more text is needed)
- **Where:** CourtListener (Free Law Project) has every Supreme Court opinion with text, via REST API and quarterly bulk files. The full bulk opinions file is **far too big for the Pi's disk** (it covers all US courts), so use the **REST API filtered to the Supreme Court and to Scalia as author** (needs a free API token). Backup: Harvard's Caselaw Access Project joined to the Supreme Court Database's authorship field (1791-2011).
- **Amount:** he wrote ~20+ opinions per term for ~30 terms (e.g. 23 in OT2013, the most on the Court), and SCOTUSblog noted he produced more pages than any colleague. ~600-900 opinions in total [estimate].
- **Cleaning:** keep only opinions where he is the author (majority, concurrence, dissent); remove citations ("512 U.S. 1, 5 (1994)"), footnote markers, syllabi, and quoted statutes and lower-court text. Joint opinions he co-signed with others don't count.
- **Caveat:** clerks drafted some text; he was known for heavy personal editing.

## 3. Roger Ebert
- **Where:** rogerebert.com archives his Chicago Sun-Times reviews, essays ("Great Movies") and journal posts. No ready-made dataset exists on Kaggle or Hugging Face; a student project scraped 9,000+ reviews, and an npm package (`eberts-api`) fetches reviews from the site, so it's scrapable.
- **Amount:** Metacritic lists ~5,500 reviews by him; scraped totals reach 9,000+. At ~700-900 words each: 4-7M words.
- **Legal:** copyrighted. **Read the full rogerebert.com terms of use before scraping** (the search only showed part of it). Scrape slowly (1 request every few seconds), keep the raw text on the Pi only, never publish it in the repo. Training-only use, no name on the public website until checked (decision.md).
- **Cleaning:** the site also hosts other critics; keep only pieces with Ebert as the byline. Remove star ratings, cast lists, and comments.

## 6. Aaron Swartz (added 2026-12-31, replaces Ebert)
- **Where:** his blog *Raw Thought*, full archive at aaronsw.com/weblog/fullarchive (posts ~2002-2012). Book edition *Raw Thought, Raw Nerve* (Discovery Publisher, 2014/2016) as a backup copy: https://www.discoverypublisher.com/site/wp-content/uploads/2016/10/Aaron-Swartz_Raw-Thought_Raw-Nerve.pdf (also on the Internet Archive).
- **License:** the book states "Copyright © Aaron Swartz, under BY-NC-SA 4.0 license as stated by Dr Sean B. Palmer" (his literary executor). Confirm on the blog itself; aaronsw.com refused our fetcher on 2026-12-31 (TLS error), so try the Internet Archive copy.
- **Amount:** estimate 300-500k words, to be counted.
- **Cleaning:** drop quoted text from others, reader comments, link-only posts, code.

## 5. Ronald Reagan (added 2026-12-31)
- **Where:** Reagan Presidential Library (reaganlibrary.gov) publishes his speeches, including ~330 Saturday radio addresses (1982-1989); the UCSB American Presidency Project has the Public Papers of the Presidents. Presidential speeches are US government works, so public domain.
- **Amount:** ~330 radio addresses x ~700 words = ~230k words. If more is needed, add other speeches and remarks (prefer informal ones to keep the conversational voice).
- **Cleaning:** drop audience reactions ("[Applause]"), intros by others, and Q&A by reporters. Speechwriters helped; Reagan edited heavily.

## 4. Charles Krauthammer (dropped: copyrighted, replaced by Reagan; kept for reference)
- **Where:** no single complete free archive found. Options:
  - Syndication sites that reprinted his Washington Post column: Townhall author pages (dated listings, at least 2009-2010 seen), Las Vegas Review-Journal opinion pages, and other papers.
  - Washington Post's own archive (paywalled).
  - Books (buy legally): *Things That Matter* (2013), *The Point of It All* (2018, posthumous), *Cutting Edges* (1985). Plus older essays in TIME and The New Republic (newrepublic.com has an author page).
- **Amount:** a weekly column for ~34 years is ~1,700 columns x ~800 words, so ~1.4M words if we could get all of it. Even a few hundred columns from Townhall would pass 100k.
- **Legal:** copyrighted, same rule as Ebert. Check each site's terms before scraping.
- **Cleaning:** dedupe (the same column appears on many sites under different headlines), drop editor's notes and reader comments.

## Downloads this will need (owner approval first)
1. Roosevelt: Gutenberg/Wikisource plain-text files (small).
2. Scalia: CourtListener API key (free sign-up) + API pulls (a few hundred MB at most).
3. Ebert: a polite scraper of rogerebert.com (tens of MB of text).
4. Reagan: radio address texts from the Reagan Library / American Presidency Project (small).

## Open questions
- Ebert: the owner chose non-commercial use with credit (decision.md). Still read the rogerebert.com terms before collecting.
- Which Roosevelt works count as "formal" (histories/essays/editorials) vs. hunting/travel narratives?

## How to explain this to someone
All four writers left far more text than we need. Roosevelt and Scalia are free to use: Roosevelt's books are public domain, and court opinions can't be copyrighted. Ebert's reviews and Krauthammer's columns are still owned by their publishers, so we'd only use them to train experimental models, collected slowly and kept off the public repo. Most of the work is cleaning: keeping only each person's own words and removing citations, quotes and duplicates.

## Sources
- Gutenberg, Roosevelt author page: https://www.gutenberg.org/ebooks/author/729
- Wikisource, Theodore Roosevelt: https://en.wikisource.org/wiki/Author:Theodore_Roosevelt
- Theodore Roosevelt Center, writings: https://www.theodorerooseveltcenter.org/writing/
- TR Library, complete list of books: https://www.trlibrary.com/tr/books-and-writings/complete-list
- CourtListener bulk data: https://courtlistener.com/help/api/bulk-data/ · Supreme Court data: https://free.law/projects/supreme-court-data/ · case law API: https://www.courtlistener.com/help/api/rest/v4/case-law
- SCDB authorship joined to CAP text (1791-2011): https://zenodo.org/record/4344917
- SCOTUSblog OT2013 stat pack: https://scotusblog.com/2014/06/final-stat-pack-for-october-term-2013-and-key-takeaways-2
- Metacritic, Roger Ebert: https://legacy.prod.metacritic.com/critic/roger-ebert
- 9,000+ scraped Ebert reviews (student project): https://www.github.com/gabrielcs/movie-ratings-prediction · eberts-api: https://www.npmjs.com/package/eberts-api
- rogerebert.com terms of use: https://www.rogerebert.com/terms-of-use
- Krauthammer: https://en.wikipedia.org/wiki/Charles_Krauthammer · Townhall: https://townhall.com/author/CharlesKrauthammer · charleskrauthammer.com: https://www.charleskrauthammer.com/readcommentary · New Republic: https://newrepublic.com/authors/charles-krauthammer
