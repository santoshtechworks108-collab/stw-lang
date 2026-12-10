"""Bounded, high-precision public-web research from Wikipedia and DuckDuckGo/Bing.

Drop-in replacement: public API is unchanged (research(), Research, Source).
New optional argument: research(topic, deep=False, extra_queries=None). The
extra_queries hook is where the local model's query rewrite will plug in later.
"""

from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import os
import re
import socket
from typing import Any
from urllib.parse import parse_qs, unquote, urljoin, urlparse
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
import requests

from stw_lang.errors import STWError

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
WIKI_USER_AGENT = "STW-Lang/2.0 (https://github.com/SantoshTechWorks; educational-research)"
TIMEOUT = (5, 12)
MAX_ARTICLES = 4
MAX_SOURCES = 6
MAX_TEXT = 6000            # per web source (was 2400)
WIKI_MAX_TEXT = 12000      # per Wikipedia article, full sections (was intro only)
MAX_DOWNLOAD_BYTES = 1_500_000
MAX_REDIRECTS = 4
STRICT_RELEVANCE_SCORE = 2.2
RELAXED_RELEVANCE_SCORE = 1.4

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "how", "in", "into", "is", "it", "its", "of", "on", "or", "the",
    "thing", "things", "to", "vs", "versus", "was", "were", "what",
    "when", "where", "which", "who", "why", "with",
}

# Generic words that must NOT carry a match on their own.
WEAK_MODIFIERS = {
    "living", "simple", "modern", "basic", "general", "common", "natural",
    "human", "social", "world", "great", "new", "old", "first", "good",
}

# Words about the learner/level: never required to match, only added to web queries.
LEVEL_PREFIXES = {"class", "grade", "standard", "std"}   # only when followed by a number
LEVEL_WORDS = {
    "school", "college", "university", "chapter", "notes", "note", "ncert",
    "cbse", "icse", "syllabus", "exam", "lesson", "revision", "explained",
    "introduction", "intro", "basics",
}
# Subject hints: soft bonus when matched, never required.
SUBJECT_WORDS = {
    "science", "maths", "math", "mathematics", "physics", "chemistry",
    "biology", "history", "geography", "civics", "economics", "politics",
}

NON_ENGLISH_MARKERS = {
    "come", "con", "della", "delle", "del", "dentro", "des", "dans",
    "der", "die", "di", "el", "est", "et", "la", "le", "les", "los",
    "las", "per", "pour", "que", "sono", "un", "una", "uno", "und",
}

# Entertainment noise. Strong markers count double; weak ones need a second hit.
_STRONG_NOISE = re.compile(
    r"\b(?:box office|grossing|starring|directed by|soundtrack|discography|"
    r"gameplay|nintendo|playstation|xbox|album by|single by|recorded by|"
    r"simulation game|spy film|fictional character|living funeral)\b",
    re.IGNORECASE,
)
_WEAK_NOISE = re.compile(
    r"\b(?:films?|movies?|albums?|songs?|video games?|television series|"
    r"tv series|sitcom|manga|anime|comic book|novel by|episodes?|funeral|"
    r"released worldwide)\b",
    re.IGNORECASE,
)
NOISE_TOPIC_EXEMPT = {
    "film", "movie", "album", "song", "game", "novel", "band", "music",
    "cinema", "funeral", "anime", "manga",
}

META_PAGE_PREFIXES = (
    "list of ", "lists of ", "glossary of ", "index of ", "outline of ",
    "timeline of ", "bibliography of ", "category:", "portal:", "template:",
)

AUTHORITATIVE_DOMAINS = (
    "wikipedia.org", "britannica.com", "khanacademy.org", "physicsclassroom.com",
    "libretexts.org", "openstax.org", "nasa.gov", "nist.gov", "mit.edu",
    "stanford.edu", "harvard.edu", "ncert.nic.in", "byjus.com",
    "geeksforgeeks.org", "toppr.com", "vedantu.com",
)

BLOCKED_DOMAINS = {
    "pinterest.com", "instagram.com", "facebook.com", "twitter.com", "x.com",
    "tiktok.com", "youtube.com", "youtu.be", "reddit.com", "quora.com",
    "amazon.com", "ebay.com", "walmart.com", "imdb.com", "spotify.com",
    "merriam-webster.com", "dictionary.com", "thesaurus.com", "vocabulary.com",
    "collinsdictionary.com", "dictionary.cambridge.org", "urbandictionary.com",
    "linkedin.com", "medium.com", "slideshare.net", "scribd.com",
    "chegg.com", "coursehero.com", "brainly.in", "brainly.com",
}

