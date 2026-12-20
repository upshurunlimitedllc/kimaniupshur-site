#!/usr/bin/env python3
"""Site lint: stops three known website defects from coming back.

Added 2026-12-11 by Claude Duet (Director of Website Operations) under the GM
directive "Duet routine decision authority and catalog check recovery"
(2026-12-10), as the recurrence-prevention step for that work.

Checks (each fails the run; it never edits the site):
  1. Duplicate book pages: two live title pages (not redirect stubs) that carry
     the same store listing (Amazon ASIN, Apple Books id, Google Play id or
     Payhip product). Make one a redirect stub, or add the pair to HELD_PAIRS
     with the reason it is held.
  2. Non-KJV verse labels: a verse reference labelled with another translation,
     e.g. "(John 3:16, NIV)" or "Proverbs 22:6 (ESV)". KJV is the Scripture
     standard for website copy. Sentences that only say which edition a book
     uses ("quotations are from the NIV") are allowed: they describe the book.
  3. Title spellings: official titles that carry an apostrophe must keep it
     ("The Lord's Supper", "The Lion's Den", "The Lord's Prayer").

Run: python3 tools/site_lint.py   (exit 1 on any finding)
"""
import os, re, sys, html, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECTIONS = ["books", "kids", "teens"]

# Pairs that share a listing but are held for a ruling (not yet confirmed
# duplicates). Remove a pair here once it is redirected or ruled distinct.
HELD_PAIRS = {
    frozenset({"/books/the-empty-tomb-made-simple/", "/kids/the-empty-tomb/"}):
        "distinct editions (adult + kids) sharing one Apple Books product "
        "(id6822437210) per the Apple desk's store record, 2026-12-20; "
        "each page sells its own edition through a different second "
        "retailer — held for the distinct-editions ruling",
    frozenset({"/books/the-golden-rule-made-simple/", "/kids/the-golden-rule/"}):
        "distinct editions (adult + kids) sharing one Apple Books product "
        "(id6821305169) per the Apple desk's store record, 2026-12-20; "
        "the editions carry different Play/Payhip listings — held for "
        "the distinct-editions ruling",
    frozenset({"/books/the-good-samaritan-made-simple/", "/kids/the-good-samaritan/"}):
        "distinct editions (adult + kids) sharing one Apple Books product "
        "(id6822473975); the kids page has carried the shared button "
        "since before 2026-12-20 and the Apple desk confirmed the "
        "listing live for the adult page on 2026-12-20 — held for the "
        "distinct-editions ruling",
}

# Pages whose non-KJV label is held for the separate ESV review (GM ESV notice
# census). Remove once ruled.
HELD_LABEL_PAGES = {
    "kids/elijahs-fire/index.html": "ESV quotation, held for the ESV review",
    "books/launching-kids-made-simple/index.html": "describes the book's ESV edition",
    "books/parenting-toddlers-made-simple/index.html": "describes the book's ESV edition",
}

LISTING = {
    "amazon": r"amazon\.com/dp/([A-Z0-9]{10})",
    "apple": r"books\.apple\.com/[^\"']*?id(\d{6,})",
    "play": r"play\.google\.com/store/books/details\?id=([A-Za-z0-9_-]+)",
    "payhip": r"payhip\.com/b/([A-Za-z0-9]+)",
}
REF = r"(?:[1-3] )?[A-Z][a-z]+(?: of [A-Z][a-z]+)? \d+:\d+(?:[-–]\d+)?"
LABEL = re.compile(r"(" + REF + r")(?:,\s*|\s*\()(NIV|NKJV|ESV|NLT|NASB|CSB|NRSV|AMP|MSG)\)")
TITLES = re.compile(r"\bLords (?:Supper|Prayer)\b|\bLions Den\b")


def is_stub(t):
    return 'http-equiv="refresh"' in t and 'name="robots" content="noindex' in t


def visible(t):
    t = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), t)
    return html.unescape(t).replace('\\"', '"')


def main():
    errs = []
    owners = {}
    for sec in SECTIONS:
        base = os.path.join(ROOT, sec)
        for name in sorted(os.listdir(base)):
            f = os.path.join(base, name, "index.html")
            if not os.path.isfile(f):
                continue
            t = open(f, encoding="utf-8", errors="replace").read()
            if is_stub(t):
                continue
            url = f"/{sec}/{name}/"
            for kind, pat in LISTING.items():
                for lid in set(re.findall(pat, t)):
                    owners.setdefault((kind, lid), set()).add(url)
    seen = set()
    for (kind, lid), urls in sorted(owners.items()):
        if len(urls) < 2:
            continue
        key = frozenset(urls)
        if key in HELD_PAIRS or key in seen:
            continue
        seen.add(key)
        errs.append(f"duplicate pages share {kind} listing {lid}: {sorted(urls)}")

    for f in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
        rel = os.path.relpath(f, ROOT)
        if rel.startswith(".git"):
            continue
        t = open(f, encoding="utf-8", errors="replace").read()
        if is_stub(t):
            continue
        v = visible(t)
        if rel not in HELD_LABEL_PAGES:
            for m in sorted(set(x.group(0) for x in LABEL.finditer(v))):
                errs.append(f"{rel}: non-KJV verse label {m!r} (website quotations use KJV)")
        for m in sorted(set(TITLES.findall(v))):
            errs.append(f"{rel}: title missing its apostrophe: {m!r}")

    if errs:
        print(f"SITE LINT FAILED ({len(errs)}):")
        for e in errs:
            print(" -", e)
        sys.exit(1)
    print("SITE LINT PASSED: no duplicate live pages sharing a store listing; "
          "no non-KJV verse labels; official title apostrophes intact.")


if __name__ == "__main__":
    main()
