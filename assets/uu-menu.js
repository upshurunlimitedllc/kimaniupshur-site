/* Upshur Unlimited - phone Menu bar (Variant A, owner pick 2026-10-28).
   Loaded synchronously just before the site header on every framed page.
   Adds .uu-js to <html> before the header paints - the collapse styles
   in assets/design.css are gated on that class, so with scripts off the
   Menu button stays hidden and the nav keeps its wrapped rows; nothing
   is ever hidden without JS. Taps are delegated from the document, so
   the one script serves every page unchanged. */
(function () {
  document.documentElement.classList.add('uu-js');
  function setState(btn, head, open) {
    head.classList.toggle('uu-menu-open', open);
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    var ico = btn.querySelector('.uu-mb-ico');
    var lbl = btn.querySelector('.uu-mb-label');
    if (ico) ico.textContent = open ? '\u2715' : '\u2630';
    if (lbl) lbl.textContent = open ? 'Close' : 'Menu';
  }
  document.addEventListener('click', function (e) {
    var t = e.target;
    var btn = t && t.closest ? t.closest('.uu-menubar') : null;
    if (!btn) return;
    var head = btn.closest('.uu-head');
    if (!head) return;
    setState(btn, head, !head.classList.contains('uu-menu-open'));
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' && e.keyCode !== 27) return;
    var head = document.querySelector('.uu-head.uu-menu-open');
    if (!head) return;
    var btn = head.querySelector('.uu-menubar');
    if (btn) { setState(btn, head, false); btn.focus(); }
  });
})();

/* Cover lightbox (storefront corrections 2026-10-29): tap/click a product
   page cover to view it full-size. Self-contained; styles injected here so
   both page-template generations behave identically. */
(function () {
  var css = '.uu-lightbox{position:fixed;inset:0;background:rgba(10,16,24,.88);display:none;align-items:center;justify-content:center;z-index:9999;padding:2vh 2vw}'
    + '.uu-lightbox.open{display:flex}'
    + '.uu-lightbox img{max-width:min(92vw,560px);max-height:94vh;width:auto;height:auto;border-radius:.4rem;box-shadow:0 18px 60px rgba(0,0,0,.55)}'
    + '.uu-lightbox .uu-lb-close{position:absolute;top:14px;right:18px;background:#F2DFAE;color:#16283F;border:0;border-radius:2rem;font-size:1rem;font-weight:700;padding:.45rem 1rem;cursor:pointer}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  var box = document.createElement('div'); box.className = 'uu-lightbox'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Book cover enlarged');
  box.innerHTML = '<button type="button" class="uu-lb-close" aria-label="Close">Close \u00d7</button><img alt="">';
  document.body.appendChild(box);
  var big = box.querySelector('img');
  function close() { box.classList.remove('open'); big.removeAttribute('src'); }
  box.addEventListener('click', close);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (t && t.tagName === 'IMG' && t.closest && t.closest('.uu-book-cover')) {
      big.src = t.currentSrc || t.src; big.alt = t.alt || '';
      box.classList.add('open');
    }
  });
})();

/* Homeschool Resources nav item (owner ruling 2026-11-21): the site header
   markup is inline in every framed page, so the permanent "Homeschool
   Resources" entry is seated here — the one script every framed page loads —
   until the repo-wide native markup pass replaces it. Idempotent: if the
   nav ever carries the link natively, this block adds nothing. With scripts
   off the nav simply shows without the item, the same graceful degradation
   as the Menu collapse above. */
(function () {
  function seat() {
    var nav = document.querySelector('nav.uu-nav ul');
    if (!nav) return;
    if (nav.querySelector('a[href="/homeschool-resources/"]')) return;
    var li = document.createElement('li');
    var a = document.createElement('a');
    a.setAttribute('href', '/homeschool-resources/');
    a.textContent = 'Homeschool Resources';
    li.appendChild(a);
    var books = nav.querySelector('a[href="/books/"]');
    if (books && books.parentNode && books.parentNode.nextSibling) {
      nav.insertBefore(li, books.parentNode.nextSibling);
      return;
    }
    var kids = nav.querySelector('a[href="/kids-teens/"]');
    if (kids && kids.parentNode && kids.parentNode.nextSibling) {
      nav.insertBefore(li, kids.parentNode.nextSibling);
      return;
    }
    var search = nav.querySelector('a[href="/search/"]');
    if (search && search.parentNode) {
      nav.insertBefore(li, search.parentNode);
      return;
    }
    nav.appendChild(li);
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', seat);
  } else {
    seat();
  }
})();