# Matched against whole class/id words (split on - _ etc.), never as substrings,
# so "has-sidebar" on a wrapper no longer wipes out the page body by accident.
BOILERPLATE_TOKENS = {
    "sidebar", "related", "menu", "nav", "navbar", "navigation", "footer",
    "header", "breadcrumb", "breadcrumbs", "cookie", "cookies", "advert",
    "advertisement", "ads", "ad", "promo", "social", "share", "sharing",
    "comment", "comments", "widget", "popup", "modal", "newsletter",
}
PROTECTED_TAGS = {"html", "body", "main", "article"}

JUNK_BLOCK_RE = re.compile(
    r"cookie|subscribe|newsletter|all rights reserved|privacy policy|"
    r"terms of (?:use|service)|sign up|log in|click here|follow us|"
    r"advertisement|copyright ©",
    re.IGNORECASE,
)

WIKI_SKIP_SECTIONS = {
    "see also", "references", "external links", "further reading", "notes",
    "bibliography", "sources", "citations", "footnotes", "gallery",
}
_MATH_ARTIFACT_RE = re.compile(
    r"\{\\displaystyle(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}"
)


_DEBUG = bool(os.environ.get("STW_RESEARCH_DEBUG"))


def _dbg(*args: Any) -> None:
    """Set STW_RESEARCH_DEBUG=1 to see every candidate and its score."""
    if _DEBUG:
        print("[research]", *args)


@dataclass(frozen=True)
class Source:
    title: str
    url: str
    text: str


@dataclass(frozen=True)
class Research:
    topic: str
    sources: tuple[Source, ...]


# --------------------------------------------------------------------------
# Text normalisation: ONE tokenizer used for the query AND the scraped text,
# so "non-living" in an article matches "non-living" in the query.
# --------------------------------------------------------------------------

_PREFIX_RE = re.compile(
    r"\b(non|anti|pre|post|sub|multi|bio|eco|inter|intra|semi|co)[-\u2010-\u2015](?=\w)",
    re.IGNORECASE,
)


def _merge_hyphens(text: str) -> str:
    return _PREFIX_RE.sub(r"\1", text)


