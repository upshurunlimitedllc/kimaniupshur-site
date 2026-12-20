#!/usr/bin/env python3
"""Missing-button check: stops the "live at the store, missing on the site"
defect from coming back.

Added 2026-12-20 under the owner's missing-button directive (the Sports
Medicine and Psychology Featured Reads card carried no Apple Books button
although the book was live on Apple and its own book page carried the
button). The older pipeline legs only ever checked destinations of buttons
that EXIST; a button that is missing entirely was structurally invisible to
them. This leg compares what is proven live against what is rendered.

HOW IT WORKS
  * Every surface that renders purchase buttons for a title is extracted:
      - title pages (any non-stub HTML page; buttons are the anchors
        carrying a buybtn class — the uu-buybtn and legacy buybtn forms.
        free-books/ pages list their retailers in plain anchors, so those
        pages are read whole),
      - the homepage Featured Reads cards (the FEATURED_BUTTONS dataset in
        index.html, keyed by book-page URL),
      - the Spanish shelf's featured cards (es/libros/index.html cards,
        keyed by book-page URL),
      - the audiobooks shelf cards (audiobooks/index.html cards, keyed by
        book-page URL; that shelf renders exactly one button per title —
        the Google Play audiobook — so cards are compared on play_audio
        only).
  * Pages that share any store listing ID are the same book (a "cluster":
    a canonical page plus alias/edition pages and same-book surfaces).
    Cards attach to the cluster of the page they link.
  * LIVE EVIDENCE for a cluster = every listing (retailer + ID) rendered
    for that book on ANY of its surfaces, plus any listing supplied by an
    external live list (below). A destination proven anywhere is treated
    as live for the whole cluster.
  * DEFECTS (each fails the run, same standing as a broken link):
      missing button   a surface renders the title but has no button for
                       a retailer the evidence proves live;
      divergent listing a surface carries a different listing ID for a
                       retailer than the cluster's canonical page (a
                       stale or wrong button);
      shelf gap        a book page proves a Google Play audiobook live
                       but the audiobooks shelf has no card for it (or
                       vice versa: a card whose own page lacks the
                       button — covered by the divergent/missing rules
                       through the cluster).
  * Surfaces that render no purchase buttons at all (cover-tile shelves,
    the search grid, the bookshelf carousel, category pages, the A-Z
    index, the price index) cannot carry this defect: their tiles link to
    the book pages, whose buttons this leg checks. They are listed in the
    run's surface census so the coverage is explicit.

EDITION SPLITS
  Pages that share a listing are clustered as one book — unless their
  other buttons mark them as distinct editions (an adult page and a
  kids page sharing one Apple Books product but selling their own
  edition through different second retailers). A pair is edition-split
  on a retailer conflict (same retailer, different listing) or a
  bidirectional lack (each page carries a retailer the other lacks);
  a one-directional lack is the missing-button defect itself and still
  merges. Split pairs print as notes; no evidence crosses between them.

EXEMPTIONS
  Ruled exceptions live in EXEMPTIONS below with their reasons, in the
  style of site_lint.py's HELD_PAIRS. An exemption names the surface, the
  retailer and the ruling; remove it when the ruling changes.

EXTERNAL LIVE LIST (the Apple desk's catalog of record plugs in here)
  Run with:  python3 tools/missing_button_check.py --live-list FILE.json
  (or place the file at tools/live_list.json and it is read automatically;
  tools/live_list.example.json shows the format). Format:
    {"source": "Apple desk catalog of record, 2026-12-..",
     "entries": [
       {"retailer": "apple",            # amazon|apple|play_books|
                                        # play_audio|payhip|gumroad
        "id": "6840592511",             # the store listing ID ...
        "url": "https://books.apple.com/us/book/.../id6840592511",
                                        # ... or the full listing URL
        "page": "/books/<slug>/",       # optional: the book's page
        "title": "Optional Title"}      # optional: matched to a page by
     ]}                                 # normalized title when no page
  An entry is matched to a cluster by listing ID first, then by page,
  then by unique title. Matched entries add live evidence to the cluster
  (so a button missing everywhere for a proven-live listing is reported
  on the book's own page). An entry that matches nothing is reported as
  "live at the store, no page on the site" — a defect of the same class.
  An entry may carry "status": "live" (the default — store evidence,
  checked as above), "id_confirmed_not_listed" (the supplying desk has
  confirmed the listing ID but the store page is not public yet:
  reported in a WATCH section of the run, never a defect and never
  evidence — the button is wired when the desk confirms the listing
  live), or "no_public_record" (the desk found no store record for the
  title: counted in the run summary only). tools/live_list.json as
  shipped carries the Apple desk's 2026-12-20 class results (90 live ·
  21 id-confirmed-not-listed · 335 no public record) in these terms.

Run: python3 tools/missing_button_check.py [--live-list FILE]
     [--report FILE]   (exit 1 on any non-exempt defect)
"""
import collections, glob, json, os, re, sys
from html import unescape as html_unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RETAIL = {
    "amazon": re.compile(r"amazon\.com/(?:dp|gp/product)/([A-Z0-9]{10})"),
    "apple": re.compile(r"books\.apple\.com/[^\"']*?id(\d{6,})"),
    "play_books": re.compile(
        r"play\.google\.com/store/books/details(?:/[^?\"']*)?\?id=([A-Za-z0-9_-]+)"),
    "play_audio": re.compile(
        r"play\.google\.com/store/audiobooks/details(?:/[^?\"']*)?\?id=([A-Za-z0-9_-]+)"),
    "payhip": re.compile(r"payhip\.com/b/([A-Za-z0-9]+)"),
    "gumroad": re.compile(r"gumroad\.com/l/([A-Za-z0-9_-]+)"),
}
RETAIL_LABEL = {
    "amazon": "Amazon", "apple": "Apple Books", "play_books": "Google Play",
    "play_audio": "Google Play audiobook", "payhip": "Payhip",
    "gumroad": "Gumroad",
}
ANCH = re.compile(r'<a\s[^>]*href="([^"]+)"[^>]*>', re.S)

