#!/usr/bin/env python3
"""build_catalog.py — ONE catalog manifest + generation/validation for upshurunlimitedllc.com.

Authoritative source = the published title pages on disk (books/, kids/, teens/).
Everything else is DERIVED from them:

  catalog/manifest.json     the single catalog manifest (this script writes it)
  bookshelf/books-data.js   the 3D bookshelf carousel data (regenerated)
  index.html FEATURED_BUTTONS  the homepage Featured Reads cards' buy
                            buttons, regenerated from each featured book's
                            own page (the cards render from this dataset,
                            NOT from the pages — owner directive
                            2026-12-20: a card can never again disagree
                            with its book page; --check fails on drift)
  bookshelf/thumbs/*.jpg    cover thumbnails for carousel entries (generated)
  index.html                homepage search wiring verified (the homepage
                            maps the shared assets/search-index.js dataset;
                            no inline const BOOKS array remains to sync)
  books/index.html          A-Z index sections regenerated (adult books)
  sitemap.xml               redirect-stub URLs removed

Rules (owner directive 2026-10-15):
  * SHELF EXCLUSION (owner directive 2026-10-30, storefront shelf cleanup):
    titles in SHELF_EXCLUDED_SLUGS are published pages whose books are not
    for sale in any format. Their pages, covers, manifest records, A-Z
    index entries and sitemap entries are PRESERVED; they are excluded
    only from shopping-shelf membership (this carousel, the homepage /
    search dataset in assets/search-index.js, and the static category
    grids). The same list is recorded in tools/SHELF_EXCLUSIONS.md; the
    website sync program applies it to the surfaces it regenerates. When
    an excluded title is published for sale, remove its slug here and
    from that note in the same pass that wires its purchase links.
  * Redirect stubs (noindex meta-refresh pages) are NOT titles; they are
    recorded in the manifest's "stubs" list with their canonical target.
  * A book with no cover file keeps an honest missing-cover status
    (img = null). Covers are never fabricated.
  * Purchase status in the manifest is measured from each page's own
    verified direct retailer links; Coming Soon / unavailable books are
    never marked purchasable.
  * Existing carousel/search/A-Z display texts are preserved verbatim;
    only missing entries are added and stub entries removed.

Usage:
  python3 tools/build_catalog.py           # regenerate everything + report
  python3 tools/build_catalog.py --check   # validate only; exit 1 on drift
"""
import json, os, re, sys
from html import unescape as html_unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECTIONS = ["books", "kids", "teens"]
PURCHASE_PATTERNS = [
    r"play\.google\.com/store/(?:books|audiobooks)/details",
    r"books\.apple\.com/[^\s\"']*id\d{6,}",
    r"payhip\.com/b/[\w\-]+",
    r"gumroad\.com/l/[\w\-]+",
    r"amazon\.com/(?:dp|gp/product)/[A-Z0-9]{10}",
]
SHELF_EXCLUDED_SLUGS = {  # not for sale in any format — see docstring rule
    "adaptive-behavior-made-simple",
    "adaptive-decision-making-made-simple",
    "adaptive-leadership-made-simple",
    "adaptive-thinking-made-simple",
    "ai-and-business-made-simple",
    "ai-and-cryptocurrency-made-simple",
    "attention-control-made-simple",
    "attention-systems-made-simple",
    "behavioral-economics-made-simple",
    "behavioral-intelligence-made-simple",
    "cognitive-adaptation-made-simple",
    "cognitive-friction-made-simple",
    "cognitive-systems-made-simple",
    "competition-made-simple",
    "dating-made-simple",
    "decision-clarity-made-simple",
    "decision-pressure-made-simple",
    "decision-systems-made-simple",
    "hidden-errors-made-simple",
    "high-quality-thinking-made-simple",
    "human-behavior-made-simple",
    "human-systems-made-simple",
    "in-laws-made-simple",
    "info-ecology-made-simple",
    "info-filtering-made-simple",
    "info-war-made-simple",
    "information-dynamics-made-simple",
    "information-strategy-made-simple",
    "lie-detector-made-simple",
    "machine-learning-made-simple",
    "mental-clarity-made-simple",
    "mental-frameworks-made-simple",
    "mental-recovery-made-simple",
    "minimalist-made-simple",
    "nuclear-energy-made-simple",
    "podcasts-made-simple",
    "psychological-resilience-made-simple",
    "quitting-made-simple",
    "rejection-made-simple",
    "resilient-systems-made-simple",
    "resilient-thinking-made-simple",
    "strategic-judgment-made-simple",
    "strategic-systems-made-simple",
    "strategic-thinking-under-pressure-made-simple",
    "wheres-my-money-made-simple",
    "why-you-cant-focus-made-simple",
    "why-your-decisions-fail",
    "you-are-the-bottleneck",
    "your-attention-is-being-sold",
    "youre-overthinking-everything",
}
# Not-yet-available titles (S-01, PR #1782, 2026-12-10): these pages have no
# purchase path anywhere checked. GM ruling "A-Z catalog inclusion and
# availability checks" (2026-12-10) keeps them in the A-Z list under the CEO
# October 30 rule, marked with an accurate "not yet available" status, with
# no price and no purchase link; they stay out of the search dataset. Their
# pages, covers and manifest records are preserved. When a title goes on
# sale, remove its slug here in the same pass that wires its purchase links.
AZ_PULLED_SLUGS = {  # listed in A-Z as not yet available until a live edition is verified
    "adaptive-behavior-made-simple",
    "adaptive-decision-making-made-simple",
    "adaptive-leadership-made-simple",
    "adaptive-thinking-made-simple",
    "ai-and-cryptocurrency-made-simple",
    "attention-control-made-simple",
    "attention-systems-made-simple",
    "behavioral-economics-made-simple",
    "behavioral-intelligence-made-simple",
    "cognitive-adaptation-made-simple",
    "cognitive-friction-made-simple",
    "cognitive-systems-made-simple",
    "competition-made-simple",
    "decision-clarity-made-simple",
    "decision-pressure-made-simple",
    "decision-process-design-made-simple",
    "decision-systems-made-simple",
    "hidden-errors-made-simple",
    "high-quality-thinking-made-simple",
    "human-behavior-made-simple",
    "human-systems-made-simple",
    "information-dynamics-made-simple",
    "information-strategy-made-simple",
    "lie-detector-made-simple",
    "math-made-simple",
    "mental-clarity-made-simple",
    "mental-frameworks-made-simple",
    "mental-recovery-made-simple",
    "psychological-resilience-made-simple",
    "resilient-systems-made-simple",
    "resilient-thinking-made-simple",
    "strategic-judgment-made-simple",
    "strategic-systems-made-simple",
    "strategic-thinking-under-pressure-made-simple",
    "wheres-my-money-made-simple",
    "why-your-decisions-fail",
    "you-are-the-bottleneck",
    "your-attention-is-being-sold",
    "youre-overthinking-everything",
}
# Separate editions that share a slug and base title with an earlier
# section's page but are genuinely different books (own text, own cover,
# own bookshelf card). They are never treated as aliases.
AZ_UNAVAILABLE_LABEL = (' <span class="az-status" style="font-size:.85em;color:#6B7480">'
                        '(not yet available)</span>')
