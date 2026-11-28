"""Sources for the Topic Builder (Goal 2, simple RAG). Plain code, plus one
small model call that names the articles.

Before the Builder writes cases on a topic, the app fetches 1 or 2 English
Wikipedia articles about it, and the Builder must take every fact from them.
The Tutor and Assessor only use the case notes, so grounding the notes grounds
the whole session. Wikipedia is free and needs no key.

Steps: a small model call names the best article titles (Wikipedia's own
search handles questions badly, for example "is coffee bad for you" found
"Kopi luwak"), each title is fetched with its redirects, and a disambiguation
page or a missing page falls back to the search. Any failure returns None, and
the Builder then writes from the model's own knowledge, as before.
"""
import json
import logging
import re

import httpx

from . import llm_client

API = "https://en.wikipedia.org/w/api.php"
# Wikimedia asks every app to name itself in the User-Agent.
HEADERS = {"User-Agent": "SocraticAI/1.0 (https://socratic-ai-qlk6.onrender.com; FYP project)"}
TIMEOUT_SECONDS = 8
MAX_ARTICLES = 2
MAX_CHARS = 12000  # all articles together, so the Builder call stays small
READING_CHARS = 400  # a request this long is the learner's own reading, so Wikipedia is not used

# Sections that are lists of links, not facts.
_SKIP_SECTIONS = {"see also", "references", "external links", "further reading", "notes", "bibliography",
                  "sources", "citations", "footnotes", "works cited", "gallery"}

TITLE_SYSTEM = """You help a tutor find reading for a topic. Name the English Wikipedia articles that best cover the REQUEST for a beginner: 1 article, or 2 when a second one adds the main idea (for example "Coffee" and "Health effects of coffee"). Give exact article titles as they appear on Wikipedia, and only titles you are sure exist. If unsure, give the broader, well known article.
Reply with ONLY this JSON: {"titles": [""]}"""

log = logging.getLogger("socratic.sources")

# Words around a topic name that are not part of it ("i want to think about
# photosynthesis" is the topic "photosynthesis").
_FILLER = re.compile(r"^(i\s+(want|would like|wanna)\s+to\s+(think|learn|talk|know)\s+(about|more about)|"
                     r"(tell|teach)\s+me\s+about|let'?s\s+(think|talk)\s+about|think\s+about|about)\s+", re.I)
_QUESTION = re.compile(r"\?|^(why|how|what|when|where|who|which|is|are|do|does|can|should)\b", re.I)
DIRECT_WORDS = 5  # a topic name this short is tried as an article title first


def _get(params):
    r = httpx.get(API, params={**params, "format": "json", "formatversion": "2"}, headers=HEADERS,
                  timeout=TIMEOUT_SECONDS)
    r.raise_for_status()
    return r.json()


def clean_text(text):
    """The article text without its link lists, headings or empty lines."""
    out, skipping = [], False
    for line in text.splitlines():
        line = line.strip()
        heading = re.fullmatch(r"(=+)\s*(.*?)\s*\1", line)
        if heading:
            level, name = len(heading.group(1)), heading.group(2).lower()
            if level == 2:
                skipping = name in _SKIP_SECTIONS
            continue
        if line and not skipping:
            out.append(line)
    return "\n".join(out)


def _article(title):
    """{"title", "url", "text"} for a real article (after redirects), else None."""
    pages = _get({"action": "query", "titles": title, "prop": "extracts|pageprops|info", "explaintext": 1,
                  "inprop": "url", "redirects": 1, "ppprop": "disambiguation"})["query"].get("pages") or []
    page = pages[0] if pages else {}
    if page.get("missing") or "disambiguation" in (page.get("pageprops") or {}):
        return None
    text = clean_text(page.get("extract") or "")
    if len(text) < 500:  # a stub has too little to build cases from
        return None
    return {"title": page["title"], "url": page.get("fullurl") or "", "text": text}


# Small words that make Wikipedia's search worse ("why do we forget things"
# found a TV show), so the fallback search sends only the main words.
_STOP = {"what", "when", "where", "which", "with", "this", "that", "does", "from", "your", "about", "have",
         "they", "their", "things", "thing", "work", "works", "ever", "right", "good", "into", "make", "should"}


def _main_words(request):
    words = [w for w in re.findall(r"[A-Za-z]{4,}", request) if w.lower() not in _STOP]
    return " ".join(words) or request


def _search(request):
    hits = _get({"action": "query", "list": "search", "srsearch": request[:200], "srlimit": 3, "srprop": ""})
    return [h["title"] for h in hits["query"]["search"]]


def _titles(request):
    """Article titles named by a small model call. [] in mock mode or if it fails."""
    if llm_client.PROVIDER == "mock":
        return []
    try:
        data = llm_client._parse_json(llm_client._generate(
            TITLE_SYSTEM, json.dumps({"REQUEST": request[:300]}, ensure_ascii=False), max_tokens=100, json_mode=True,
            thinking="minimal"))  # a tiny job, so the least thinking
    except Exception as e:  # any model problem: the search below still runs
        log.warning("Naming articles failed: %s", e)
        return []
    titles = data.get("titles") if isinstance(data, dict) else None
    return [t.strip()[:120] for t in titles if isinstance(t, str) and t.strip()][:MAX_ARTICLES] if isinstance(titles, list) else []