/* Audio Bible nav item + footer link (Batch 505, owner order 2026-11-26): the site
   header/footer markup is inline in every framed page, so the permanent "Audio Bible"
   entries are seated here — the one script every framed page loads — until the
   repo-wide native markup pass replaces them. Idempotent: pages that carry the links
   natively (the /audio-bible/ section itself) are left untouched. */
(function () {
  function seatNav() {
    var nav = document.querySelector('nav.uu-nav ul');
    if (!nav) return;
    if (nav.querySelector('a[href="/audio-bible/"]')) return;
    var li = document.createElement('li');
    var a = document.createElement('a');
    a.setAttribute('href', '/audio-bible/');
    a.textContent = 'Audio Bible';
    li.appendChild(a);
    var ab = nav.querySelector('a[href="/audiobooks/"]');
    if (ab && ab.parentNode && ab.parentNode.nextSibling) {
      nav.insertBefore(li, ab.parentNode.nextSibling);
      return;
    }
    nav.appendChild(li);
  }
  function seatFooter() {
    var fl = document.querySelector('.uu-flink');
    if (!fl) return;
    var contact = fl.querySelector('a[href="/contact.html"]');
    if (!fl.querySelector('a[href="/support/"]')) {
      var s = document.createElement('a');
      s.setAttribute('href', '/support/');
      s.textContent = 'Support Our Mission';
      if (contact) { fl.insertBefore(s, contact); } else { fl.appendChild(s); }
    }
    if (fl.querySelector('a[href="/audio-bible/"]')) return;
    var a = document.createElement('a');
    a.setAttribute('href', '/audio-bible/');
    a.textContent = 'Audio Bible';
    if (contact) { fl.insertBefore(a, contact); return; }
    fl.appendChild(a);
  }
  function seat() { seatNav(); seatFooter(); }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', seat);
  } else {
    seat();
  }
})();

/* Storefront click tagging (GM Directive 2026-12-10, item 7: measurable
   tracking of storefront clicks). Appends UTM parameters to outbound
   storefront links so the destination stores can attribute their traffic
   and sales to this website:
     utm_source=website
     utm_medium=book-page on title pages (/books|kids|teens/<slug>/),
       site-page elsewhere
     utm_campaign=<the page's own slug; "home" for the homepage>
   This adds NO tracker and collects NO data on this site: the single
   permitted tracker remains the Cloudflare Web Analytics beacon (owner
   directive 2026-10-27). Existing query parameters are preserved (for
   example Apple's uo=4). Links that
   already carry a utm_source are left untouched. The block is a separate
   guarded IIFE: a failure here can never affect the menu above. */
(function () {
  try {
    var HOSTS = /(^|\.)(payhip\.com|gumroad\.com|books\.apple\.com|play\.google\.com)$/;
    function campaign() {
      var p = location.pathname.replace(/^\/+|\/+$/g, '');
      if (!p) return 'home';
      var parts = p.split('/');
      var slug = parts.length > 1 ? parts[1] : parts[0];
      slug = (slug || 'home').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
      return slug || 'home';
    }
    function medium() {
      return /^\/(books|kids|teens)\/[^\/]+\//.test(location.pathname) ? 'book-page' : 'site-page';
    }
    function decorate(a) {
      if (!a || !a.href) return;
      var u;
      try { u = new URL(a.href); } catch (e) { return; }
      if (!HOSTS.test(u.hostname)) return;
      if (u.searchParams.has('utm_source')) return;
      u.searchParams.set('utm_source', 'website');
      u.searchParams.set('utm_medium', medium());
      u.searchParams.set('utm_campaign', campaign());
      a.href = u.toString();
    }
    function decorateAll() {
      var links = document.querySelectorAll('a[href]');
      for (var i = 0; i < links.length; i++) decorate(links[i]);
    }
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', decorateAll);
    } else {
      decorateAll();
    }
    /* Capture-phase delegate: also tags links injected after load and
       covers the click itself, idempotently. */
    document.addEventListener('click', function (e) {
      var t = e.target;
      var a = t && t.closest ? t.closest('a[href]') : null;
      if (a) decorate(a);
    }, true);
  } catch (e) { /* tagging must never break a page */ }
})();