DISTINCT_EDITION_URLS = {
    "/teens/salvation/",  # teen edition, distinct from /kids/salvation/
}
COLLECTION_LABELS = {  # homepage-search display names per collection id
    "christian-living": "Christian Living", "bible-study": "Bible Study",
    "faith-doctrine": "Faith & Doctrine", "prayer-worship": "Prayer & Worship",
    "church-ministry": "Church & Ministry", "bible-people": "Bible People & Stories",
    "family-relationships": "Family & Relationships",
    "personal-growth": "Personal Growth", "business-leadership": "Business & Leadership",
    "money-finance": "Money & Finance", "health-wellness": "Health & Wellness",
    "tech-ai": "Tech & AI", "fiction": "Fiction", "box-sets": "Box Sets & Collections",
    "kids": "Kids (Ages 6-12)", "teens": "Teens (13-18)", "all": "Books",
}


def clean_title(h1):
    t = re.sub(r"<[^>]+>", "", h1 or "")
    return re.sub(r"\s+", " ", t).strip()


def base_title(title):
    """Base title for same-book detection: entity-decoded, subtitle
    (everything after the first ':') dropped, case/punctuation folded.
    'It&#x27;s Okay to Fail: Failure, Grace, and Getting Back Up' and
    'It&#x27;s Okay to Fail' share the base 'it s okay to fail'."""
    t = html_unescape(title or "").split(":", 1)[0]
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def alias_urls(titles):
    """URLs of pages that duplicate the SAME book (same slug, same base
    title) already published in an earlier-scanned section. Scan order is
    books/ < kids/ < teens/, so the first page of a slug is canonical and
    any later same-book page is an alias: the page stays live, but it gets
    no second bookshelf entry. A repeated slug whose base title DIFFERS is
    a genuine collision (two different books) and is never an alias."""
    seen, aliases = {}, set()
    for url in sorted(titles):
        t = titles[url]
        slug = t["slug"]
        if slug in seen:
            if url in DISTINCT_EDITION_URLS:
                continue
            if base_title(seen[slug]["title"]) == base_title(t["title"]):
                aliases.add(url)
        else:
            seen[slug] = t
    return aliases


