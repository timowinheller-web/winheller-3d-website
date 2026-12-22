#!/usr/bin/env python3
"""Baut die Werbebilder aus den echten Werkstattfotos (docs/bilder-quellen/echt).
Aufruf: python3 docs/werbung/bauen.py  -> schreibt vorlage.html, dann: node docs/werbung/rendern.js
Foto je Anzeige: (Datei, Skalierung, x-Versatz, y-Versatz)."""
import re, pathlib
HIER = pathlib.Path(__file__).resolve().parent
logo = re.search(r'<symbol id="lg-stack".*?</defs>', (HIER.parents[1]/'index.html').read_text(), re.S).group(0)
ECHT = '../bilder-quellen/echt/'
def foto(d, s, x, y, b):
    return f'<img src="{ECHT}{d}.jpg" style="width:{b*s:.0f}px;left:{x}px;top:{y}px">'
LOGO = '<svg class="lg" viewBox="0 0 969 180" style="--lg-ink:#fff"><use href="#lg-quer"/></svg>'
def feed(id, bild, titel, text):
    return f'<section class="ad feed" id="{id}"><div class="foto">{bild}</div><div class="kopf"><h1>{titel}</h1><p>{text}</p></div><footer>{LOGO}<b>winheller-3d.com</b></footer></section>'
def story(id, bild, titel, text):
    return f'<section class="ad story" id="{id}"><div class="foto">{bild}</div><div class="panel"><h1>{titel}</h1><p>{text}</p><div class="reihe">{LOGO}<b>winheller-3d.com</b></div></div></section>'
def kachel(d, zoom, pos): return f'<i style="background-image:url({ECHT}{d}.jpg);background-size:{zoom}px;background-position:{pos}"></i>'
ads = [
 feed('01-dein-hund', foto('jordan',1.125,-382,-10,1600), 'Dein Hund.<br>Als Figur.', 'Nach deinem Foto gedruckt. Tierfiguren ab 29,90 €.'),
 feed('02-jordan-und-oskar', foto('jordan-oskar',1.0,-212,0,1600), 'Jordan und Oskar.<br>Wie heißt deiner?', 'Auf Wunsch steht der Name auf dem Sockel.'),
 feed('03-beste-freunde', foto('zwei-hunde',1.75,-225,-375,960), 'Beste Freunde,<br>ein Sockel.', 'Deine Tiere zusammen in einer Figur.'),
 feed('04-mit-pferd', foto('pony',1.125,0,-62,960), 'Mit Pferd? Na klar.', 'Reiter und Tier zusammen, nach deinen Fotos.'),
 '<section class="ad feed grid" id="05-uebersicht"><div class="kopf"><h1>Vom Foto zur Figur.</h1><p>Hunde, Pferde, Ziegen und ihre Menschen.</p></div><div class="kacheln">'
 + kachel('jordan',848,'-167px -178px')+kachel('zwei-hunde',720,'-60px -320px')+kachel('ziegen',538,'0 -140px')+kachel('pony',538,'0 -133px')
 + f'</div><footer>{LOGO}<b>winheller-3d.com</b></footer></section>',
 story('story-1-dein-hund', foto('jordan',1.15,-403,0,1600), 'Dein Hund.<br>Als Figur.', 'Foto schicken, Vorschau ansehen, Figur bekommen.<br>Tierfiguren ab 29,90 €.'),
 story('story-2-beste-freunde', foto('zwei-hunde',1.9,-290,-430,960), 'Beste Freunde,<br>ein Sockel.', 'Deine Tiere zusammen in einer Figur,<br>nach deinen Fotos.'),
 story('story-3-ziegen', foto('ziegen',1.125,0,0,960), 'Nicht nur<br>für Hunde.', 'Welches Tier gehört zu dir?<br>Schick uns deine Fotos.'),
]
F='../werbevideo/fonts/'
css = f'''@font-face{{font-family:BC;src:url({F}BarlowCondensed-700-latin.ttf)}}@font-face{{font-family:B;src:url({F}Barlow-500-latin.ttf)}}
*{{margin:0;box-sizing:border-box}}.ad{{position:relative;width:1080px;overflow:hidden;background:#1E1E1E;font-family:B;color:#1E1E1E;margin-bottom:40px}}
.feed{{height:1350px}}.story{{height:1920px}}.foto{{position:absolute;inset:0 0 auto;height:1200px;overflow:hidden}}.story .foto{{height:1330px}}
.foto img{{position:absolute;filter:brightness(1.08) saturate(1.06)}}
h1{{font:700 124px/.98 BC;letter-spacing:-.5px}}p{{font-size:38px;line-height:1.3;margin-top:20px}}.kopf{{position:absolute;left:64px;right:64px;top:60px}}
footer{{position:absolute;inset:auto 0 0;height:150px;background:#1E1E1E;color:#fff;padding:0 64px;display:flex;align-items:center;justify-content:space-between}}
.lg{{height:74px;width:398px}}b{{font:700 46px BC;color:#D5A34A}}
.panel{{position:absolute;inset:1330px 0 0;padding:56px 72px;color:#fff}}.panel p{{color:#E9E5DE}}.reihe{{display:flex;align-items:center;justify-content:space-between;margin-top:36px}}
.grid{{background:#F3F1ED}}.kacheln{{position:absolute;inset:320px 0 150px;display:grid;grid-template-rows:330px 1fr;grid-template-columns:1fr 1fr;gap:8px}}.kacheln i{{background-repeat:no-repeat;filter:brightness(1.08) saturate(1.06)}}'''
(HIER/'vorlage.html').write_text(f'<!DOCTYPE html><html lang="de"><meta charset="utf-8"><style>{css}</style><svg width="0" height="0" style="position:absolute"><defs>{logo}</svg>{"".join(ads)}</html>')