def _words(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", _merge_hyphens(text).casefold())


def _normalize_query(text: str) -> str:
    cleaned = re.sub(r"['\u2019]s?\b", "", text, flags=re.IGNORECASE)
    cleaned = cleaned.replace("-", " ").upper()
    words = [w for w in re.findall(r"[A-Za-z0-9]+", cleaned) if w.lower() not in STOP_WORDS]
    return " ".join(words)


def _topic_terms(text: str) -> set[str]:
    return set(_words(text))


def _stem(word: str) -> str:
    """Light stemmer. Maps living/lives/live -> liv, processes/process -> process."""
    w = word.casefold()
    if len(w) <= 3 or not w.isalpha():
        return w
    for suffix, repl in (
            ("ations", "ate"), ("ation", "ate"), ("ings", ""), ("ing", ""),
            ("ies", "y"), ("ied", "y"), ("ed", ""), ("es", ""), ("s", ""),
    ):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            if suffix == "s" and w.endswith(("ss", "us", "is")):
                continue
            w = w[: -len(suffix)] + repl
            break
    if len(w) > 3 and w.endswith("e"):
        w = w[:-1]
    return w


WEAK_STEMS = frozenset(_stem(w) for w in WEAK_MODIFIERS)


def _stems(text: str) -> set[str]:
    return {_stem(w) for w in _words(text) if len(w) >= 2 and w not in STOP_WORDS}


def _has_phrase(normalized_text: str, phrases: tuple[str, ...]) -> bool:
    padded = f" {normalized_text} "
    return any(p and f" {p} " in padded for p in phrases)


# --------------------------------------------------------------------------
# Query handling: short core topic for search, level/subject kept separate.
# --------------------------------------------------------------------------

_GRADE_NUMBER_RE = re.compile(r"^\d{1,2}(?:st|nd|rd|th)?$", re.IGNORECASE)


@dataclass(frozen=True)
class QueryParts:
    core: tuple[str, ...]
    subject: tuple[str, ...]
    level: tuple[str, ...]


@dataclass(frozen=True)
class TopicProfile:
    topic: str
    phrases: tuple[str, ...]
    core: frozenset
    alias: frozenset
    soft: frozenset
    strong: frozenset


def _search_form(text: str) -> list[str]:
    """Drop stop words and duplicates but KEEP hyphens, so search engines see 'non-living'."""
    cleaned = text.replace("'", "").replace("\u2019", "")
    tokens = re.findall(r"\w+(?:[-\u2010-\u2015]\w+)*", cleaned, flags=re.UNICODE)
    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        key = tok.casefold()
        if key in STOP_WORDS or key in seen:
            continue
        seen.add(key)
        out.append(tok)
    return out or tokens


def _split_query(text: str) -> QueryParts:
    words = _search_form(text)
    core: list[str] = []
    subject: list[str] = []
    level: list[str] = []
    i = 0
    while i < len(words):
        word = words[i]
        low = word.casefold()
        if low in LEVEL_PREFIXES and i + 1 < len(words) and _GRADE_NUMBER_RE.match(words[i + 1]):
            level.extend([word, words[i + 1]])
            i += 2
            continue
        if low in LEVEL_WORDS:
            level.append(word)
        elif low in SUBJECT_WORDS:
            subject.append(word)
        else:
            core.append(word)
        i += 1
    if not core:
        core, subject = subject, []
    if not core:
        core, level = level, []
    return QueryParts(tuple(core), tuple(subject), tuple(level))


def _known_query_expansions(parts: QueryParts) -> tuple[str, ...]:
    """Map the common living/non-living school topic to its biology terms."""
    core = _stems(" ".join(parts.core))
    if {"liv", "nonliv"}.issubset(core):
        return ("biotic abiotic",)
    return ()


def _topic_segments(topic: str) -> list[str]:
    return [s for s in re.split(r"\b(?:and|vs\.?|versus)\b", topic, flags=re.IGNORECASE) if s.strip()]


def _dedupe(items) -> list[str]:
    return list(dict.fromkeys(q.strip() for q in items if q and q.strip()))


def _build_queries(topic: str, parts: QueryParts, extras: tuple[str, ...]) -> tuple[list[str], list[str]]:
    """Wikipedia gets SHORT queries (its search wants every word present).
    Web engines also get a richer 'core + class/subject' query first."""
    core = " ".join(parts.core)
    context = " ".join((*parts.subject, *parts.level))
    subs: list[str] = []
    segments = _topic_segments(topic)
    if len(segments) > 1:
        for seg in segments[:3]:
            seg_core = " ".join(_split_query(seg).core)
            if seg_core and seg_core.casefold() != core.casefold() and not _stems(seg_core) <= WEAK_STEMS:
                subs.append(seg_core)
    extra_norm = [" ".join(_search_form(q)) for q in extras]
    wiki = _dedupe([core, *extra_norm, *subs])
    web = _dedupe([f"{core} {context}" if context else "", core, *extra_norm, *subs])
    return wiki, web


def _build_profile(topic: str, parts: QueryParts, extras: tuple[str, ...]) -> TopicProfile:
    core = frozenset(_stems(" ".join(parts.core)))
    soft = frozenset(_stems(" ".join(parts.subject)))
    alias: set[str] = set()
    for q in extras:
        alias |= _stems(" ".join(_search_form(q)))
    alias -= core
    strong = frozenset((core | alias) - WEAK_STEMS)
    core_phrase = " ".join(_words(" ".join(parts.core)))
    phrases = [core_phrase] if core_phrase else []
    for seg in _topic_segments(topic):
        seg_phrase = " ".join(_words(" ".join(_split_query(seg).core)))
        if len(seg_phrase.split()) >= 2 and seg_phrase not in phrases:
            phrases.append(seg_phrase)
    return TopicProfile(topic, tuple(phrases), core, frozenset(alias), soft, strong)


# --------------------------------------------------------------------------
# Safety and fetching
# --------------------------------------------------------------------------

def _build_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    })
    return session


def _is_safe_public_url(url: str) -> bool:
    """Ensure URL uses http(s), is not a blocked/noise domain, and does not resolve to private IPs."""
    try:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return False
        host = parsed.hostname.casefold()
        if host in {"localhost", "127.0.0.1", "::1", "0.0.0.0"} or host.endswith(".local"):
            return False
        if any(host == d or host.endswith("." + d) for d in BLOCKED_DOMAINS):
            return False
        path_lower = parsed.path.casefold()
        if path_lower.endswith((".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx", ".zip", ".mp4", ".jpg", ".png")):
            return False
        try:
            ip = ipaddress.ip_address(host)
            return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast)
        except ValueError:
            pass
        for info in socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
        return True
    except (OSError, ValueError):
        return False


def _fetch(session: requests.Session, url: str):
    """GET with manual redirects, re-checking every hop. Plain session.get() would
    follow a redirect from a 'safe' URL straight to localhost or a private IP."""
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        if not _is_safe_public_url(current):
            return None
        response = session.get(current, timeout=TIMEOUT, stream=True, allow_redirects=False)
        if response.status_code in (301, 302, 303, 307, 308):
            location = response.headers.get("Location")
            response.close()
            if not location:
                return None
            current = urljoin(current, location)
            continue
        response.raise_for_status()
        return response
    return None