# Ruled exemptions: (surface key, retailer) -> reason. Surface keys are the
# page path for pages, or the card surface name for cards.
EXEMPTIONS = {
    ("free-books/salvation/index.html", "amazon"):
        "Withheld while the site-wide Amazon-hide switch (PR #1848) is "
        "off: this page's 'Also free at' line uses plain anchors the "
        "switch does not govern, so adding the entry now would render a "
        "visible Amazon button against the owner's 2026-12-20 directive. "
        "The book page carries the Amazon entry in its data. Revisit "
        "when the switch restores Amazon site-wide.",
    ("books/glp-1-weight-loss-injections-made-simple/index.html", "play_audio"):
        "Contained title: the GLP-1 audiobook was suspended at the store "
        "(defective narration, 2026-12-18 register R-001); its absence "
        "from the audiobooks shelf is intentional while contained. The "
        "book page's own Listen button is the page's data of record.",
}

# Pages that link store listings without rendering a purchase-button group
# for a single title (multi-title landings, curriculum storefront): not
# button surfaces; their links are not compared.
NON_BUTTON_PAGES = {
    "salvation/index.html":
        "multi-title Salvation landing; plain Play links, no buy box",
    "homeschool-resources/index.html":
        "curriculum storefront index; its Payhip link is a curriculum "
        "product, not a book button",
}


def is_stub(t):
    return 'http-equiv="refresh"' in t and 'name="robots" content="noindex' in t


def listings(text, mode):
    out = collections.defaultdict(set)
    for m in ANCH.finditer(text):
        href, tag = m.group(1), m.group(0)
        if mode == "buybtn" and "buybtn" not in tag and 'class="btn"' not in tag:
            continue
        for r, p in RETAIL.items():
            mm = p.search(href)
            if mm:
                out[r].add(mm.group(1))
    return {r: set(v) for r, v in out.items()}