/* 365 Days Through the Bible announcement ticker (CEO directive 2026-12-22:
   promotion begins today; launches January 1, 2027; free forever).
   Self-contained like the lightbox above: styles are injected here and the
   bar is inserted in-flow at the very top of the page, directly before the
   site header, on every framed page that loads this script. The bar is a
   static block - it pushes page content down and never overlays it. The
   scroll pauses on hover/focus and is disabled under prefers-reduced-motion,
   where the message simply shows in full. */
(function () {
  try {
    if (document.querySelector('.uu-ticker')) return;
    var MSG = 'FREE \u2014 365 Days Through the Bible \u00b7 A full year of daily Bible study, free forever \u00b7 Early access open now \u00b7 Official launch January 1, 2027 \u00b7 Download the free reading plan & join the daily email at upshurunlimitedllc.com/reading-plans/';
    var css = '.uu-ticker{display:block;background:#16283F;color:#F2DFAE;text-decoration:none;'
      + 'font-family:Georgia,"Times New Roman",serif;font-size:.92rem;line-height:1.35;overflow:hidden;'
      + 'border-bottom:2px solid #D4AF63}'
      + '.uu-ticker:hover,.uu-ticker:focus-visible{background:#1D3450}'
      + '.uu-ticker-track{display:flex;width:max-content;animation:uu-ticker-scroll 40s linear infinite}'
      + '.uu-ticker:hover .uu-ticker-track,.uu-ticker:focus-visible .uu-ticker-track{animation-play-state:paused}'
      + '.uu-ticker-seg{display:block;white-space:nowrap;padding:.5rem 0}'
      + '.uu-ticker-sep{color:#D4AF63;padding:0 .9em}'
      + '@keyframes uu-ticker-scroll{from{transform:translateX(0)}to{transform:translateX(-50%)}}'
      + '@media (max-width:640px){.uu-ticker{font-size:.85rem}}'
      + '@media (prefers-reduced-motion:reduce){.uu-ticker-track{animation:none;width:auto}'
      + '.uu-ticker-seg{white-space:normal;text-align:center;padding:.5rem 1rem}}';
    var st = document.createElement('style');
    st.textContent = css;
    document.head.appendChild(st);
    var bar = document.createElement('a');
    bar.className = 'uu-ticker';
    bar.href = 'https://upshurunlimitedllc.com/reading-plans/';
    bar.setAttribute('aria-label', 'Free: 365 Days Through the Bible - a full year of daily Bible study, free forever. Early access is open now. Official launch January 1, 2027. Download the free reading plan and join the daily email.');
    var track = document.createElement('span');
    track.className = 'uu-ticker-track';
    for (var i = 0; i < 2; i++) {
      var seg = document.createElement('span');
      seg.className = 'uu-ticker-seg';
      if (i === 1) seg.setAttribute('aria-hidden', 'true');
      seg.textContent = MSG;
      var sep = document.createElement('span');
      sep.className = 'uu-ticker-sep';
      sep.setAttribute('aria-hidden', 'true');
      sep.textContent = '\u2726';
      seg.appendChild(sep);
      track.appendChild(seg);
    }
    bar.appendChild(track);
    function place() {
      var head = document.querySelector('.uu-head');
      if (head && head.parentNode) { head.parentNode.insertBefore(bar, head); }
      else if (document.body) { document.body.insertBefore(bar, document.body.firstChild); }
    }
    var script = document.currentScript;
    if (script && script.parentNode && script.parentNode.tagName === 'BODY') {
      script.parentNode.insertBefore(bar, script.nextSibling);
      if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', place);
    } else if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', place);
    } else { place(); }
  } catch (e) { /* the ticker must never break a page */ }
})();

/* Site-wide language selector (GM entry "CEO-authorized website multilingual
   rollout", 2026-12-26). Seated in the top row of the shared header on every
   framed page, so it shows on desktop and on phones without opening Menu.
   - Languages: English, Español, Português (Brasil).
   - Each choice goes to this page's own reviewed translation when the page
     declares one (<link rel="alternate" hreflang>), otherwise to that
     language's section home. It never machine-translates anything.
   - The visitor's explicit choice is remembered (localStorage "uu-lsel").
   - The browser's preferred language is only ever a suggestion: a small
     dismissible note offers the reviewed page; nothing redirects.
   Self-contained, guarded IIFE: a failure here can never affect the blocks
   above. With scripts off the header simply shows without it. */