def scan_pages():
    titles, stubs = {}, {}
    for section in SECTIONS:
        base = os.path.join(ROOT, section)
        for name in sorted(os.listdir(base)):
            f = os.path.join(base, name, "index.html")
            if not os.path.isfile(f):
                continue
            html = open(f, encoding="utf-8", errors="replace").read()
            url = f"/{section}/{name}/"
            m = re.search(r'http-equiv="refresh"\s+content="0;url=([^"]+)"', html)
            if m and 'name="robots" content="noindex' in html:
                stubs[url] = {"url": url, "canonical": m.group(1),
                              "file": f"{section}/{name}/index.html"}
                continue
            h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
            og = re.search(r'property="og:image" content="([^"]+)"', html)
            cover = None
            if og:
                cover = re.sub(r"https://(?:kimaniupshur\.com|upshurunlimitedllc\.com)", "", og.group(1))
                if not os.path.isfile(os.path.join(ROOT, cover.lstrip("/"))):
                    cover = None
            nlinks = sum(len(re.findall(p, html)) for p in PURCHASE_PATTERNS)
            cats = [c for c in re.findall(r'href="/categories/([a-z0-9\-]+)/"', html)]
            titles[url] = {
                "slug": name, "title": clean_title(h1.group(1) if h1 else name),
                "url": url, "section": section,
                "cover": cover, "has_cover": cover is not None,
                "purchase_links": nlinks, "purchasable": nlinks > 0,
                "coming_soon": ("Coming Soon" in html and nlinks == 0),
                "category_links": cats,
            }
    return titles, stubs


def load_bookshelf():
    raw = open(os.path.join(ROOT, "bookshelf/books-data.js"), encoding="utf-8").read()
    return json.loads(raw.replace("window.BOOKSHELF_DATA=", "", 1).rstrip().rstrip(";"))