def url_of(rel):
    return "/" + rel.replace("index.html", "")


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8", errors="replace").read()


def collect_surfaces():
    """Returns (pages, cards): pages maps rel path -> {retailer: ids};
    cards is a list of (kind, page_url, surface_name, {retailer: ids})."""
    pages, cards = {}, []
    skip = {"audiobooks/index.html", "es/libros/index.html"}
    for f in sorted(glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)):
        rel = os.path.relpath(f, ROOT)
        if rel in skip or rel in NON_BUTTON_PAGES:
            continue
        t = open(f, encoding="utf-8", errors="replace").read()
        if is_stub(t):
            continue
        s = listings(t, "any") if rel.startswith("free-books/") else listings(t, "buybtn")
        if s:
            pages[rel] = s
    ab = read("audiobooks/index.html")
    for block in re.split(r'(?=<div class="card">)', ab):
        pm = re.search(r'href="(/[^"]+/)"', block)
        s = listings(block, "any")
        if pm and "play_audio" in s:
            cards.append(("audio", pm.group(1),
                          "audiobooks/index.html card " + pm.group(1), s))
    es = read("es/libros/index.html")
    # The Spanish shelf's featured cards are keyed by their <h3> title,
    # matched to the ES book page carrying that exact <h1> (the cards'
    # cover figures and "next book" links sit outside the card divs, so
    # link position cannot key them).
    es_titles = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "es", "libros", "*", "index.html"))):
        t = open(f, encoding="utf-8", errors="replace").read()
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
        if h1:
            name = re.sub(r"\s+", " ", html_unescape(
                re.sub(r"<[^>]+>", "", h1.group(1)))).strip()
            es_titles[name] = url_of(os.path.relpath(f, ROOT))
    for block in re.split(r'(?=<div class="card")', es):
        s = listings(block, "buybtn")
        if not s:
            continue
        h3 = re.search(r"<h3>(.*?)</h3>", block, re.S)
        if not h3:
            continue
        name = re.sub(r"\s+", " ", html_unescape(
            re.sub(r"<[^>]+>", "", h3.group(1)))).strip()
        if name in es_titles:
            cards.append(("es", es_titles[name],
                          "es/libros/index.html card " + es_titles[name], s))
    idx = read("index.html")
    m = re.search(r"var FEATURED_BUTTONS = (\{.*?\});", idx, re.S)
    if m:
        for km in re.finditer(r'"(/[^"]+)": \[(.*?)\]', m.group(1), re.S):
            s = collections.defaultdict(set)
            for um in re.finditer(r'u: "([^"]+)"', km.group(2)):
                for r, p in RETAIL.items():
                    mm = p.search(um.group(1))
                    if mm:
                        s[r].add(mm.group(1))
            cards.append(("featured", km.group(1),
                          "homepage Featured Reads card " + km.group(1),
                          {r: set(v) for r, v in s.items()}))
    return pages, cards


def base_title(title):
    t = html_unescape(title or "").split(":", 1)[0]
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def load_live_list(argv):
    path = None
    if "--live-list" in argv:
        path = argv[argv.index("--live-list") + 1]
    elif os.path.isfile(os.path.join(ROOT, "tools", "live_list.json")):
        path = os.path.join(ROOT, "tools", "live_list.json")
    if not path:
        return None, []
    data = json.load(open(path, encoding="utf-8"))
    return data.get("source", path), data.get("entries", [])


