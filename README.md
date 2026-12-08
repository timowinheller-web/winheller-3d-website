# winheller-3d.com

Statische Website von Winheller 3D Manufaktur, gehostet über GitHub Pages. Deploy = `git push` auf `main`.

- Design-Grundlage: Claude-Design-Entwurf „Winheller 3D Manufaktur“ (Brand Guide v2: Gold #D5A34A, Anthrazit, Marmor; Barlow Condensed / Barlow / Montserrat)
- Schriften (als `@font-face` am Anfang von `css/style.css`) und three.js liegen lokal, keine Drittanbieter-Requests
- Preise stehen nicht auf der Seite, alles auf Anfrage per E-Mail
- 3D-Modelle im Hero (`models/*.glb`) werden erst nach dem Laden der Seite nachgeladen; bis dahin steht `img/hero.webp`
- Bilder: `python3 tools/make_images.py <quelle> <ziel-basisname>` erzeugt 400/800/1200-px-WebP für `srcset`
- OG-Bild: `tools/og.html` im Browser bei 1200 × 630 rendern und als `img/og.jpg` speichern
- Bild-Prompts für neue Produkt-/Lifestyle-Fotos: `docs/BILD-PROMPTS.md`

## Aufbau

Die Website besteht aus Unterseiten: Start (`index.html`), `figuren.html`, `sortiment.html`, `preisrechner.html`, `werkstatt.html`, `ueber-uns.html`, `kontakt.html`, dazu `impressum.html` und `datenschutz.html`. `figuren.html` und `sortiment.html` sind Übersichten mit Kacheln; die Inhalte stehen auf eigenen Seiten (`figur-nach-foto.html`, `tierfiguren.html`, `hausmodelle.html`, `licht.html`, `namen.html`, `holz-stein.html`, `feiern-firmen.html`, `ideen.html`).

Die fertigen Seiten im Hauptordner werden gebaut und nie von Hand geändert:

- Inhalte je Seite: `src/pages/<name>.html` (oben ein Kommentar mit `title`, `description`, `nav`)
- Kopfzeile mit Menü: `src/_header.html`, Fußzeile: `src/_footer.html`
- Bauen: `python3 tools/build.py` (schreibt alle Seiten, `sitemap.xml` und `robots.txt`; braucht nur Python 3)
- Danach die gebauten Seiten mit einchecken

Preise für den Rechner, die „ab“-Preise und die Preistabelle stehen an einer Stelle: `PREISE` in `js/main.js`.