def _clean(text: str, limit: int = MAX_TEXT) -> str:
    """Normalize whitespace while preserving paragraph breaks and truncating on sentence boundaries."""
    paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip()]
    normalized = "\n\n".join(paragraphs) if paragraphs else " ".join(text.split())
    if len(normalized) <= limit:
        return normalized

    end = max(0, limit - 3)
    excerpt = normalized[:end].rstrip()
    sentence_ends = list(re.finditer(r"[.!?](?=\s|$)", excerpt))
    if sentence_ends and sentence_ends[-1].end() >= end * 0.55:
        excerpt = excerpt[: sentence_ends[-1].end()]
    else:
        excerpt = excerpt.rsplit(" ", 1)[0]
    return excerpt.rstrip(" ,;:.!?") + "..."


def _canonical_url(url: str) -> str:
    parsed = urlparse(url)
    host = (parsed.hostname or "").casefold()
    if host == "en.m.wikipedia.org":
        host = "en.wikipedia.org"
    elif host.startswith("www."):
        host = host[4:]
    return f"{host}{parsed.path.rstrip('/')}".casefold()


def _is_english(text: str, declared_language: str = "") -> bool:
    language = declared_language.casefold().split("-", 1)[0].split("_", 1)[0]
    if language and language != "en":
        return False
    letters = [char for char in text if char.isalpha()]
    if letters and sum(ord(char) > 127 for char in letters) / len(letters) > 0.15:
        return False
    words = re.findall(r"[a-z]+", text.casefold())
    markers = sum(word in NON_ENGLISH_MARKERS for word in words)
    if not words:
        return True
    return markers < 2 or markers / len(words) < 0.08


# --------------------------------------------------------------------------
# Relevance
# --------------------------------------------------------------------------

def _is_meta_or_list_page(title: str, raw_topic: str) -> bool:
    t_lower = title.strip().casefold()
    q_lower = raw_topic.strip().casefold()
    for prefix in META_PAGE_PREFIXES:
        if t_lower.startswith(prefix) and not q_lower.startswith(prefix.strip()):
            return True
    return False


def _is_irrelevant_pop_culture(title: str, text: str, topic: str) -> bool:
    """Whole-word entertainment check. 'band gap' or 'thin film' alone no longer trip it."""
    topic_words = {w.rstrip("s") for w in _words(topic)}
    if topic_words & NOISE_TOPIC_EXEMPT:
        return False
    sample = f"{title}\n{text[:700]}"
    strong = {m.group().casefold() for m in _STRONG_NOISE.finditer(sample)}
    weak = {m.group().casefold().rstrip("s") for m in _WEAK_NOISE.finditer(sample)}
    return len(strong) * 2 + len(weak) >= 2


def _relevance_score(title: str, text: str, url: str, prof: TopicProfile, strict: bool = True) -> float:
    all_terms = prof.core | prof.alias
    if not all_terms:
        return 1.0
    if _is_meta_or_list_page(title, prof.topic):
        return 0.0

    lead_text = text[:1200]
    title_stems = _stems(title)
    lead_stems = _stems(lead_text)
    combined = title_stems | lead_stems

    matched = all_terms & combined
    if not matched:
        return 0.0
    # Only a generic modifier like "living" matched -> reject.
    if prof.strong and not (matched & prof.strong):
        return 0.0

    exact_in_title = _has_phrase(" ".join(_words(title)), prof.phrases)
    exact_in_lead = _has_phrase(" ".join(_words(lead_text)), prof.phrases)
    focus = prof.strong or all_terms
    title_has_strong_term = bool(focus & title_stems)

    if strict:
        if len(prof.core) >= 2 and len(matched) < 2 and not (exact_in_title or exact_in_lead):
            return 0.0
        if not title_has_strong_term and not exact_in_lead:
            return 0.0
    else:
        # A page whose TITLE lacks a strong topic word is only accepted if the exact
        # topic phrase appears in its lead ("Living polymerization" is rejected).
        if not title_has_strong_term and not exact_in_lead:
            return 0.0

    denom = len(prof.core) or len(all_terms)
    coverage = min(1.0, len(matched) / denom)
    title_coverage = min(1.0, len(all_terms & title_stems) / denom)
    score = (coverage * 2.0) + (title_coverage * 2.5)

    if exact_in_title:
        score += 2.0
    elif exact_in_lead:
        score += 1.0

    lead_words = [_stem(w) for w in _words(lead_text)]
    if lead_words:
        hit_count = sum(1 for w in lead_words if w in focus)
        density = hit_count / len(lead_words)
        if strict and density < 0.012 and not title_has_strong_term:
            return 0.0
        score += min(1.5, density * 25.0)

    if prof.soft & combined:
        score += 0.3

    host = (urlparse(url).hostname or "").casefold()
    if any(host == d or host.endswith("." + d) for d in AUTHORITATIVE_DOMAINS) or host.endswith((".edu", ".gov", ".ac.in")):
        score += 1.0
    return score