def main():
    check_only = "--check" in sys.argv
    titles, stubs = scan_pages()
    bd = load_bookshelf()
    coll_ids = [c["id"] for c in bd["collections"]]
    books, order = bd["books"], bd["order"]

    # --- drop stub entries (e.g. agi-made-simple duplicates its canonical) ---
    removed = []
    by_url = {b["u"]: s for s, b in books.items()}
    for surl in stubs:
        if surl in by_url:
            s = by_url[surl]
            removed.append(s)
            del books[s]
            for cid in order:
                if s in order[cid]:
                    order[cid].remove(s)

    # --- add missing titles ---
    have = {b["u"] for b in books.values()}
    # Canonical page per slug = first in sorted-URL order, which follows
    # the section scan order (books/ before kids/ before teens/).
    canon = {}
    for url in sorted(titles):
        canon.setdefault(titles[url]["slug"], titles[url])
    added, unmapped = [], []
    for url in sorted(titles):
        t = titles[url]
        if url in have:
            continue
        slug = t["slug"]
        if slug in books:
            # Slug already catalogued: either this page is a duplicate of
            # the SAME book in another section, or a genuinely different
            # book reuses the slug (a real collision — keep failing loud).
            entry = books[slug]
            et = (titles[entry["u"]]["title"] if entry["u"] in titles
                  else entry["t"])
            assert base_title(et) == base_title(t["title"]), \
                f"slug key collision: {slug}"
            ct = canon[slug]
            if entry["u"] == ct["url"]:
                continue  # alias page; the canonical entry already stands
            # The entry predates the canonical page and points at the
            # alias: repoint it so the first-section page is the single
            # bookshelf entry, placed exactly as a fresh add would be.
            for cid in order:
                if slug in order[cid]:
                    order[cid].remove(slug)
            books[slug] = {"t": ct["title"], "u": ct["url"],
                           "img": f"/bookshelf/thumbs/{slug}.jpg"
                                  if ct["has_cover"] else None}
            if ct["section"] == "books":
                order["all"].append(slug)
                cat = next((c for c in ct["category_links"]
                            if c in coll_ids and c not in ("all", "kids", "teens")), None)
                if cat:
                    order[cat].append(slug)
                else:
                    unmapped.append(ct["url"])
            else:
                order[ct["section"]].append(slug)
            added.append(ct["url"])
            continue
        img = f"/bookshelf/thumbs/{slug}.jpg" if t["has_cover"] else None
        books[slug] = {"t": t["title"], "u": url, "img": img}
        if t["section"] == "books":
            order["all"].append(slug)
            cat = next((c for c in t["category_links"]
                        if c in coll_ids and c not in ("all", "kids", "teens")), None)
            if cat:
                order[cat].append(slug)
            else:
                unmapped.append(url)
        else:
            order[t["section"]].append(slug)
        added.append(url)

    # --- page-link primacy ---
    # A title whose page declares exactly ONE category belongs to that
    # category, even if a stale carousel membership says otherwise.
    # (Fixes the tranche template defect that filed 12 titles under
    # Faith & Doctrine, + 1 legacy case: Overcoming Addiction.)
    for url, t in titles.items():
        distinct = sorted(set(t["category_links"]))
        if t["section"] != "books" or len(distinct) != 1:
            continue
        cat = distinct[0]
        if cat not in coll_ids or cat in ("all", "kids", "teens"):
            continue
        for cid in order:
            if cid not in ("all", "kids", "teens") and t["slug"] in order[cid]:
                order[cid].remove(t["slug"])
        if t["slug"] not in order[cat]:
            order[cat].append(t["slug"])

    # --- shelf exclusion (owner directive 2026-10-30) ---
    # Not-for-sale titles keep their pages and manifest records but hold
    # no carousel membership. Applied after every add/primacy pass so a
    # regeneration can never re-shelve them.
    for slug in sorted(SHELF_EXCLUDED_SLUGS):
        books.pop(slug, None)
        for cid in order:
            if slug in order[cid]:
                order[cid].remove(slug)

    for cid in order:  # deterministic: slug-sorted lists
        order[cid] = sorted(set(order[cid]))
    books = {k: books[k] for k in sorted(books)}
    for c in bd["collections"]:
        ss = order[c["id"]]
        c["count"] = len(ss)
        c["withCovers"] = sum(1 for s in ss if books[s].get("img"))

    # Collection per title, from the FINAL orders: topical collections win;
    # the 'all'/'kids'/'teens' shelves are fallbacks only. (Two passes —
    # a single first-match pass lets the 'all' shelf shadow real topics.)
    slug_coll = {}
    for c in bd["collections"]:
        if c["id"] in ("all", "kids", "teens"):
            continue
        for s in order[c["id"]]:
            slug_coll.setdefault(s, c["id"])
    for t in titles.values():
        if t["slug"] not in slug_coll:
            slug_coll[t["slug"]] = t["section"] if t["section"] in ("kids", "teens") else "all"
        t["collection"] = slug_coll[t["slug"]]

    manifest = {
        "generated_from": "published title pages on disk (books/, kids/, teens/)",
        "counts": {
            "unique_published_titles": len(titles),
            "redirect_stubs_excluded": len(stubs),
            "carousel_entries": len(books),
            "carousel_with_covers": sum(1 for b in books.values() if b.get("img")),
            "missing_covers": [t["url"] for t in titles.values() if not t["has_cover"]],
        },
        "titles": [titles[u] for u in sorted(titles)],
        "stubs": [stubs[u] for u in sorted(stubs)],
    }

    if check_only:
        errs = validate(bd, titles, stubs)
        print("\n".join(errs) if errs else "CHECK PASS: all catalog surfaces agree")
        return 1 if errs else 0

    # --- thumbs for new entries ---
    for url in added:
        t = titles[url]
        if t["has_cover"]:
            src = os.path.join(ROOT, t["cover"].lstrip("/"))
            dst = os.path.join(ROOT, "bookshelf/thumbs", t["slug"] + ".jpg")
            from PIL import Image  # only a full build writes thumbnails; --check needs no Pillow
            im = Image.open(src).convert("RGB")
            im.resize((440, 704), Image.LANCZOS).save(dst, quality=85, optimize=True)

    # --- books-data.js ---
    out = "window.BOOKSHELF_DATA=" + json.dumps(
        {"pageBase": bd["pageBase"], "collections": bd["collections"],
         "books": books, "order": order},
        separators=(",", ":"), ensure_ascii=False) + ";\n"
    open(os.path.join(ROOT, "bookshelf/books-data.js"), "w", encoding="utf-8").write(out)

    sync_homepage_search(titles)
    sync_featured_buttons()
    sync_az_index(titles, stubs)
    sync_sitemap(stubs)

    os.makedirs(os.path.join(ROOT, "catalog"), exist_ok=True)
    json.dump(manifest, open(os.path.join(ROOT, "catalog/manifest.json"), "w"),
              indent=1, ensure_ascii=False)

    print(f"titles={len(titles)} stubs={len(stubs)} carousel={len(books)} "
          f"covers={manifest['counts']['carousel_with_covers']}")
    print(f"added={len(added)} removed_stub_entries={removed} unmapped={unmapped}")
    errs = validate(load_bookshelf(), titles, stubs)
    print("\n".join(errs) if errs else "VALIDATION PASS")
    return 0 if not errs else 1