def _words(text):
    """The real words of a title, cut to 5 letters so "area" and "areas" match."""
    return {w[:5] for w in re.findall(r"[a-z]{4,}", text.lower())}


def _closest(title):
    """When a named title does not exist ("Hazardous area"), the top search hit
    for that title ("Electrical equipment in hazardous areas"), but only if it
    shares a real word with it, so a near miss never brings in junk. Seen 28
    November 2026: without this the whole request was searched instead and
    found "National Electrical Code"."""
    for hit in _search(title)[:1]:
        if _words(title) & _words(hit):
            return _article(hit)
    return None


def _direct(request):
    """The article whose title is the topic itself ("Photosynthesis", "The
    water cycle"), so no model call is needed. Seen 21 October 2026: the small
    title call alone took 7 to 38 seconds on the free tier, while a Wikipedia
    lookup takes under 1 second. Questions and longer requests still go to
    the model, because their words are not a title."""
    name = _FILLER.sub("", request.strip().rstrip(".!")).strip()
    if not name or _QUESTION.search(name) or len(name.split()) > DIRECT_WORDS:
        return None
    return _article(name)


MIN_QUOTE_WORDS = 4  # shorter than this, a "quote" could match almost any text
_INVISIBLE = dict.fromkeys(map(ord, "⁠​­﻿"), None)
_CURLY = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', " ": " "})


def _plain(text):
    return re.sub(r"\s+", " ", text.translate(_INVISIBLE).translate(_CURLY)).strip().casefold()


def locate(quote, text):
    """Goal 3, step 4. Where an exact quote sits in a source text: the title of
    the ARTICLE it is in, "" when the text has no article headings, or None
    when the quote is not really in the text. Spaces, case, curly quotes and
    invisible characters are ignored, but every word must match."""
    if not isinstance(quote, str) or len(quote.split()) < MIN_QUOTE_WORDS or not text:
        return None
    q = _plain(quote).rstrip(".")
    first, *articles = re.split(r"(?m)^ARTICLE: ", text)
    if q in _plain(first):
        return ""
    for part in articles:
        title, _, body = part.partition("\n")
        if q in _plain(body):
            return title.strip()
    return None


MEANINGS = 3  # at most this many choices in the "Which one do you mean?" step


def meanings(request):
    """Up to 3 article titles a short topic could mean, when it is unclear
    which one the learner wants: the name is a disambiguation page ("Mercury")
    or no article has that name ("batman vs superman"). [] when the topic is
    clear (an article of that exact name), a question, a long request, or when
    Wikipedia does not answer. Friends testing the app (23 November 2026) saw
    the Builder guess the wrong topic, so the page asks first. No model call."""
    name = _FILLER.sub("", (request or "").strip().rstrip(".!")).strip()
    if not name or _QUESTION.search(name) or len(name.split()) > DIRECT_WORDS:
        return []
    try:
        pages = _get({"action": "query", "titles": name, "redirects": 1, "prop": "pageprops",
                      "ppprop": "disambiguation"})["query"].get("pages") or [{}]
        if not pages[0].get("missing") and "disambiguation" not in (pages[0].get("pageprops") or {}):
            return []
        hits = _get({"action": "query", "generator": "search", "gsrsearch": name[:200], "gsrlimit": 6,
                     "prop": "pageprops", "ppprop": "disambiguation"})["query"].get("pages") or []
    except (httpx.HTTPError, KeyError, ValueError) as e:
        log.warning("Wikipedia failed, so the topic is not checked: %s", e)
        return []
    hits.sort(key=lambda h: h.get("index", 0))
    titles = [h["title"] for h in hits if "disambiguation" not in (h.get("pageprops") or {})][:MEANINGS]
    return titles if len(titles) >= 2 else []


def find(request, article=None):
    """{"kind": "wikipedia", "articles": [{"title", "url"}], "text"} for the
    topic, or None. A long request is the learner's own reading, so it is used
    as it is and nothing is fetched. article: the title the learner picked in
    the "Which one do you mean?" step, tried first."""
    request = (request or "").strip()
    if len(request) >= READING_CHARS:
        return None
    try:
        direct = (_article(article) if article else None) or _direct(request)
        articles = [direct] if direct else []
        named = [] if direct else _titles(request)
        for title in named or ([] if direct else _search(_main_words(request))[:MAX_ARTICLES]):
            a = _article(title) or (_closest(title) if named else None)
            if a and a["title"] not in [x["title"] for x in articles]:
                articles.append(a)
        if not articles:  # the named titles did not exist: try the search once more
            for title in _search(_main_words(request)):
                if (a := _article(title)):
                    articles.append(a)
                    break
    except (httpx.HTTPError, KeyError, ValueError) as e:
        log.warning("Wikipedia failed, so the topic is built without a source: %s", e)
        return None
    if not articles:
        return None
    share = MAX_CHARS // len(articles)
    text = "\n\n".join(f"ARTICLE: {a['title']}\n{a['text'][:share]}" for a in articles)
    return {"kind": "wikipedia", "articles": [{"title": a["title"], "url": a["url"]} for a in articles], "text": text}
