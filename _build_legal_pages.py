#!/usr/bin/env python3
"""Erzeugt /impressum/, /haftungsausschluss/ und /datenschutz/ aus index.html.

Nach jeder Änderung an index.html erneut ausführen:
    python3 _build_legal_pages.py

Jede Unterseite enthält nur ihren eigenen Rechtstext (keine Startseite),
eigene Titel/Canonical-URL und dieselbe Sprachumschaltung wie die Startseite.
Dateien mit "_" am Anfang veröffentlicht GitHub Pages nicht.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "https://graviti-partner.com"

PAGES = {
    "impressum": {
        "de": "Impressum – graviti Partner",
        "en": "Legal notice – graviti Partner",
        "desc": "Impressum von graviti Partner: Anbieterkennzeichnung, Kontakt und Registereintrag.",
    },
    "haftungsausschluss": {
        "de": "Haftungsausschluss – graviti Partner",
        "en": "Disclaimer – graviti Partner",
        "desc": "Haftungsausschluss von graviti Partner: kein Angebot, keine Beratung, Haftung für Inhalte und Links.",
    },
    "datenschutz": {
        "de": "Datenschutz – graviti Partner",
        "en": "Privacy policy – graviti Partner",
        "desc": "Datenschutzerklärung von graviti Partner: keine Cookies, kein Tracking, Hosting bei GitHub Pages.",
    },
}

HOME_ANCHORS = ["ansatz", "ziele", "ueber-uns", "kontakt"]
SCRIPT_CUT = "(function(){const i=document.documentElement"


def must_sub(pattern, repl, text, count=1, flags=0):
    new, n = re.subn(pattern, repl, text, count=count, flags=flags)
    if n == 0:
        raise SystemExit(f"Muster nicht gefunden: {pattern}")
    return new


def link_fixes(html):
    """Sprungmarken auf echte URLs umstellen."""
    for slug in PAGES:
        html = html.replace(f'href="#{slug}"', f'href="/{slug}/"')
    return html


def build_page(src, slug, meta):
    url = f"{BASE}/{slug}/"
    html = src

    # Kopf: Titel, Beschreibung, Canonical, Open Graph
    html = must_sub(r"<title>.*?</title>", f"<title>{meta['de']}</title>", html)
    html = must_sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', html)
    html = must_sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', html)
    html = must_sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{meta["de"]}">', html)
    html = must_sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{meta["desc"]}">', html)
    html = must_sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{meta["desc"]}">', html)

    # Rechtliche Ansicht von Anfang an, Kopfzeile hell
    html = must_sub(r'data-view="home"', 'data-view="legal"', html)
    html = must_sub(r'<header class="top"', '<header class="top solid on-paper"', html)

    # Startseiten-Inhalt entfernen
    start, end = html.index('<div class="home">'), html.index('<div class="legal">')
    html = html[:start] + html[end:]

    # Nur den eigenen Rechtstext behalten
    def keep(m):
        return m.group(0).replace(f'data-page="{slug}"', f'class="on" data-page="{slug}"') if m.group(1) == slug else ""
    html, n = re.subn(r'\n    <article data-page="([a-z]+)">.*?</article>\n', keep, html, flags=re.S)
    if n != 3:
        raise SystemExit(f"Erwartet 3 Rechtstexte, gefunden {n}")

    # Links: Start und Abschnitte zeigen auf die Startseite
    html = html.replace('href="#start"', 'href="/"')
    for a in HOME_ANCHORS:
        html = html.replace(f'href="#{a}"', f'href="/#{a}"')
    html = link_fixes(html)
    leftover = re.findall(r'href="#[^"]*"', html)
    if leftover:
        raise SystemExit("Unbehandelte Sprungmarke in " + slug + ": " + ", ".join(leftover))

    # Startseiten-Skript (Animation, Hash-Routing) durch schlanke Sprachlogik ersetzen
    cut = html.index(SCRIPT_CUT)
    titles = json.dumps({"de": meta["de"], "en": meta["en"]}, ensure_ascii=False)
    small = (
        "(function(){const i=document.documentElement,a=\"site-lang\",z=\"hallo@graviti-partner.com\","
        f"T={titles},H={{de:\"Startseite\",en:\"home\"}};"
        "BRANDS.graviti.email=z;applyBrand(\"graviti\");"
        "function b(e,s){if(!T[e])return;i.dataset.lang=e;i.lang=e;"
        "document.querySelectorAll(\"[data-set-lang]\").forEach(g=>g.setAttribute(\"aria-checked\",String(g.dataset.setLang===e)));"
        "document.querySelectorAll(\"[data-aria-\"+e+\"]\").forEach(g=>g.setAttribute(\"aria-label\",g.getAttribute(\"data-aria-\"+e)));"
        "document.title=T[e];"
        "document.querySelectorAll(\"[data-logo-label]\").forEach(g=>g.setAttribute(\"aria-label\",\"graviti \\u2013 \"+H[e]));"
        "if(s)try{localStorage.setItem(a,e)}catch{}}"
        "let l=\"de\";try{const e=localStorage.getItem(a);if(T[e])l=e}catch{}b(l);"
        "document.addEventListener(\"click\",e=>{const n=e.target.closest(\"[data-set-lang]\");n&&b(n.dataset.setLang,!0)})})();"
        "</script>\n</body>\n</html>\n"
    )
    return html[:cut] + small


def main():
    index_path = ROOT / "index.html"
    src = index_path.read_text(encoding="utf-8")

    # Startseite: Footer-Links auf echte Unterseiten (Hash-Links funktionieren weiterhin)
    new_index = link_fixes(src)
    if new_index != src:
        index_path.write_text(new_index, encoding="utf-8")
        src = new_index

    for slug, meta in PAGES.items():
        out = ROOT / slug / "index.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(build_page(src, slug, meta), encoding="utf-8")
        print(f"{slug}/index.html  {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
