#!/usr/bin/env python3
"""Baut die HTML-Seiten im Hauptordner aus src/.

Aufruf:  python3 tools/build.py

src/pages/<name>.html   Inhalt einer Seite. Oben steht ein Kommentar mit
                        title, description, nav (aktiver Menüpunkt) und optional
                        robots und home.
src/_header.html        Kopfzeile mit Menü, für alle Seiten gleich
src/_footer.html        Fußzeile, für alle Seiten gleich
src/_symbols.html       Logo als SVG-Symbole
src/_jsonld.html        Strukturierte Daten, nur auf der Startseite

Die fertigen Seiten (index.html, figuren.html ...) werden mit eingecheckt,
GitHub Pages liefert sie direkt aus. Nie die fertigen Seiten von Hand ändern.
"""
import hashlib
import html
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
SITE = "https://winheller-3d.com/"


def read(name):
    return (SRC / name).read_text(encoding="utf-8")


def version():
    """Kurzer Hash über CSS und JS, damit Browser neue Stände sofort laden."""
    h = hashlib.sha1()
    for f in ("css/style.css", "js/main.js"):
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:8]


def parse(text):
    m = re.match(r"<!--\n(.*?)\n-->\n", text, re.S)
    meta = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return meta, text[m.end():]


HEAD = """<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="theme-color" content="#F3F1ED">
{robots}<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="Winheller 3D Manufaktur">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:image" content="https://winheller-3d.com/img/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Winheller 3D Manufaktur: Dein Bild. Unser Werk. Figur in einer Geschenkbox.">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="img/favicon.svg" type="image/svg+xml">
<link rel="preload" href="css/fonts/BarlowCondensed-700-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="css/fonts/Barlow-400-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="css/style.css?v={v}">
{preload}<script>document.documentElement.classList.add('js');setTimeout(function(){{if(!window.__rv)document.documentElement.classList.remove('js')}},2500)</script>
{jsonld}</head>
<body{bodyclass}>
<a class="skip" href="#top">Zum Inhalt springen</a>
"""


def build():
    v = version()
    header, footer = read("_header.html"), read("_footer.html")
    symbols, jsonld = read("_symbols.html"), read("_jsonld.html")
    pages = sorted((SRC / "pages").glob("*.html"))
    for page in pages:
        meta, body = parse(page.read_text(encoding="utf-8"))
        name = page.name
        home = meta.get("home") == "1"
        nav = meta.get("nav", "")
        head = HEAD.format(
            title=html.escape(meta["title"], quote=True),
            description=html.escape(meta["description"], quote=True),
            url=SITE if home else SITE + name,
            robots='<meta name="robots" content="%s">\n' % meta["robots"] if meta.get("robots") else "",
            preload='<link rel="preload" href="img/hero-800.webp" as="image" fetchpriority="high">\n' if home else "",
            jsonld=jsonld if home else "",
            bodyclass="" if home else ' class="sub"',
            v=v,
        )
        hdr = re.sub(r"\{\{cur:([\w-]+)\}\}", lambda m: ' aria-current="page"' if m.group(1) == nav else "", header)
        out = (
            head
            + symbols
            + "\n"
            + hdr
            + '\n<main id="top">\n'
            + body
            + "</main>\n\n"
            + footer
            + '\n<script src="js/main.js?v=%s" defer></script>\n</body>\n</html>\n' % v
        )
        (ROOT / name).write_text(out, encoding="utf-8")
        print("gebaut:", name)

    urls = [p.name for p in pages if not parse(p.read_text(encoding="utf-8"))[0].get("robots")]
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for name in ["index.html"] + [u for u in urls if u != "index.html"]:
        sitemap.append("  <url><loc>%s</loc></url>" % (SITE if name == "index.html" else SITE + name))
    sitemap.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n" % SITE, encoding="utf-8")
    print("gebaut: sitemap.xml, robots.txt")


if __name__ == "__main__":
    build()