(function () {
  try {
    var LANGS = [
      { code: 'en', label: 'English', hub: '/' },
      { code: 'es', label: 'Espa\u00f1ol', hub: '/es/libros/' },
      { code: 'pt', label: 'Portugu\u00eas (Brasil)', hub: '/pt/', hreflang: 'pt-BR' }
    ];
    var SUGGEST = {
      es: { q: '\u00bfPrefiere espa\u00f1ol?', go: 'Ver en espa\u00f1ol', no: 'Cerrar' },
      pt: { q: 'Prefere portugu\u00eas?', go: 'Ver em portugu\u00eas', no: 'Fechar' }
    };
    var KEY = 'uu-lang', DISMISS = 'uu-lang-suggest-off';
    function get(k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }
    function set(k, v) { try { window.localStorage.setItem(k, v); } catch (e) {} }
    function base(c) { return (c || '').toLowerCase().split('-')[0]; }
    function pageLang() {
      var l = base(document.documentElement.getAttribute('lang'));
      return (l === 'es' || l === 'pt') ? l : 'en';
    }
    function alternates() {
      var out = {};
      var links = document.querySelectorAll('link[rel="alternate"][hreflang]');
      for (var i = 0; i < links.length; i++) {
        var h = links[i].getAttribute('hreflang');
        if (!h || h === 'x-default') continue;
        var b = base(h);
        if (!out[b]) out[b] = links[i].getAttribute('href');
      }
      return out;
    }
    function target(lang, alts) {
      if (alts[lang.code]) return alts[lang.code];
      return lang.hub;
    }
    var css = '.uu-head-top.uu-has-lang{justify-content:space-between;align-items:flex-start}'
      + '.uu-lsel{position:relative;margin:.85rem 0 0;font-family:"Public Sans",-apple-system,"Segoe UI",Roboto,Arial,sans-serif}'
      + '.uu-lsel-btn{display:inline-flex;align-items:center;gap:.4rem;background:transparent;color:#fff;'
      + 'border:1px solid rgba(242,223,174,.6);border-radius:2rem;padding:.4rem .85rem;font:inherit;font-size:.88rem;'
      + 'font-weight:600;cursor:pointer;-webkit-appearance:none;appearance:none;min-height:44px}'
      + '.uu-lsel-btn:hover{background:rgba(255,255,255,.1)}'
      + '.uu-lsel-btn:focus-visible,.uu-lsel-list a:focus-visible,.uu-lsel-note a:focus-visible,.uu-lsel-note button:focus-visible{outline:3px solid #F2DFAE;outline-offset:2px}'
      + '.uu-lsel-ico{font-size:1rem;line-height:1}'
      + '.uu-lsel-list{display:none;position:absolute;left:0;top:calc(100% + .35rem);z-index:9000;list-style:none;margin:0;'
      + 'padding:.3rem 0;min-width:14rem;background:#fff;border:1px solid #D8DEE6;border-radius:.5rem;box-shadow:0 10px 30px rgba(10,16,24,.25)}'
      + '.uu-lsel.open .uu-lsel-list{display:block}'
      + '.uu-lsel-list a{display:block;padding:.7rem 1rem;color:#16283F;text-decoration:none;font-size:.95rem;font-weight:600}'
      + '.uu-lsel-list a:hover{background:#F2EAD3}'
      + '.uu-lsel-list a[aria-current="true"]{color:#7A5E1F}'
      + '.uu-lsel-list a[aria-current="true"]::after{content:" \\2713"}'
      + '.uu-lsel-note{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:.5rem 1rem;background:#F2EAD3;'
      + 'color:#16283F;padding:.55rem 1rem;font-family:"Public Sans",-apple-system,"Segoe UI",Roboto,Arial,sans-serif;font-size:.92rem}'
      + '.uu-lsel-note a{color:#16283F;font-weight:700}'
      + '.uu-lsel-note button{background:transparent;border:1px solid #16283F;color:#16283F;border-radius:2rem;padding:.25rem .8rem;font:inherit;cursor:pointer;min-height:36px}'
      + '@media (max-width:30rem){.uu-lsel{margin:.5rem 0 0}.uu-lsel-btn{font-size:.8rem;padding:.3rem .65rem}}';
    function build() {
      var top = document.querySelector('.uu-head .uu-head-top');
      if (!top || top.querySelector('.uu-lsel')) return;
      var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
      var cur = pageLang(), alts = alternates();
      var wrap = document.createElement('div'); wrap.className = 'uu-lsel';
      var btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'uu-lsel-btn';
      btn.setAttribute('aria-expanded', 'false');
      btn.setAttribute('aria-controls', 'uu-lsel-list');
      var curLabel = LANGS[0].label;
      for (var j = 0; j < LANGS.length; j++) if (LANGS[j].code === cur) curLabel = LANGS[j].label;
      btn.setAttribute('aria-label', 'Language / Idioma: ' + curLabel);
      btn.innerHTML = '<span class="uu-lsel-ico" aria-hidden="true">\uD83C\uDF10</span><span class="uu-lsel-cur"></span><span aria-hidden="true">\u25BE</span>';
      btn.querySelector('.uu-lsel-cur').textContent = curLabel;
      var ul = document.createElement('ul'); ul.className = 'uu-lsel-list'; ul.id = 'uu-lsel-list';
      for (var i = 0; i < LANGS.length; i++) {
        var L = LANGS[i];
        var li = document.createElement('li');
        var a = document.createElement('a');
        a.href = target(L, alts);
        a.textContent = L.label;
        a.setAttribute('lang', L.hreflang || L.code);
        a.setAttribute('hreflang', L.hreflang || L.code);
        a.setAttribute('data-lang', L.code);
        if (L.code === cur) a.setAttribute('aria-current', 'true');
        li.appendChild(a); ul.appendChild(li);
      }
      wrap.appendChild(btn); wrap.appendChild(ul);
      top.classList.add('uu-has-lang');
      top.insertBefore(wrap, top.firstChild);
      function setOpen(o) { wrap.classList.toggle('open', o); btn.setAttribute('aria-expanded', o ? 'true' : 'false'); }
      btn.addEventListener('click', function (e) { e.stopPropagation(); setOpen(!wrap.classList.contains('open')); });
      ul.addEventListener('click', function (e) {
        var a = e.target && e.target.closest ? e.target.closest('a[data-lang]') : null;
        if (a) set(KEY, a.getAttribute('data-lang'));
      });
      document.addEventListener('click', function (e) { if (!wrap.contains(e.target)) setOpen(false); });
      document.addEventListener('keydown', function (e) {
        if ((e.key === 'Escape' || e.keyCode === 27) && wrap.classList.contains('open')) { setOpen(false); btn.focus(); }
      });
      /* Suggestion only: when the visitor's saved choice, or (with no saved
         choice) the browser's preferred language, is Spanish or Portuguese
         and this page has a reviewed translation in it, show one small note.
         A saved choice of English, or a dismissal, turns the note off. */
      var saved = get(KEY);
      var want = saved;
      if (!want) {
        var prefs = navigator.languages || [navigator.language || ''];
        for (var k = 0; k < prefs.length; k++) {
          var b = base(prefs[k]);
          if (b === 'en') break;
          if (b === 'es' || b === 'pt') { want = b; break; }
        }
      }
      if (!want || want === cur || want === 'en' || !alts[want] || !SUGGEST[want] || get(DISMISS) === '1') return;
      var s = SUGGEST[want];
      var note = document.createElement('div');
      note.className = 'uu-lsel-note'; note.setAttribute('role', 'region');
      note.setAttribute('lang', want === 'pt' ? 'pt-BR' : want);
      note.setAttribute('aria-label', s.q);
      var q = document.createElement('span'); q.textContent = s.q;
      var go = document.createElement('a'); go.href = alts[want]; go.textContent = s.go;
      go.setAttribute('hreflang', want === 'pt' ? 'pt-BR' : want);
      go.addEventListener('click', function () { set(KEY, want); });
      var no = document.createElement('button'); no.type = 'button'; no.textContent = s.no;
      no.addEventListener('click', function () { set(DISMISS, '1'); note.parentNode && note.parentNode.removeChild(note); });
      note.appendChild(q); note.appendChild(go); note.appendChild(no);
      var head = document.querySelector('.uu-head');
      if (head && head.parentNode) head.parentNode.insertBefore(note, head.nextSibling);
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build);
    else build();
  } catch (e) { /* the selector must never break a page */ }
})();