def _filter_paragraphs(blocks: list[str], prof: TopicProfile) -> list[str]:
    """Paragraph-level relevance: keep blocks that mention the topic (or sit next to one),
    drop cookie/newsletter junk, and keep a heading only if the block after it survives."""
    terms = prof.core | prof.alias
    if not terms:
        return blocks
    kinds: list[str] = []
    for b in blocks:
        if b.startswith("#"):
            kinds.append("h")
        elif JUNK_BLOCK_RE.search(b) and len(b) < 400:
            kinds.append("x")
        else:
            kinds.append("r" if terms & _stems(b) else "n")

    kept: set[int] = set()
    for i, kind in enumerate(kinds):
        if kind in ("x", "h"):
            continue
        prev_hit = i > 0 and kinds[i - 1] == "r"
        next_hit = i + 1 < len(kinds) and kinds[i + 1] == "r"
        if kind == "r" or prev_hit or next_hit:
            kept.add(i)
    if not kept:
        kept = {i for i, k in enumerate(kinds) if k in ("r", "n")}

    out: list[str] = []
    for i, b in enumerate(blocks):
        if kinds[i] == "h":
            j = i + 1
            while j < len(blocks) and kinds[j] == "h":
                j += 1
            if j in kept:
                out.append(b)
        elif i in kept:
            out.append(b)
    return out


# --------------------------------------------------------------------------
# HTML extraction
# --------------------------------------------------------------------------

def _is_boilerplate(tag) -> bool:
    if tag.name in PROTECTED_TAGS:
        return False
    attrs = tag.attrs or {}
    classes = attrs.get("class") or []
    if isinstance(classes, str):
        classes = classes.split()
    ident = attrs.get("id") or ""
    parts = set(re.split(r"[^a-z0-9]+", " ".join([*classes, ident]).casefold()))
    return bool(parts & BOILERPLATE_TOKENS)


def _strip_boilerplate(soup: BeautifulSoup, aggressive: bool) -> None:
    always = ["script", "style", "noscript", "svg", "nav", "footer", "aside"]
    if aggressive:
        always += ["header", "form"]
    for node in soup(always):
        node.decompose()
    if not aggressive:
        return
    total = len(soup.get_text(" ", strip=True)) or 1
    for tag in soup.find_all(True):
        try:
            if getattr(tag, "decomposed", False):
                continue
            if _is_boilerplate(tag):
                # A tag holding most of the page's text is a content wrapper
                # (e.g. div.has-sidebar), not a widget: keep it, clean inside it.
                if len(tag.get_text(" ", strip=True)) > 0.5 * total:
                    continue
                tag.decompose()
        except AttributeError:   # already destroyed along with a parent
            continue


def _tidy(text: str) -> str:
    text = " ".join(text.split())
    return re.sub(r"\s+([,.;:!?)])", r"\1", text)


def _extract_blocks(root) -> list[str]:
    blocks: list[str] = []
    for el in root.find_all(["h2", "h3", "h4", "p", "li"]):
        if el.name == "li" and el.find(["p", "li", "ul", "ol"]):
            continue
        text = _tidy(el.get_text(" ", strip=True))
        if el.name in {"h2", "h3", "h4"}:
            if 3 <= len(text) <= 120:
                blocks.append("#" * int(el.name[1]) + " " + text)
        elif len(text) >= (50 if el.name == "p" else 40):
            blocks.append(text)
    return blocks


def _body_chars(blocks: list[str]) -> int:
    return sum(len(b) for b in blocks if not b.startswith("#"))


def _pick_blocks(soup: BeautifulSoup) -> list[str]:
    best: list[str] = []
    for root in (soup.find("article"), soup.find("main"), soup.body, soup):
        if root is None:
            continue
        blocks = _extract_blocks(root)
        if _body_chars(blocks) >= 400:
            return blocks
        if _body_chars(blocks) > _body_chars(best):
            best = blocks
    return best


def _parse_html(raw: bytes) -> tuple[list[str], str]:
    """Return (content blocks, declared language). Aggressive cleaning first; if that
    leaves almost nothing (a wrapper div had a 'sidebar' class), retry with light cleaning."""
    soup = BeautifulSoup(raw, "html.parser")
    language = soup.html.get("lang", "") if soup.html else ""
    _strip_boilerplate(soup, aggressive=True)
    blocks = _pick_blocks(soup)
    if _body_chars(blocks) < 400:
        soup = BeautifulSoup(raw, "html.parser")
        _strip_boilerplate(soup, aggressive=False)
        retry = _pick_blocks(soup)
        if _body_chars(retry) > _body_chars(blocks):
            blocks = retry
    return blocks, language