FEATURED_DEFAULT_REL = "nofollow noopener"


def page_buy_buttons(html):
    """A page's buy-box buttons in order, as FEATURED_BUTTONS entries:
    {t, u} plus c (the anchor's classes beyond the buybtn marker) and r
    (rel, only when it differs from the site default). Mirrors the card
    dataset's own conventions so a regenerated block is byte-stable."""
    out = []
    for m in re.finditer(r"<a\s([^>]*)>(.*?)</a>", html, re.S):
        attrs, inner = m.group(1), m.group(2)
        cm = re.search(r'class="([^"]*)"', attrs)
        if not cm or "buybtn" not in cm.group(1):
            continue
        href = re.search(r'href="([^"]+)"', attrs)
        if not href:
            continue
        txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", inner)).strip()
        e = {"t": txt, "u": href.group(1)}
        extra = [c for c in cm.group(1).split() if c not in ("uu-buybtn", "buybtn")]
        if extra:
            e["c"] = " ".join(extra)
        rel = re.search(r'rel="([^"]+)"', attrs)
        if rel and rel.group(1) != FEATURED_DEFAULT_REL:
            e["r"] = rel.group(1)
        out.append(e)
    return out


def featured_buttons_state():
    """(urls, {url: entries}) derived from the featured books' own pages,
    or None per-URL when the page cannot be read (entry left as-is)."""
    feat = json.load(open(os.path.join(ROOT, "assets", "featured.json"),
                          encoding="utf-8"))
    urls = [e["u"] for e in feat["featured"]]
    derived = {}
    for url in urls:
        f = os.path.join(ROOT, url.strip("/"), "index.html")
        if not os.path.isfile(f):
            derived[url] = None
            continue
        html = open(f, encoding="utf-8", errors="replace").read()
        if 'http-equiv="refresh"' in html and 'name="robots" content="noindex' in html:
            derived[url] = None
            continue
        derived[url] = page_buy_buttons(html)
    return urls, derived


def render_featured_buttons(urls, entries_by_url):
    def entry_js(e):
        s = "{t: %s, u: %s" % (json.dumps(e["t"]), json.dumps(e["u"]))
        if "c" in e:
            s += ", c: %s" % json.dumps(e["c"])
        if "r" in e:
            s += ", r: %s" % json.dumps(e["r"])
        return s + "}"
    books = []
    for url in urls:
        lines = ",\n".join("      " + entry_js(e) for e in entries_by_url[url])
        books.append("    %s: [\n%s\n    ]" % (json.dumps(url), lines))
    return "  var FEATURED_BUTTONS = {\n" + ",\n".join(books) + "\n  };"


def current_featured_block(html):
    m = re.search(r"  var FEATURED_BUTTONS = \{.*?\};", html, re.S)
    return m


