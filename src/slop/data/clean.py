"""Task 2: clean the raw text, chunk it, dedupe it, and split it train/validation/test.

Keeps only each person's own words (see the per-voice functions), then:
- splits each document into paragraph chunks of ~80-200 words (never mid-sentence),
- removes duplicate chunks (normalised text) within a voice,
- assigns whole documents to train/validation/test 80/10/10 by a seeded hash of the
  document id (fixed and stable when documents are added).

Output: data/processed/<voice>/{train,validation,test}.jsonl with records
  {"voice","doc_id","split","text","words","source","tag"}
plus data/processed/<voice>/docs.json (per-document word counts, raw and clean).

Run: ~/miniforge3/envs/anti-ai-slop/bin/python src/slop/data/clean.py [voice ...]
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PROCESSED, RAW, write_atomic  # noqa: E402

SEED = 1234
MIN_WORDS, MAX_WORDS = 80, 200
HARD_MAX = 300  # a single sentence longer than this is dropped rather than cut
SPLITS = (("train", 0.8), ("validation", 0.1), ("test", 0.1))


def words(s: str) -> int:
    return len(s.split())


# ---------------------------------------------------------------- HTML to paragraphs
class Paragraphs(HTMLParser):
    """Turn HTML into a list of paragraph strings, skipping unwanted elements."""
    BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "br", "tr", "dd", "dt",
             "center", "section", "article"}

    def __init__(self, skip_tags=(), skip_classes=()):
        super().__init__(convert_charrefs=True)
        self.skip_tags = set(skip_tags)
        self.skip_classes = set(skip_classes)
        self.stack: list[tuple[str, bool]] = []
        self.skip_depth = 0
        self.buf: list[str] = []
        self.paras: list[str] = []

    def _flush(self):
        t = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        if t:
            self.paras.append(t)
        self.buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = set((a.get("class") or "").split()) | {a.get("id") or ""}
        skip = tag in self.skip_tags or bool(classes & self.skip_classes)
        if tag in ("br", "img", "hr", "meta", "link", "input"):
            if tag in ("br", "hr") and not self.skip_depth:
                self._flush()
            return
        self.stack.append((tag, skip))
        if skip:
            self.skip_depth += 1
        if tag in self.BLOCK and not self.skip_depth:
            self._flush()

    def handle_endtag(self, tag):
        # pop to the matching tag (tolerate sloppy HTML)
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                for _, skip in self.stack[i:]:
                    if skip:
                        self.skip_depth -= 1
                del self.stack[i:]
                break
        if tag in self.BLOCK and not self.skip_depth:
            self._flush()

    def handle_data(self, data):
        if not self.skip_depth:
            self.buf.append(data)

    def close(self):
        super().close()
        self._flush()
        return self.paras


def html_paragraphs(src: str, skip_tags=(), skip_classes=()) -> list[str]:
    p = Paragraphs(skip_tags, skip_classes)
    p.feed(src)
    return p.close()


# ---------------------------------------------------------------- sentences and chunks
_ABBR = ["Mr", "Mrs", "Ms", "Dr", "St", "Gen", "Col", "Capt", "Lieut", "Gov", "Sen", "Rep", "Hon",
         "Rev", "Jr", "Sr", "No", "vs", "v", "U.S", "i.e", "e.g", "Adm", "Maj", "Sgt", "Ft", "Co",
         "Inc", "Art", "Ch", "pp", "p", "id", "Id", "cf", "Cf", "Oct", "Jan", "Feb", "Aug", "Sept",
         "Nov", "Dec", "Mt", "Prof", "Messrs", "Esq", "ft", "U.S.C", "Stat", "Supp", "Cir", "Ct", "J",
         "JJ", "Corp", "Ltd", "Bros", "Ave", "approx", "etc", "Ins", "Assn", "Bd", "Dept", "Dist",
         "Educ", "Fed", "Nat", "Mut", "Sav", "Am", "Univ", "Comm", "Mfg", "Elec", "Litig"]
# fixed-width negative lookbehinds: no sentence break after "Mr." etc. or a single initial
ABBR = "".join(rf"(?<!\b{re.escape(a)}\.)" for a in _ABBR) + r"(?<!\b[A-Z]\.)"
SENT_RE = re.compile(r"(?<=[.!?])" + ABBR + r"[\"'\u201d\u2019)\]]*\s+(?=[\"'\u201c\u2018(\[]?[A-Z0-9])")


def sentences(p: str) -> list[str]:
    out, start = [], 0
    for m in SENT_RE.finditer(p):
        out.append(p[start:m.end()].strip())
        start = m.end()
    out.append(p[start:].strip())
    return [s for s in out if s]


def chunk_doc(paras: list[str]) -> list[str]:
    """Pack paragraphs into ~80-200 word chunks without cutting sentences."""
    units: list[tuple[str, bool]] = []  # (text, starts_new_paragraph)
    for p in paras:
        if words(p) <= MAX_WORDS:
            units.append((p, True))
        else:
            for i, s in enumerate(sentences(p)):
                units.append((s, i == 0))
    chunks: list[str] = []
    cur: list[str] = []
    n = 0
    for text, newpara in units:
        w = words(text)
        if w > HARD_MAX:
            if n >= MIN_WORDS:
                chunks.append(" ".join(cur).replace(" \n\n ", "\n\n"))
            cur, n = [], 0
            continue
        if cur and n + w > MAX_WORDS:
            if n >= MIN_WORDS:
                chunks.append(" ".join(cur).replace(" \n\n ", "\n\n"))
                cur, n = [], 0
            elif n + w > HARD_MAX:
                cur, n = [], 0  # too-short leftover before a huge unit: drop
        if cur and newpara:
            cur.append("\n\n")
        cur.append(text)
        n += w
    if cur:
        tail = " ".join(cur).replace(" \n\n ", "\n\n").strip()
        if n >= MIN_WORDS:
            chunks.append(tail)
        elif chunks and words(chunks[-1]) + n <= 240:
            chunks[-1] = chunks[-1] + "\n\n" + tail
        elif n >= 40:
            chunks.append(tail)
    return [re.sub(r"[ \t]+", " ", c).strip() for c in chunks]


def norm_key(s: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", s.lower()))


# ---------------------------------------------------------------- Roosevelt
def strip_bracketed(text: str, opener: str) -> str:
    """Remove '[Footnote: ...]' style blocks, honouring nested brackets."""
    out, i = [], 0
    while True:
        j = text.find(opener, i)
        if j < 0:
            out.append(text[i:])
            break
        out.append(text[i:j])
        depth, k = 0, j
        while k < len(text):
            if text[k] == "[":
                depth += 1
            elif text[k] == "]":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        i = k + 1
    return "".join(out)


HEADING_START = re.compile(r"^(CHAPTER|Chapter|BOOK|PART|APPENDIX|INDEX|CONTENTS|PREFACE|"
                           r"INTRODUCTION|FOOTNOTES|ILLUSTRATIONS|NOTE|[IVXLC]+\.?\s|[IVXLC]+\.?$)")
# Sections skipped until the next chapter heading. Tables of contents and lists of
# illustrations are not skipped this way (essay books have no "CHAPTER" headings to
# resume at); their lines are dropped by the short-line / page-number filters instead.
SKIP_SECTION = re.compile(r"^\s*(APPENDIX|INDEX|FOOTNOTES|NOTES)\b", re.I)
RESUME_SECTION = re.compile(r"^\s*(CHAPTER|BOOK|PART)\b|^\s*[IVXLC]+\.?(\s|$)", re.I)


THIRD_PERSON = re.compile(r"\b(Mr\.|Colonel|Col\.|President|Governor|Theodore|Mrs\.)\s+Roosevelt\b|"
                          r"\bRoosevelt's\b|\bthe Colonel\b|\bT\. ?R\.", re.I)


def roosevelt_doc(raw: str) -> list[list[str]]:
    """Return a list of sections (each a list of clean paragraphs) for one book."""
    m1 = re.search(r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n", raw)
    m2 = re.search(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG", raw)
    body = raw[m1.end() if m1 else 0: m2.start() if m2 else len(raw)]
    body = body.replace("\r\n", "\n")
    body = strip_bracketed(body, "[Footnote")
    body = strip_bracketed(body, "[Illustration")
    body = strip_bracketed(body, "[Sidenote")
    raw_paras = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
    indented = sum(1 for p in raw_paras if all(l.startswith("  ") for l in p.split("\n") if l.strip()))
    use_indent = indented / max(1, len(raw_paras)) < 0.4
    has_chapters = bool(re.search(r"^\s*CHAPTER\b", body, re.M | re.I))
    subs: list[list[str]] = [[]]  # text between two headings
    skipping = False
    seen_prose = False
    for p in raw_paras:
        lines = [l for l in p.split("\n") if l.strip()]
        flat = re.sub(r"\s+", " ", p).strip()
        is_heading = len(lines) <= 2 and words(flat) <= 12 and not re.search(r"[.?!:;,]\"?$", flat) \
            or (flat.isupper() and words(flat) <= 20) or bool(re.match(r"^(CHAPTER|APPENDIX)\b", flat))
        if is_heading:
            if SKIP_SECTION.match(flat) and seen_prose:
                skipping = True  # appendix / index / notes: usually others' documents
            elif RESUME_SECTION.match(flat) or (not has_chapters and flat.isupper()
                                                and not SKIP_SECTION.match(flat)):
                skipping = False
            subs.append([])
            continue
        if skipping:
            continue
        if use_indent and all(l.startswith("  ") for l in lines):
            continue  # block quotes, verse, documents, tables of contents
        short = sum(1 for l in lines if len(l.strip()) < 45)
        if len(lines) >= 3 and short / len(lines) > 0.5:
            continue  # verse, lists, tables
        if re.search(r"\.{3,}\s*\d+\s*$|\s{3,}\d+\s*$", p, re.M) and words(flat) < 60:
            continue  # table of contents lines
        flat = re.sub(r"\[\d+\]|\[[A-Z]\]", "", flat)  # footnote markers
        flat = re.sub(r"^\[\d+\].*", "", flat)
        flat = re.sub(r"_([^_]+)_", r"\1", flat)  # italics markup
        flat = re.sub(r"\s+", " ", flat).strip()
        if not flat or words(flat) < 8 or not re.search(r"[.?!\"')]$", flat):
            continue
        alpha = sum(c.isalpha() for c in flat) / max(1, len(flat))
        if alpha < 0.7:
            continue  # tables, numbers
        if flat[0] in "\"\u201c" and flat.rstrip(".")[-1:] in "\"\u201d" and words(flat) > 50:
            continue  # long quotation by someone else
        if re.search(r"Project Gutenberg|gutenberg\.org|Transcriber|Produced by|e-?text", flat, re.I):
            continue
        seen_prose = True
        subs[-1].append(flat)
    # Drop parts written ABOUT him (editors' introductions, notes): a part that names
    # him in the third person in over a fifth of its paragraphs. Elsewhere, drop just
    # the paragraphs that do (usually quoted letters or reports by others).
    kept = []
    for sub in subs:
        hits = sum(1 for x in sub if THIRD_PERSON.search(x))
        if sub and hits > 0.2 * len(sub):
            continue
        kept.append([x for x in sub if not THIRD_PERSON.search(x)])
    # Merge parts into documents of ~1,500-6,000 words.
    sections: list[list[str]] = [[]]
    n = 0
    for sub in kept:
        if n >= 1500:
            sections.append([])
            n = 0
        for x in sub:
            sections[-1].append(x)
            n += words(x)
            if n >= 6000:
                sections.append([])
                n = 0
    return [s for s in sections if s]


def load_roosevelt():
    man = json.loads((RAW / "roosevelt" / "manifest.json").read_text())
    for key, it in man["items"].items():
        raw = (RAW / "roosevelt" / it["file"]).read_text(encoding="utf-8", errors="replace")
        for i, paras in enumerate(roosevelt_doc(raw)):
            yield {"doc_id": f"pg{key}-s{i:03d}", "group": f"pg{key}", "paras": paras,
                   "source": it["page"], "tag": it.get("tag", "other"), "title": it["title"],
                   "raw_words": words(raw) if i == 0 else 0}


# ---------------------------------------------------------------- Reagan
def load_reagan():
    man = json.loads((RAW / "reagan" / "manifest.json").read_text())
    for slug, it in man["items"].items():
        src = (RAW / "reagan" / it["file"]).read_text(encoding="utf-8")
        paras = []
        reagan_speaking = True  # speaker turns: "The President." vs "Mrs. Reagan." / "Q."
        for p in html_paragraphs(src, skip_tags=("table", "script", "style")):
            p = re.sub(r"\s+", " ", p).strip()
            if not p:
                continue
            if re.match(r"^(Note|NOTE)\s*:", p):
                break  # editor's note at the end ("Note: The President spoke at ...")
            m = re.match(r"^(The President|President Reagan|Mrs\. Reagan|Q|"
                         r"(?:Mr|Mrs|Ms|Dr|Secretary|Senator|Representative|General)\.? [A-Z][\w'\-]+)"
                         r"\s*[.:]\s+", p)
            if m:
                reagan_speaking = m.group(1) in ("The President", "President Reagan")
                p = p[m.end():]
            if not reagan_speaking:
                continue  # someone else's words (Mrs. Reagan, reporters, guests)
            # audience/stage notes go; editorial insertions like "[reforms]" keep their word
            p = re.sub(r"\[(?:applause|laughter|cheers|inaudible|music|audience)[^\]]*\]", "", p,
                       flags=re.I)
            p = re.sub(r"\[([^\]]*)\]", r"\1", p).strip()
            if p:
                paras.append(p)
        yield {"doc_id": slug, "group": slug, "paras": paras, "source": it["url"],
               "tag": "radio_address", "title": it["title"], "date": it["date"],
               "raw_words": words(" ".join(html_paragraphs(src)))}


# ---------------------------------------------------------------- Swartz
SWARTZ_MIN_POST_WORDS = 150


def load_swartz():
    man = json.loads((RAW / "swartz" / "manifest.json").read_text())
    for slug, it in man["items"].items():
        if re.search(r"\.[a-z]{2}$", slug):
            continue  # translations of his posts by others (hiring.es, djb.ja, ...)
        src = (RAW / "swartz" / it["file"]).read_text(encoding="utf-8", errors="replace")
        m = re.search(r'<div class="content">(.*)', src, re.S)
        body = m.group(1) if m else src
        for end in ('<p class="posted"', '<div id="comments', "You should follow me on twitter",
                    '<script', '<div class="comments'):
            k = body.find(end)
            if k >= 0:
                body = body[:k]
        body = re.sub(r"<h1>.*?</h1>", "", body, count=1, flags=re.S)  # post title
        paras = []
        for p in html_paragraphs(body, skip_tags=("blockquote", "pre", "code", "script", "style",
                                                   "table", "sup", "q"),
                                 skip_classes=("footnotes", "posted", "byline", "update")):
            p = re.sub(r"\s+", " ", p).strip()
            if not p:
                continue
            if re.match(r"^(This post is part|Next in this series|Previously in this series|"
                        r"Update|UPDATE|Related:|See also|Follow-up|Translations?:)", p):
                continue
            if words(p) < 12 and not re.search(r"[.?!:\"\u201d)]$", p):
                continue
            paras.append(p)
        total = sum(words(p) for p in paras)
        if total < SWARTZ_MIN_POST_WORDS:
            continue  # link-only or very short post
        yield {"doc_id": slug, "group": slug, "paras": paras, "source": it["url"],
               "tag": "blog", "title": it["title"], "date": it.get("date", ""),
               "raw_words": words(" ".join(html_paragraphs(src)))}


# ---------------------------------------------------------------- Ginsburg
GINSBURG_ID = 1213
JUSTICE = r"(?:CHIEF\s+)?JUSTICE\s+[A-Z][A-Za-z'\u2019\-]+"
HEADER_RE = re.compile(
    r"^\s*(?:Opinion of\s+|Statement of\s+)?" + JUSTICE +
    r"(?:\s*,\s*(?:with whom|concurring|dissenting|delivered|announced|respecting|"
    r"joined|filed)|\s+(?:delivered|announced|concurring|dissenting|filed))", re.I)
PER_CURIAM_RE = re.compile(r"^\s*PER CURIAM\.?\s*$", re.I)
HER_HEADER = re.compile(r"^\s*(?:Opinion of\s+|Statement of\s+)?JUSTICE\s+GINSBURG\b(?!\s+and\b)", re.I)

CITE_PATTERNS = [
    r"\b\d+\s+U\.\s?S\.\s+\d+(?:,\s*\d+(?:[-\u2013]\d+)?)*(?:\s*\(\d{4}\))?",
    r"\b\d+\s+S\.\s?Ct\.\s+\d+(?:,\s*\d+(?:[-\u2013]\d+)?)*(?:\s*\(\d{4}\))?",
    r"\b\d+\s+L\.\s?Ed\.\s?(?:2d\s+)?\d+(?:,\s*\d+)*(?:\s*\(\d{4}\))?",
    r"\b\d+\s+F\.\s?(?:2d|3d|4th|Supp\.(?:\s?2d|\s?3d)?)?\s+\d+(?:,\s*\d+(?:[-\u2013]\d+)?)*(?:\s*\([^)]{0,40}\d{4}\))?",
    r"\b\d+\s+[A-Z][A-Za-z.]{0,12}\s?(?:2d|3d)?\s+\d+(?:,\s*\d+)*\s*\([^)]{0,30}\d{4}\)",
    r"\b(?:\d+\s+)?U\.\s?S\.\s?C\.(?:\s?A\.)?\s*\u00a7+\s*[\w.()\-]+(?:\s*\(\d{4}[^)]*\))?",
    r"\b\d+\s+C\.\s?F\.\s?R\.\s*\u00a7+\s*[\w.()\-]+",
    r"\b(?:Id|id|Ibid|ibid)\.(?:,\s*at\s+\d+(?:[-\u2013]\d+)?)?",
    r",?\s*supra,?\s*at\s+\d+(?:[-\u2013]\d+)?",
    r",\s*at\s+\d+(?:[-\u2013]\d+)?",
    r"\(slip op\.?,?\s*at\s+\d+[^)]*\)",
    r"\bApp\.\s*(?:to Pet\. for Cert\.\s*)?\d+[a-z]?(?:[-\u2013]\d+[a-z]?)?",
    r"\bn\.\s*\d+",
    r"\(\s*(?:CA\d+|CADC|CAFC|[A-Z]{1,4}\s?\d{0,2})\s+\d{4}\)",
    r"\(\d{4}\)",
]
CITE_RE = re.compile("|".join(f"(?:{p})" for p in CITE_PATTERNS))
SIGNALS = re.compile(r"\b(?:See|see|Cf\.|cf\.|See also|see also|E\.\s?g\.,|e\.\s?g\.,|accord|"
                     r"quoting|citing|Compare|compare|But see|but see)\s*,?\s*(?=[;.)]|$)")


PARENTHETICAL = re.compile(
    r"\((?:holding|describing|declaring|construing|noting|quoting|citing|explaining|observing|"
    r"recognizing|stating|concluding|finding|emphasizing|discussing|rejecting|reversing|"
    r"affirming|plurality opinion|opinion of|dissenting|concurring|per curiam|internal|"
    r"alteration|emphasis|brackets|footnote|citations?|same|similar|statement of)"
    r"[^()]*(?:\([^()]*\)[^()]*)*\)", re.I)
RECORD_CITE = re.compile(
    r"\b(?:(?:Reply )?Brief for (?:the )?[A-Z][\w.,' ]{0,60}?|Tr\. of Oral Arg\.|Agreed Statement of Facts|"
    r"App\. to Pet\. for Cert\.|Pet\. for Cert\.|Record|Pet\. App\.)\s*(?:\u00b6+\s*)?"
    r"\d+[a-z]?(?:\s*[-\u2013]\s*\d+[a-z]?)?(?:,\s*(?:and\s*)?n\.\s*\d+)?")
SIGNAL_SENTENCE = re.compile(r"^(?:See|See also|See generally|See,? e\.\s?g\.|Cf\.|But see|But cf\.|"
                             r"Compare|Accord|E\.\s?g\.|Ibid\.|Id\.)(?=[\s,]|$)")
CITE_RESIDUE = re.compile(r"cert\. denied|\bquoted (?:ante|post|supra)\b|\b(?:ante|post|supra),?\s*(?:at)?\s*[.;]")


def clean_legal(p: str) -> str:
    p = re.sub(r"\[\*?\d+\]|\*\d+", "", p)  # star paging
    p = PARENTHETICAL.sub("", p)
    p = RECORD_CITE.sub("", p)
    p = re.sub(r";\s*(?:see also|see|cf\.|accord|but see)\s[^;.]*?(?:\([^()]*\))?(?=[;.])", "", p,
               flags=re.I)  # trailing "; see also X, (...)" citation clauses
    p = re.sub(r"(?:(?<=[a-z;:\"\u201d)])|(?<=[a-z][.,]))\d{1,3}(?=\s|$)", "", p)  # footnote numbers stuck to words
    p = re.sub(r"\u00a7+\s*[\w.\u2013\-]+(?:\s*\([\w ]{1,4}\))*(?:,?\s*\([\w ]{1,4}\)(?:\([\w ]{1,4}\))*)*", "", p)
    p = re.sub(r"(?<=\s)[\u2013\-]\d+\([a-z0-9]\)\S*(?:\s*\([a-z0-9]\)\S*)*", "", p)
    p = CITE_RE.sub("", p)
    p = SIGNALS.sub("", p)
    p = re.sub(r"\(\s*(?:internal quotation marks|alteration|brackets|emphasis|citations?|footnote)"
               r"[^)]*\)", "", p, flags=re.I)
    p = re.sub(r"\(\s*[;,.]*\s*\)", "", p)
    p = re.sub(r"\s+([,.;:])", r"\1", p)
    p = re.sub(r"([,;:])(\s*[,;:])+", r"\1", p)
    p = re.sub(r";\s*\.", ".", p)
    p = re.sub(r",\s*\.", ".", p)
    p = re.sub(r"\.\s*\.", ".", p)
    p = re.sub(r"\.\s*,[^.]{0,25}\.", ".", p)
    p = re.sub(r",?\s*\b(?:see|see also|cf\.),(?=\s)", "", p)  # signal left without its citation
    p = re.sub(r"([.?!][\"\u201d\u2019])\.", r"\1", p)  # ."." -> ."
    p = re.sub(r"\s{2,}", " ", p).strip()
    # drop citation sentences ("See ...", "Cf. ...") and sentences emptied by citation removal
    sents = [x for x in sentences(p)
             if not SIGNAL_SENTENCE.match(x) and re.search(r"[A-Za-z]{3,}", x)
             and len(re.findall(r"\bv\.\s", x)) < 2 and len(re.findall(r"\w,\s*\(", x)) < 2
             and not CITE_RESIDUE.search(x)]
    return " ".join(sents)


SLIP_HEADER_LINE = re.compile(
    r"^\s*(?:Cite as:|\(Slip Opinion\)|Opinion of the Court\s*$|Opinion of [A-Z]+, J\.\s*$|"
    r"(?:[A-Z][A-Za-z'\u2019\-]+|ROBERTS, C\.), J\., (?:dissenting|concurring)[^.]*$|"
    r"\d+\s*$|\d+\s+[A-Z0-9 .,'&\u2019\-]+ v\. [A-Z0-9 .,'&\u2019\-]+$|"
    r"[A-Z0-9 .,'&\u2019\-]+ v\. [A-Z0-9 .,'&\u2019\-]+\s+\d+\s*$|_{3,})")


def slip_paragraphs(src: str) -> list[str]:
    """Paragraphs from PDF-extracted slip opinions (<pre> text, 2-space paragraph indents)."""
    src = re.sub(r'<span class="citation[^"]*">.*?</span>', "", src, flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", "", src))
    paras: list[str] = []
    cur: list[str] = []

    def flush():
        if cur:
            joined = ""
            for ln in cur:
                ln = ln.strip()
                if joined.endswith("-") and ln[:1].islower():
                    joined = joined[:-1] + ln  # undo end-of-line hyphenation
                else:
                    joined = (joined + " " + ln).strip()
            paras.append(re.sub(r"\s+", " ", joined))
            cur.clear()

    for ln in text.replace("\x0c", "\n").split("\n"):
        if not ln.strip():
            continue
        if SLIP_HEADER_LINE.match(ln):
            continue
        indent = len(ln) - len(ln.lstrip(" "))
        if indent >= 6:  # centred headings, captions
            flush()
            paras.append(ln.strip())
            continue
        if 2 <= indent < 6:
            flush()
        cur.append(ln)
    flush()
    return paras


def merge_split_headers(paras: list[str]) -> list[str]:
    """Harvard-style texts put "Justice Ginsburg," and "delivered the opinion..." apart."""
    out: list[str] = []
    for p in paras:
        if out and re.match(r"^(?:Opinion of |Statement of )?(?:Chief )?Justice [A-Z][\w'\u2019\-]+,?$",
                            out[-1], re.I) and words(p) < 40:
            out[-1] = out[-1] + " " + p
        else:
            out.append(p)
    return out


def legal_paragraphs(op: dict) -> list[str]:
    return merge_split_headers(_legal_paragraphs(op))


def _legal_paragraphs(op: dict) -> list[str]:
    text = op.get("text") or ""
    if "Compare Results" in text[:400]:
        return []  # a diff between two versions of a slip opinion: duplicate text
    if '<pre class="inline">' in text[:300]:
        return slip_paragraphs(text)
    if op.get("text_field") == "plain_text" or "<" not in text[:2000]:
        paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n|\n(?=\s{3,})", text)]
    else:
        paras = html_paragraphs(text, skip_tags=("blockquote", "sup", "table", "script", "style",
                                                 "footnote", "footnotes", "footnote_body",
                                                 "footnotemark", "page-number", "syllabus",
                                                 "headnotes", "summary", "disposition"),
                                skip_classes=("footnotes", "footnote", "footnote_body", "headnotes",
                                              "syllabus", "star-pagination", "page-number",
                                              "num", "citation"))
    return [p for p in paras if p]


def her_segments(paras: list[str], whole_is_hers: bool) -> list[list[str]]:
    """Split an opinion text at justice headers; return the parts she authored."""
    segs: list[tuple[bool, list[str]]] = []
    cur_hers = whole_is_hers
    cur: list[str] = []
    started = whole_is_hers
    for p in paras:
        head = p[:300]
        if PER_CURIAM_RE.match(head) or HEADER_RE.match(head):
            if cur:
                segs.append((cur_hers and started, cur))
            cur = []
            started = True
            cur_hers = bool(HER_HEADER.match(head)) and not PER_CURIAM_RE.match(head)
            continue
        cur.append(p)
    if cur:
        segs.append((cur_hers and started, cur))
    return [s for hers, s in segs if hers]


def ginsburg_clean_paras(paras: list[str]) -> list[str]:
    out = []
    for p in paras:
        if re.match(r"^\s*\d{1,3}\s+[A-Z\u201c\"]", p) and words(p) < 200:
            continue  # footnote bodies ("12 See ...")
        if re.match(r"^\s*\[?Footnote", p, re.I):
            continue
        if re.match(r"^\s*(It is so ordered|Reversed|Affirmed|Vacated and remanded)\b", p) and words(p) < 12:
            continue
        p = clean_legal(p)
        if words(p) < 8 or not re.search(r"[.?!\"\u201d)]$", p):
            continue  # headings like "II", "A", case captions
        # long quotations: a paragraph that is mostly inside quote marks
        q = sum(len(x) for x in re.findall(r"[\"\u201c][^\"\u201d]{40,}[\"\u201d]", p))
        if q > 0.6 * len(p):
            continue
        out.append(p)
    return out


def load_ginsburg():
    man = json.loads((RAW / "ginsburg" / "manifest.json").read_text())
    for cid, it in man["items"].items():
        rec = json.loads((RAW / "ginsburg" / it["file"]).read_text())
        ops = rec["opinions"]
        raw_words = 0
        parts: list[str] = []
        split_ops = [o for o in ops if o.get("type") not in ("010combined", "combined-opinion")]
        found = False
        for o in split_ops:
            if o.get("per_curiam"):
                continue
            paras = legal_paragraphs(o)
            hers = (o.get("author_id") == GINSBURG_ID
                    or re.search(r"\bginsburg\b", o.get("author_str") or "", re.I))
            joint = re.search(r"\band\b|,", o.get("author_str") or "")
            if hers and not joint:
                segs = her_segments(paras, whole_is_hers=True)
            else:
                segs = her_segments(paras, whole_is_hers=False)
            for s in segs:
                found = True
                raw_words += sum(words(p) for p in s)
                parts.extend(ginsburg_clean_paras(s))
        if not found:
            for o in ops:
                if o.get("type") in ("010combined", "combined-opinion"):
                    for s in her_segments(legal_paragraphs(o), whole_is_hers=False):
                        raw_words += sum(words(p) for p in s)
                        parts.extend(ginsburg_clean_paras(s))
                    if parts:
                        break
        if not parts:
            continue
        yield {"doc_id": f"{rec['court']}-{cid}", "group": cid, "paras": parts,
               "source": it["url"], "tag": it.get("tag", "scotus"), "title": it["title"],
               "date": it["date"], "raw_words": raw_words}


LOADERS = {"roosevelt": load_roosevelt, "reagan": load_reagan, "swartz": load_swartz,
           "ginsburg": load_ginsburg}


# ---------------------------------------------------------------- main
def process(voice: str):
    docs = list(LOADERS[voice]())
    seen: set[str] = set()
    seen_shingles: set[int] = set()
    records, doc_info = [], []
    near_dupes = 0
    for d in docs:
        chunks = []
        for c in chunk_doc(d["paras"]):
            k = norm_key(c)
            if k in seen:
                continue
            # near-duplicates: the same speech or essay reprinted in two books, cut into
            # chunks at different places. Drop a chunk if over half its 8-word shingles
            # were already seen, so the same text cannot land in two splits.
            w = k.split()
            sh = {hash(" ".join(w[i:i + 8])) for i in range(max(1, len(w) - 7))}
            if len(sh & seen_shingles) > 0.5 * len(sh):
                near_dupes += 1
                continue
            seen.add(k)
            seen_shingles |= sh
            chunks.append(c)
        doc_info.append({"doc_id": d["doc_id"], "title": d["title"], "source": d["source"],
                         "tag": d["tag"], "date": d.get("date", ""), "raw_words": d["raw_words"],
                         "clean_words": sum(words(p) for p in d["paras"]),
                         "chunk_words": sum(words(c) for c in chunks), "chunks": len(chunks)})
        for c in chunks:
            records.append({"voice": voice, "doc_id": d["doc_id"], "split": "", "text": c,
                            "words": words(c), "source": d["source"], "tag": d["tag"]})
    ids = sorted({r["doc_id"] for r in records})
    # Stable split: each document's split comes from a seeded hash of its id, so adding
    # documents later (e.g. more Ginsburg opinions) never moves existing ones.
    def bucket(doc_id: str) -> float:
        h = hashlib.sha256(f"{SEED}:{voice}:{doc_id}".encode()).hexdigest()
        return int(h[:8], 16) / 0xFFFFFFFF
    split_of = {d: ("train" if bucket(d) < SPLITS[0][1] else
                    "validation" if bucket(d) < SPLITS[0][1] + SPLITS[1][1] else "test")
                for d in ids}
    out = PROCESSED / voice
    out.mkdir(parents=True, exist_ok=True)
    for r in records:
        r["split"] = split_of[r["doc_id"]]
    for d in doc_info:
        d["split"] = split_of.get(d["doc_id"], "")
    for name, _ in SPLITS:
        rows = [json.dumps(r, ensure_ascii=False) for r in records if r["split"] == name]
        write_atomic(out / f"{name}.jsonl", "\n".join(rows) + ("\n" if rows else ""))
    write_atomic(out / "docs.json", json.dumps(doc_info, indent=1, ensure_ascii=False))
    print(f"{voice}: {len(docs)} docs, {len(ids)} with chunks, {len(records)} chunks, "
          f"{sum(r['words'] for r in records):,} words ({near_dupes} near-duplicate chunks dropped)")


def main():
    voices = sys.argv[1:] or [v for v in LOADERS if (RAW / v / "manifest.json").exists()]
    for v in voices:
        process(v)


if __name__ == "__main__":
    main()