def _article_text(session: Any, url_or_keywords: Any = None, prof: Any = None) -> str:
    if isinstance(session, str):
        url = session
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
        if resp is None:
            return ""
        try:
            resp.raise_for_status()
            content_type = resp.headers.get("Content-Type", "").lower()
            if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
                return ""
            raw = resp.content
        finally:
            pass
        blocks, language = _parse_html(raw)
        if not blocks:
            return ""
        if not _is_english(" ".join(blocks)[:1000], language):
            return ""
        return _clean("\n\n".join(blocks))

    response = _fetch(session, url_or_keywords)
    if response is None:
        return ""
    try:
        content_type = response.headers.get("Content-Type", "").lower()
        if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
            return ""
        chunks: list[bytes] = []
        downloaded = 0
        for chunk in response.iter_content(chunk_size=16384):
            if not chunk:
                continue
            chunks.append(chunk)
            downloaded += len(chunk)
            if downloaded >= MAX_DOWNLOAD_BYTES:
                break
    finally:
        response.close()

    blocks, language = _parse_html(b"".join(chunks))
    if not blocks:
        return ""
    if not _is_english(" ".join(blocks)[:1000], language):
        return ""
    if isinstance(prof, TopicProfile):
        kept = _filter_paragraphs(blocks, prof)
        return _clean("\n\n".join(kept))
    return _clean("\n\n".join(blocks))
    if not blocks:
        return ""
    if not _is_english(" ".join(blocks)[:1000], language):
        return ""
    if isinstance(prof, TopicProfile):
        kept = _filter_paragraphs(blocks, prof)
        return _clean("\n\n".join(kept))
    return _clean("\n\n".join(blocks))


# --------------------------------------------------------------------------
# Wikipedia
# --------------------------------------------------------------------------

def _wiki_sections(extract: str) -> str:
    """Turn Wikipedia plain text into Markdown-ish blocks, dropping References, See also, etc."""
    extract = _MATH_ARTIFACT_RE.sub("", extract)
    out: list[str] = []
    skip_level: int | None = None
    for line in extract.splitlines():
        m = re.match(r"^(={2,})\s*(.+?)\s*\1\s*$", line)
        if m:
            level = len(m.group(1))
            name = m.group(2).casefold()
            if skip_level is not None and level > skip_level:
                continue            # sub-heading inside a skipped section
            if name in WIKI_SKIP_SECTIONS:
                skip_level = level
                continue
            skip_level = None
            out.append("#" * level + " " + m.group(2))
            continue
        if skip_level is None and line.strip():
            out.append(line.strip())
    return "\n\n".join(out)