def sync_featured_buttons():
    p = os.path.join(ROOT, "index.html")
    html = open(p, encoding="utf-8").read()
    m = current_featured_block(html)
    assert m, "index.html lost its FEATURED_BUTTONS block"
    urls, derived = featured_buttons_state()
    # Parse the existing entries so unreadable pages keep their card.
    existing = {}
    for km in re.finditer(r'"(/[^"]+)": \[(.*?)\]', m.group(0), re.S):
        ents = []
        for em in re.finditer(
                r'\{t: "([^"]*)", u: "([^"]*)"(?:, c: "([^"]*)")?'
                r'(?:, r: "([^"]*)")?\}', km.group(2)):
            e = {"t": em.group(1), "u": em.group(2)}
            if em.group(3):
                e["c"] = em.group(3)
            if em.group(4):
                e["r"] = em.group(4)
            ents.append(e)
        existing[km.group(1)] = ents
    merged = {u: (derived[u] if derived.get(u) is not None
                  else existing.get(u, [])) for u in urls}
    new_block = render_featured_buttons(urls, merged)
    if new_block != m.group(0):
        html = html[:m.start()] + new_block + html[m.end():]
        open(p, "w", encoding="utf-8").write(html)
        print("FEATURED_BUTTONS regenerated from the featured books' pages")


def featured_buttons_drift():
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    m = current_featured_block(idx)
    if not m:
        return ["index.html has no FEATURED_BUTTONS block"]
    urls, derived = featured_buttons_state()
    errs = []
    for url in urls:
        if derived.get(url) is None:
            continue
        km = re.search(re.escape('"' + url + '": [') + r"(.*?)\]", m.group(0), re.S)
        if not km:
            errs.append(f"FEATURED_BUTTONS has no card for featured book {url}")
            continue
        have = []
        for em in re.finditer(
                r'\{t: "([^"]*)", u: "([^"]*)"(?:, c: "([^"]*)")?'
                r'(?:, r: "([^"]*)")?\}', km.group(1)):
            e = {"t": em.group(1), "u": em.group(2)}
            if em.group(3):
                e["c"] = em.group(3)
            if em.group(4):
                e["r"] = em.group(4)
            have.append(e)
        if have != derived[url]:
            errs.append(
                f"FEATURED_BUTTONS card for {url} disagrees with its book "
                f"page's buy box (card != page buttons); run a full build "
                f"to regenerate the card from the page")
    return errs


def sync_homepage_search(titles):
    p = os.path.join(ROOT, "index.html")
    html = open(p, encoding="utf-8").read()
    m = re.search(r"const BOOKS=(\[.*?\]);", html, re.S)
    if m is None:
        # Homepage search wiring changed 2026-10-28: index.html no longer
        # carries an inline const BOOKS array; it maps window.UU_SEARCH_INDEX
        # from assets/search-index.js (the shared dataset) at runtime. There
        # is no inline array to sync -- the search-index return pass owns
        # homepage discoverability now. Verify the wiring and move on.
        assert "UU_SEARCH_INDEX" in html, "index.html lost its search wiring"
        return
    old = {e[1]: e for e in json.loads(m.group(1))}
    entries = []
    for url in sorted(titles):
        t = titles[url]
        if t["slug"] in old and t["section"] == "books":
            o = old[t["slug"]]
            entries.append([o[0], url, o[2]])
        else:
            entries.append([t["title"], url,
                            COLLECTION_LABELS.get(t["collection"], "Books")])
    entries.sort(key=lambda e: e[0].lower())
    new = "const BOOKS=" + json.dumps(entries, ensure_ascii=False) + ";"
    html = html[:m.start()] + new + html[m.end():]
    html = html.replace("'<a href=\"/books/'+b[1]+'/\">'", "'<a href=\"'+b[1]+'\">'")
    open(p, "w", encoding="utf-8").write(html)


def sync_az_index(titles, stubs):
    p = os.path.join(ROOT, "books/index.html")
    html = open(p, encoding="utf-8").read()
    old = {u: txt for u, txt in
           re.findall(r'<a href="(/books/[^"]+/)">([^<]+)</a>', html)}
    adults = [t for t in titles.values() if t["section"] == "books"]
    by_letter = {}
    for t in adults:
        letter = next((ch.upper() for ch in t["title"] if ch.isalpha()), "#")
        by_letter.setdefault(letter, []).append(t)
    parts = []
    for letter in sorted(by_letter):
        rows = sorted(by_letter[letter], key=lambda t: t["title"].lower())
        anchors = "".join(
            f'<a href="{t["url"]}">{t["title"]}{AZ_UNAVAILABLE_LABEL}</a>'
            if t["slug"] in AZ_PULLED_SLUGS else
            f'<a href="{t["url"]}">{old.get(t["url"], t["title"])}</a>' for t in rows)
        parts.append(f'<h2 class="alpha" id="{letter}">{letter}</h2>'
                     f'<div class="booklist">{anchors}</div>')
    start = html.index('<h2 class="alpha"')
    endmark = html.index("\n</div></main>", start)
    last_close = html.rindex("</div>", start, endmark) + len("</div>")
    html = html[:start] + "".join(parts) + html[last_close:]
    open(p, "w", encoding="utf-8").write(html)