def main():
    argv = sys.argv[1:]
    pages, cards = collect_surfaces()
    page_by_url = {url_of(r): r for r in pages}

    # --- clusters over pages (same book = shares a listing ID) ---
    parent = {}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    id2page = collections.defaultdict(set)
    for rel, s in pages.items():
        parent.setdefault(rel, rel)
        for r, ids in s.items():
            for i in ids:
                id2page[(r, i)].add(rel)
    # Edition split: two pages that share a listing are the same book —
    # UNLESS their other buttons mark them as distinct editions of it
    # (an adult page and a kids page that share one Apple Books product
    # but sell their own edition through different second retailers —
    # a pattern the store itself creates and the site has long carried,
    # e.g. The Good Samaritan). A pair is edition-split when it CONFLICTS
    # on a retailer (same retailer, different listing) or when EACH page
    # carries a retailer the other lacks entirely (bidirectional lack).
    # A one-directional lack is the missing-button defect itself and
    # still merges. Split pairs are reported as notes, never defects,
    # and no evidence crosses between them.
    def edition_split(a, b):
        sa, sb = pages[a], pages[b]
        for r in sa:
            if r in sb and not (sa[r] & sb[r]):
                return True
        lack_ab = any(r not in sb for r in sa)
        lack_ba = any(r not in sa for r in sb)
        return lack_ab and lack_ba

    split_notes = []
    for (r, lid), ss in sorted(id2page.items()):
        ss = sorted(ss)
        for o in ss[1:]:
            if edition_split(ss[0], o):
                split_notes.append(
                    f"edition split: {ss[0]} and {o} share "
                    f"{RETAIL_LABEL[r]} listing {lid} but carry "
                    f"edition-split retailer sets — treated as distinct "
                    f"editions; evidence not cross-applied")
            else:
                union(ss[0], o)
    clusters = collections.defaultdict(list)
    for rel in pages:
        clusters[find(rel)].append(rel)
    SEC = {"books": 0, "kids": 1, "teens": 2, "es": 3, "free-books": 4}

    def canon(members):
        return sorted(members, key=lambda r: (SEC.get(r.split("/")[0], 9), r))[0]

    card_by_page = collections.defaultdict(list)
    for kind, url, name, s in cards:
        card_by_page[url].append((kind, name, s))

    # --- external live-list evidence ---
    source, entries = load_live_list(argv)
    live_extra = collections.defaultdict(lambda: collections.defaultdict(set))
    live_unmatched = []
    title2pages = collections.defaultdict(set)
    manifest_p = os.path.join(ROOT, "catalog", "manifest.json")
    if os.path.isfile(manifest_p):
        for t in json.load(open(manifest_p, encoding="utf-8"))["titles"]:
            title2pages[base_title(t["title"])].add(t["url"])
    watch, npr_count = [], 0
    for e in entries:
        r = e["retailer"]
        status = e.get("status", "live")
        if status == "no_public_record":
            npr_count += 1
            continue
        if status == "id_confirmed_not_listed":
            watch.append(e)
            continue
        lid = e.get("id")
        if not lid and e.get("url"):
            mm = RETAIL[r].search(e["url"])
            lid = mm.group(1) if mm else None
        if not lid:
            live_unmatched.append((r, e.get("url") or e.get("title") or "?", source))
            continue
        target = None
        if (r, lid) in id2page:
            target = find(sorted(id2page[(r, lid)])[0])
        elif e.get("page") in page_by_url:
            target = find(page_by_url[e["page"]])
        elif e.get("title") and len(title2pages.get(base_title(e["title"]), [])) == 1:
            u = next(iter(title2pages[base_title(e["title"])]))
            if u in page_by_url:
                target = find(page_by_url[u])
        if target is None:
            live_unmatched.append((r, lid, source))
        else:
            live_extra[target][r].add(lid)

    defects, notes = [], []

    def exempt(surface, retailer):
        return (surface, retailer) in EXEMPTIONS

    for root, members in sorted(clusters.items()):
        cp = canon(members)
        ev = collections.defaultdict(set)
        for rel in members:
            for r, ids in pages[rel].items():
                ev[r] |= ids
        for rel in members:
            for _, _, s in card_by_page.get(url_of(rel), []):
                for r, ids in s.items():
                    ev[r] |= ids
        for r, ids in live_extra.get(root, {}).items():
            ev[r] |= ids
        label = pages and cp
        for rel in members:
            for r, ids in sorted(ev.items()):
                mine = pages[rel].get(r, set())
                if not mine:
                    if exempt(rel, r):
                        notes.append(f"exempt: {rel} x {r} — {EXEMPTIONS[(rel, r)]}")
                    else:
                        defects.append(
                            f"missing button: {rel} has no {RETAIL_LABEL[r]} button, "
                            f"but listing {sorted(ids)} is proven live by {cp}")
                elif mine != ids and pages[cp].get(r, set()) != mine:
                    defects.append(
                        f"divergent listing: {rel} carries {RETAIL_LABEL[r]} "
                        f"{sorted(mine)}, canonical page {cp} carries "
                        f"{sorted(pages[cp].get(r, set()))}")
        for rel in members:
            for kind, name, s in card_by_page.get(url_of(rel), []):
                scope = ["play_audio"] if kind == "audio" else sorted(ev.keys())
                for r in scope:
                    if r not in ev:
                        continue
                    mine = s.get(r, set())
                    if not mine:
                        if exempt(name, r):
                            notes.append(f"exempt: {name} x {r}")
                        else:
                            defects.append(
                                f"missing button: {name} has no {RETAIL_LABEL[r]} "
                                f"button, but listing {sorted(ev[r])} is proven "
                                f"live by {cp}")
                    elif mine != ev[r] and pages[cp].get(r, set()) != mine:
                        defects.append(
                            f"divergent listing: {name} carries {RETAIL_LABEL[r]} "
                            f"{sorted(mine)}, canonical page {cp} carries "
                            f"{sorted(pages[cp].get(r, set()))}")
    # --- audiobooks shelf coverage (per book, not per page: any page of
    # the book may carry the Listen button; the shelf needs one card for
    # the book, keyed by any of its pages — in practice the canonical) ---
    card_urls = {u for kind, u, _, _ in cards if kind == "audio"}
    for root, members in sorted(clusters.items()):
        audio = set()
        for rel in members:
            audio |= pages[rel].get("play_audio", set())
        if not audio:
            continue
        books_members = [r for r in members
                          if r.split("/")[0] in ("books", "kids", "teens")]
        if not books_members:
            continue
        cp = canon(members)
        if any(url_of(r) in card_urls for r in members):
            continue
        if exempt(cp, "play_audio"):
            notes.append(f"exempt: audiobooks shelf has no card for {cp} — "
                         f"{EXEMPTIONS[(cp, 'play_audio')]}")
        else:
            defects.append(
                f"shelf gap: {cp} proves a Google Play audiobook live "
                f"({sorted(audio)}) but audiobooks/index.html has no card "
                f"for it")
    for r, lid, src in live_unmatched:
        defects.append(
            f"live at the store, no page on the site: {RETAIL_LABEL[r]} "
            f"listing {lid} (per {src}) matches no book page")

    print(f"missing-button check: {len(pages)} button pages, "
          f"{len(cards)} shelf/featured cards, {len(clusters)} books "
          f"(clusters) compared")
    if source:
        print(f"external live list: {source} ({len(entries)} entries)")
    if watch:
        print(f"WATCH — ID confirmed, not yet listed ({len(watch)}; "
              f"buttons wire when the desk confirms the store page live; "
              f"not defects):")
        for e in sorted(watch, key=lambda x: x.get("page") or ""):
            print(f" - {e.get('title') or e.get('page')} — "
                  f"{RETAIL_LABEL[e['retailer']]} id {e.get('id')} "
                  f"({e.get('page')})")
    if npr_count:
        print(f"external live list: {npr_count} titles with no public "
              f"store record (informational; no button expected)")
    for n in split_notes:
        print(" -", n)
    for n in notes:
        print(" -", n)
    if defects:
        print(f"MISSING-BUTTON CHECK FAILED ({len(defects)}):")
        for d in defects:
            print(" -", d)
        return 1
    print("MISSING-BUTTON CHECK PASSED: every proven-live listing is "
          "buttoned on every surface that renders its book.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