def _wikipedia_full_text(session: requests.Session, title: str) -> str:
    response = session.get(
        "https://en.wikipedia.org/w/api.php",
        params={"action": "query", "titles": title, "redirects": 1,
                "prop": "extracts", "explaintext": 1, "format": "json"},
        headers={"User-Agent": WIKI_USER_AGENT, "Accept": "application/json"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    pages = response.json().get("query", {}).get("pages", {})
    extract = next((p.get("extract", "") for p in pages.values()), "")
    return _clean(_wiki_sections(extract), WIKI_MAX_TEXT) if extract else ""


def _wikipedia_sources(
        session: requests.Session,
        queries: list[str],
        topic: str,
        limit: int = 3,
) -> list[Source]:
    """Intro-level Wikipedia candidates: redirect-resolved titles plus targeted searches."""
    wiki_headers = {"User-Agent": WIKI_USER_AGENT, "Accept": "application/json"}
    candidate_pages: dict[int, dict[str, Any]] = {}

    try:
        direct = session.get(
            "https://en.wikipedia.org/w/api.php",
            params={"action": "query", "titles": "|".join(dict.fromkeys(queries[:4])),
                    "redirects": 1, "prop": "extracts|pageprops", "explaintext": 1,
                    "exintro": 1, "exsentences": 12, "format": "json"},
            headers=wiki_headers, timeout=TIMEOUT,
        )
        direct.raise_for_status()
        for pid, page in direct.json().get("query", {}).get("pages", {}).items():
            if int(pid) > 0:
                page["_rank_boost"] = 100
                candidate_pages[int(pid)] = page
    except (requests.RequestException, ValueError):
        pass

    fetch_limit = min(8, max(4, limit + 2))
    for q in queries[:3]:
        try:
            search = session.get(
                "https://en.wikipedia.org/w/api.php",
                params={"action": "query", "generator": "search", "gsrsearch": q,
                        "gsrlimit": fetch_limit, "gsrnamespace": 0,
                        "prop": "extracts|pageprops", "explaintext": 1,
                        "exintro": 1, "exsentences": 10, "format": "json"},
                headers=wiki_headers, timeout=TIMEOUT,
            )
            search.raise_for_status()
            for pid, page in search.json().get("query", {}).get("pages", {}).items():
                if int(pid) > 0 and int(pid) not in candidate_pages:
                    page["_rank_boost"] = 0
                    candidate_pages[int(pid)] = page
        except (requests.RequestException, ValueError):
            continue

    results: list[Source] = []
    ordered = sorted(candidate_pages.values(),
                     key=lambda p: (-p.get("_rank_boost", 0), p.get("index", 999)))
    for page in ordered:
        if "disambiguation" in page.get("pageprops", {}):
            continue
        title = page.get("title", "").strip()
        extract = page.get("extract", "")
        if not title or not extract or _is_meta_or_list_page(title, topic):
            continue
        text = _clean(_MATH_ARTIFACT_RE.sub("", extract).replace("\n", "\n\n"))
        if not text or _is_irrelevant_pop_culture(title, text, topic):
            continue
        slug = requests.utils.quote(title.replace(" ", "_"), safe="()")
        results.append(Source(title, f"https://en.wikipedia.org/wiki/{slug}", text))
        if len(results) >= limit * 2:
            break
    return results


# --------------------------------------------------------------------------
# Web search
# --------------------------------------------------------------------------

def _search_results(
        session: Any,
        queries: Any = None,
        limit: int = MAX_ARTICLES,
) -> list[tuple[str, str, str]]:
    """DuckDuckGo Lite first, Bing RSS as fallback."""
    if isinstance(session, str):
        query_str = session
        queries_list = [query_str]
        topic_terms = set(queries) if queries and isinstance(queries, (set, list, tuple)) else set(_words(query_str))
    else:
        queries_list = list(queries) if queries else []
        topic_terms = set()

    results: list[tuple[str, str, str]] = []
    seen_urls: set[str] = set()

    try:
        resp = requests.get("https://html.duckduckgo.com/html/", params={"q": queries_list[0]}, timeout=TIMEOUT)
        if resp and getattr(resp, "status_code", 200) == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            for res in soup.select("div.result, table.result"):
                a = res.select_one("a.result__a, a.result-link, a")
                if not a:
                    continue
                href = a.get("href", "")
                title = a.get_text(" ", strip=True)
                snippet_el = res.select_one("a.result__snippet, div.result__snippet")
                snippet = snippet_el.get_text(" ", strip=True) if snippet_el else ""
                combined = (title + " " + snippet).lower()
                if topic_terms and not any(t in combined for t in topic_terms):
                    continue
                if href and href not in seen_urls:
                    seen_urls.add(href)
                    results.append((title, href, snippet))
    except Exception:
        pass

    if results:
        return results

    for query in queries_list[:3]:
        if len(results) >= limit * 2:
            break
        try:
            resp = requests.post("https://lite.duckduckgo.com/lite/",
                                 data={"q": query, "kl": "us-en"}, timeout=TIMEOUT)
            if resp.status_code != 200:
                continue
            soup = BeautifulSoup(resp.text, "html.parser")
            for link in soup.select("a.result-link")[: limit * 3]:
                href = link.get("href", "")
                parsed = urlparse(href)
                if parsed.netloc.endswith("duckduckgo.com") and parsed.path.startswith("/l/"):
                    href = parse_qs(parsed.query).get("uddg", [href])[0]
                href = unquote(href)
                if not _is_safe_public_url(href) or href in seen_urls:
                    continue
                seen_urls.add(href)
                title = link.get_text(" ", strip=True)
                row = link.find_parent("tr")
                snippet = ""
                if row and row.find_next_sibling("tr"):
                    snippet = row.find_next_sibling("tr").get_text(" ", strip=True)
                results.append((title, href, snippet))
        except requests.RequestException:
            pass

    if results:
        return results

    for query in queries_list[:3]:
        try:
            response = requests.get("https://www.bing.com/search",
                                    params={"q": query, "format": "rss", "setmkt": "en-US"},
                                    timeout=TIMEOUT)
            response.raise_for_status()
            root = ET.fromstring(response.content[:MAX_DOWNLOAD_BYTES])
            for item in root.findall(".//item")[: limit * 3]:
                title = item.findtext("title", default="").strip()
                url = item.findtext("link", default="").strip()
                snippet = _clean(item.findtext("description", default=""))
                if title and url and _is_safe_public_url(url) and url not in seen_urls:
                    seen_urls.add(url)
                    results.append((title, url, snippet))
        except (requests.RequestException, ET.ParseError):
            continue
    return results


# --------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------

def _rank_and_dedupe(candidates: list[Source], prof: TopicProfile, limit: int) -> list[Source]:
    topic = prof.topic
    scored: list[tuple[float, Source]] = []
    for src in candidates:
        if _is_irrelevant_pop_culture(src.title, src.text, topic):
            continue
        s = _relevance_score(src.title, src.text, src.url, prof, strict=True)
        _dbg(f"candidate strict={s:.2f} {src.title[:60]!r}")
        if s >= STRICT_RELEVANCE_SCORE:
            scored.append((s, src))

    if len(scored) < 2:
        existing = {_canonical_url(src.url) for _, src in scored}
        for src in candidates:
            if _canonical_url(src.url) in existing or _is_irrelevant_pop_culture(src.title, src.text, topic):
                continue
            s = _relevance_score(src.title, src.text, src.url, prof, strict=False)
            _dbg(f"candidate relaxed={s:.2f} {src.title[:60]!r}")
            if s >= RELAXED_RELEVANCE_SCORE:
                scored.append((s, src))

    scored.sort(key=lambda item: item[0], reverse=True)

    unique: list[Source] = []
    seen_urls: set[str] = set()
    seen_text: set[str] = set()
    for _, source in scored:
        url_key = _canonical_url(source.url)
        text_key = " ".join(source.text.casefold().split())[:250]
        if url_key and url_key not in seen_urls and text_key not in seen_text:
            seen_urls.add(url_key)
            seen_text.add(text_key)
            unique.append(source)
        if len(unique) >= limit:
            break
    return unique


def _expand_wikipedia(session: requests.Session, sources: list[Source], deep: bool) -> None:
    """Replace the intro-only text of the top Wikipedia picks with the full article body."""
    budget = 4 if deep else 2
    for i, src in enumerate(sources):
        if budget <= 0:
            break
        host = (urlparse(src.url).hostname or "").casefold()
        if not host.endswith("wikipedia.org"):
            continue
        budget -= 1
        try:
            full = _wikipedia_full_text(session, src.title)
        except (requests.RequestException, ValueError):
            continue
        if full and len(full) > len(src.text):
            sources[i] = Source(src.title, src.url, full)


def research(topic: str, deep: bool = False,
             extra_queries: list[str] | tuple[str, ...] | None = None) -> Research:
    """Collect, score and deduplicate public sources for a topic."""
    topic = topic.strip()
    if not topic:
        raise STWError("RESEARCH requires a non-empty topic.")

    parts = _split_query(topic)
    if not parts.core:
        raise STWError("RESEARCH requires a topic containing searchable words.")
    extras = tuple(q.strip() for q in (extra_queries or ()) if q and q.strip())
    extras = (*_known_query_expansions(parts), *extras)
    prof = _build_profile(topic, parts, extras)
    wiki_queries, web_queries = _build_queries(topic, parts, extras)

    wiki_limit = 5 if deep else 3
    web_limit = 6 if deep else MAX_ARTICLES
    source_limit = 10 if deep else MAX_SOURCES
    raw_candidates: list[Source] = []
    failures: list[str] = []

    with _build_session() as session:
        try:
            wiki_found = _wikipedia_sources(session, wiki_queries, topic, limit=wiki_limit)
            _dbg("queries wiki:", wiki_queries, "web:", web_queries)
            _dbg("wikipedia candidates:", [s.title for s in wiki_found])
            raw_candidates.extend(wiki_found)
        except (requests.RequestException, ValueError, KeyError) as exc:
            failures.append(f"Wikipedia: {exc}")

        try:
            hits = _search_results(session, web_queries, limit=web_limit)
            _dbg("web search hits:", len(hits))
            for title, url, snippet in hits:
                pre_score = _relevance_score(title, snippet or title, url, prof, strict=False)
                _dbg(f"web hit pre-score={pre_score:.2f} {title[:60]!r} {url}")
                if pre_score < RELAXED_RELEVANCE_SCORE:
                    continue
                try:
                    body = _article_text(session, url, prof)
                except requests.RequestException:
                    body = ""
                text = body or _clean(snippet)
                if not text:
                    continue
                if not _is_english(f"{title} {text}") or _is_irrelevant_pop_culture(title, text, topic):
                    continue
                raw_candidates.append(Source(title or url, url, text))
        except (requests.RequestException, ValueError, STWError) as exc:
            failures.append(f"Web search: {exc}")

        unique = _rank_and_dedupe(raw_candidates, prof, source_limit)
        _expand_wikipedia(session, unique, deep)

    if not unique:
        details = "; ".join(failures) if failures else "No relevant sources matched the query."
        raise STWError(f"Research could not retrieve any sources. {details}")
    return Research(topic, tuple(unique))