def sync_sitemap(stubs):
    p = os.path.join(ROOT, "sitemap.xml")
    xml = open(p, encoding="utf-8").read()
    for surl in stubs:
        loc = f"<loc>https://upshurunlimitedllc.com{surl}</loc>"
        xml = re.sub(r"<url>[^<]*?" + re.escape(loc) + r".*?</url>\s*", "", xml, flags=re.S)
    open(p, "w", encoding="utf-8").write(xml)


def validate(bd, titles, stubs):
    errs = []
    urls = {b["u"] for b in bd["books"].values()}
    # Alias pages (same book in a second section) are covered by their
    # canonical bookshelf entry; shelf-excluded titles (owner directive
    # 2026-10-30) hold no entry by design; every other title needs one.
    expect = set(titles) - alias_urls(titles) - {
        t["url"] for t in titles.values() if t["slug"] in SHELF_EXCLUDED_SLUGS}
    if urls != expect:
        errs.append(f"carousel URL set != title set (diff {urls ^ expect})")
    for c in bd["collections"]:
        if c["count"] != len(bd["order"][c["id"]]):
            errs.append(f"collection {c['id']} count mismatch")
    for s, b in bd["books"].items():
        if b.get("img") and not os.path.isfile(os.path.join(ROOT, b["img"].lstrip("/"))):
            errs.append(f"thumb missing for {s}")
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    m = re.search(r"const BOOKS=(\[.*?\]);", idx, re.S)
    if m is not None:
        n = len(json.loads(m.group(1)))
        if n != len(titles):
            errs.append(f"homepage search has {n} entries, expected {len(titles)}")
    elif "UU_SEARCH_INDEX" not in idx:
        errs.append("index.html has neither an inline BOOKS array nor UU_SEARCH_INDEX wiring")
    errs += featured_buttons_drift()
    az = open(os.path.join(ROOT, "books/index.html"), encoding="utf-8").read()
    az_urls = set(re.findall(r'<a href="(/books/[^"]+/)">', az))
    want = {t["url"] for t in titles.values() if t["section"] == "books"}
    unavailable = {t["url"] for t in titles.values() if t["section"] == "books"
                   and t["slug"] in AZ_PULLED_SLUGS}
    labelled = set(re.findall(r'<a href="(/books/[^"]+/)">[^<]*<span class="az-status"', az))
    if not want <= az_urls:
        errs.append(f"A-Z missing {sorted(want - az_urls)}")
    if unavailable - labelled:
        errs.append(f"A-Z lists not-yet-available titles without their status {sorted(unavailable - labelled)}")
    if labelled - unavailable:
        errs.append(f"A-Z marks available titles as not yet available {sorted(labelled - unavailable)}")
    for t in titles.values():
        if t["slug"] in AZ_PULLED_SLUGS and t["section"] == "books" and t["purchase_links"]:
            errs.append(f"{t['url']} now has purchase links: remove it from AZ_PULLED_SLUGS")
    prices = open(os.path.join(ROOT, "assets/price-index.js"), encoding="utf-8").read()
    priced = sorted(u for u in unavailable if f'"{u}"' in prices)
    if priced:
        errs.append(f"price index lists prices for not-yet-available titles {priced}")
    if set(stubs) & az_urls:
        errs.append(f"A-Z still links stubs {sorted(set(stubs) & az_urls)}")
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    for surl in stubs:
        if f"upshurunlimitedllc.com{surl}<" in sm:
            errs.append(f"sitemap still lists stub {surl}")
        can = stubs[surl]["canonical"]
        if can not in sm:
            errs.append(f"sitemap lost canonical {can}")
    return errs


if __name__ == "__main__":
    sys.exit(main())
