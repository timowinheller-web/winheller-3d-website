"""Mini-Einkaufswagen Forstwald Immobilien als Stecksatz (alle Maße in mm).

Aufruf:  python3 wagen_bauen.py
Braucht: shapely, trimesh, manifold3d, mapbox_earcut
Erzeugt: forstwald-wagen-druckplatte.3mf  (alle Teile liegend, druckfertig angeordnet)
         _vorschau.npz                    (zusammengebauter Wagen für das Vorschaubild)
"""
import math, os, re, zipfile
import numpy as np
import trimesh
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity

HIER = os.path.dirname(os.path.abspath(__file__)) + '/'

# ---------- Maße ----------
WAND = 2.0            # Wandstärke Korb
LOCH, RASTER = 6.0, 8.0
KORB_X0 = 14.0        # Rückwand außen
KORB_L = 90.0         # Länge am Boden
KORB_B = 76.0         # Breite
KORB_H = 55.0
KORB_Z = 38.0         # Unterkante Korb
NEIGUNG = 18.0        # Vorderwand lehnt oben um so viel nach vorn
RAHMEN_D = 4.0        # Dicke Seitenrahmen
STAB = 8.0            # Breite der Rahmenstäbe
RAD_R, NABE_R = 9.0, 5.5
ZAPFEN = 5.6          # Vierkantzapfen in 6-mm-Korblöcher
STIFT, STIFTLOCH = 4.0, 4.4   # runde Zapfen für Griff und Strebe
STANGE_R = 4.0
SPIEL = 0.4

FARBE = {'silber': '#B8BCC0', 'schwarz': '#1A1A1A', 'gruen': '#003300',
         'weiss': '#FFFFFF', 'grau': '#707871'}


def boolean(a, b, op):
    return trimesh.boolean.boolean_manifold([a, b], op) if hasattr(trimesh.boolean, 'boolean_manifold') \
        else getattr(trimesh.boolean, op)([a, b], engine='manifold')


def vereinen(teile):
    return trimesh.boolean.union(teile, engine='manifold')


def prisma_xz(poly, y0, y1):
    """Polygon mit (x, z)-Koordinaten entlang y von y0 bis y1 ausziehen."""
    m = trimesh.creation.extrude_polygon(poly, y1 - y0)
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))  # (x,y,z)->(x,-z,y)
    m.apply_translation([0, y1, 0])
    return m


def quader(x0, x1, y0, y1, z0, z1):
    m = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m


# ---------- Korb ----------
def x_vorn(z):  # Außenkante Vorderwand in Höhe z
    return KORB_X0 + KORB_L + (z - KORB_Z) * NEIGUNG / KORB_H


def loch_x(i): return KORB_X0 + 4 + RASTER * i          # Lochanfang, Seitenwand
def loch_z(j): return KORB_Z + 4 + RASTER * j
def loch_y(k): return -KORB_B / 2 + 7 + RASTER * k
REIHEN = range(6)
SPALTEN_Y = range(8)
SCHILD_REIHEN = (2, 3, 4)   # hier bleibt die Vorderwand geschlossen (Klebefläche Schild)


def korb():
    zt = KORB_Z + KORB_H
    aussen = Polygon([(KORB_X0, KORB_Z), (x_vorn(KORB_Z), KORB_Z), (x_vorn(zt), zt), (KORB_X0, zt)])
    innen = Polygon([(KORB_X0 + WAND, KORB_Z + WAND), (x_vorn(KORB_Z) - WAND, KORB_Z + WAND),
                     (x_vorn(zt + 5) - WAND, zt + 5), (KORB_X0 + WAND, zt + 5)])
    k = prisma_xz(aussen, -KORB_B / 2, KORB_B / 2)
    k = k.difference(prisma_xz(innen, -KORB_B / 2 + WAND, KORB_B / 2 - WAND))
    seite, stirn, boden = [], [], []
    for j in REIHEN:
        z0 = loch_z(j)
        i = 0
        while loch_x(i) + LOCH + 4 <= x_vorn(z0):       # Seitenwände, quer durch beide
            seite.append(quader(loch_x(i), loch_x(i) + LOCH, -KORB_B, KORB_B, z0, z0 + LOCH))
            i += 1
        for kk in SPALTEN_Y:                            # Rück- und Vorderwand
            y0 = loch_y(kk)
            stirn.append(quader(KORB_X0 - 3, KORB_X0 + WAND + 1, y0, y0 + LOCH, z0, z0 + LOCH))
            if j not in SCHILD_REIHEN:
                stirn.append(quader(x_vorn(z0) - 6, x_vorn(z0 + LOCH) + 3, y0, y0 + LOCH, z0, z0 + LOCH))
    i = 0
    while loch_x(i) + LOCH + 4 <= x_vorn(KORB_Z):       # Boden
        for kk in SPALTEN_Y:
            boden.append(quader(loch_x(i), loch_x(i) + LOCH, loch_y(kk), loch_y(kk) + LOCH,
                                KORB_Z - 1, KORB_Z + WAND + 0.5))
        i += 1
    for gruppe in (seite, stirn, boden):
        k = k.difference(trimesh.util.concatenate(gruppe))
    return k


# ---------- Seitenrahmen (liegend konstruiert: x, u = Höhe am Wagen, w = Dicke) ----------
RAD_H = (20.0, RAD_R)
RAD_V = (100.0, RAD_R)
KNICK = (loch_x(0) + LOCH / 2, loch_z(4) + LOCH / 2)        # hier sitzt der obere Zapfen
GRIFF = (4.0, 104.0)
SCHIENE_Z = loch_z(0) + LOCH / 2
STREBE = (60.0, 10.0)
ZAPFEN_KORB = [(loch_x(1) + LOCH / 2, SCHIENE_Z), (loch_x(8) + LOCH / 2, SCHIENE_Z), KNICK]


def rahmen_2d():
    r = STAB / 2
    linien = [
        [(RAD_H[0], 10), (RAD_V[0], 10)],                 # untere Schiene
        [(RAD_H[0], 10), KNICK, GRIFF],                   # Holm mit Griffarm
        [(RAD_H[0] - 2, SCHIENE_Z), (96, SCHIENE_Z)],     # obere Schiene am Korb
        [(RAD_V[0], 10), (92, SCHIENE_Z)],                # vordere Stütze
    ]
    koerper = unary_union([LineString(l).buffer(r, join_style=1) for l in linien])
    reifen = unary_union([Point(p).buffer(RAD_R, 48).difference(Point(p).buffer(NABE_R, 48)) for p in (RAD_H, RAD_V)])
    naben = unary_union([Point(p).buffer(NABE_R, 48) for p in (RAD_H, RAD_V)])
    koerper = koerper.union(naben).difference(reifen.buffer(0.001))
    return koerper, reifen


def polys(g):
    return list(g.geoms) if hasattr(g, 'geoms') else [g]


def rahmen():
    koerper, reifen = rahmen_2d()
    teile = [trimesh.creation.extrude_polygon(p, RAHMEN_D) for p in polys(koerper) if p.area > 1]
    for (x, u) in ZAPFEN_KORB:
        teile.append(quader(x - ZAPFEN / 2, x + ZAPFEN / 2, u - ZAPFEN / 2, u + ZAPFEN / 2, RAHMEN_D - 0.5, RAHMEN_D + WAND))
    for (x, u) in (GRIFF, STREBE):
        z = trimesh.creation.cylinder(radius=STIFT / 2, height=4.5, sections=40)
        z.apply_translation([x, u, RAHMEN_D + 4.5 / 2 - 0.5])
        teile.append(z)
    silber = vereinen(teile)
    schwarz = vereinen([trimesh.creation.extrude_polygon(p, RAHMEN_D) for p in polys(reifen)])
    return silber, schwarz


# ---------- Griff / Strebe (liegend entlang x) ----------
def stange():
    L = KORB_B - SPIEL
    s = trimesh.creation.cylinder(radius=STANGE_R, height=L, sections=48)
    s.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    s = s.intersection(quader(-L, L, -10, 10, -3.4, 10))          # flache Auflage
    for vz in (-1, 1):
        l = trimesh.creation.cylinder(radius=STIFTLOCH / 2, height=10, sections=40)
        l.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
        l.apply_translation([vz * L / 2, 0, 0])
        s = s.difference(l)
    s.apply_translation([0, 0, 3.4])
    return s


# ---------- Schild aus der vorhandenen Datei lesen ----------
def schild():
    xml = zipfile.ZipFile(HIER + 'forstwald-schild-70x20.3mf').read('3D/3dmodel.model').decode()
    out = {}
    for name, body in re.findall(r'<object id="\d+" name="(\w+)" type="model"[^>]*><mesh>(.*?)</mesh>', xml, re.S):
        v = np.array(re.findall(r'x="([-\d.]+)" y="([-\d.]+)" z="([-\d.]+)"', body), float)
        f = np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"', body), int)
        out[name] = trimesh.Trimesh(v, f, process=False)
    return out


# ---------- 3MF schreiben ----------
def schreibe_3mf(pfad, objekte):
    """objekte: Liste von (Name, [(Teilname, Farbe, Mesh), ...]) – schon auf der Platte platziert."""
    farben = list(FARBE)
    res, items, oid = '', '', 1
    for name, teile in objekte:
        comps = ''
        for tn, farbe, m in teile:
            v = ''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(p) for p in m.vertices)
            t = ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in m.faces)
            res += '<object id="%d" name="%s" type="model" pid="100" pindex="%d"><mesh><vertices>%s</vertices><triangles>%s</triangles></mesh></object>' % (
                oid, tn, farben.index(farbe), v, t)
            comps += '<component objectid="%d"/>' % oid
            oid += 1
        res += '<object id="%d" name="%s" type="model"><components>%s</components></object>' % (oid, name, comps)
        items += '<item objectid="%d"/>' % oid
        oid += 1
    mats = ''.join('<base name="%s" displaycolor="%s"/>' % kv for kv in FARBE.items())
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="de" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>'
             '<basematerials id="100">%s</basematerials>%s</resources><build>%s</build></model>') % (mats, res, items)
    with zipfile.ZipFile(pfad, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', model)


def versetzt(m, dx, dy, dz=0, spiegeln=False):
    m = m.copy()
    if spiegeln:
        m.apply_transform(np.diag([-1, 1, 1, 1]))   # trimesh dreht die Flächen selbst um
    m.apply_translation([dx, dy, dz])
    return m


def trafo(m, ex, ey, ez, o):
    """Lokale Achsen ex/ey/ez (Weltkoordinaten) und Ursprung o anwenden."""
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = ex, ey, ez, o
    m = m.copy()
    m.apply_transform(T)
    return m


if __name__ == '__main__':
    K = korb()
    RS, RR = rahmen()
    ST = stange()
    SCH = schild()
    for n, m in [('Korb', K), ('Rahmen', RS), ('Reifen', RR), ('Stange', ST)]:
        b = m.bounds
        print('%-7s dicht=%s  Volumen %.1f cm³  Größe %.1f x %.1f x %.1f' % (
            n, m.is_watertight, m.volume / 1000, *(b[1] - b[0])))

    # --- Druckplatte: alles liegend ---
    kb = K.bounds
    platte = [
        ('Korb', [('korb', 'silber', versetzt(K, 10 - kb[0][0], 125 - kb[0][1], -KORB_Z))]),
        ('Seitenrahmen-A', [('rahmen', 'silber', versetzt(RS, 10, 5)), ('reifen', 'schwarz', versetzt(RR, 10, 5))]),
        ('Seitenrahmen-B', [('rahmen', 'silber', versetzt(RS, 235, 5, spiegeln=True)),
                            ('reifen', 'schwarz', versetzt(RR, 235, 5, spiegeln=True))]),
        ('Griff', [('griff', 'gruen', versetzt(ST, 180, 135))]),
        ('Strebe', [('strebe', 'silber', versetzt(ST, 180, 150))]),
        ('Schild', [(n, {'platte': 'weiss', 'gruen': 'gruen', 'grau': 'grau'}[n], versetzt(m, 180, 180))
                    for n, m in SCH.items()]),
    ]
    alle = np.vstack([m.bounds for _, t in platte for _, _, m in t])
    print('Druckplatte belegt: %.0f x %.0f mm, Höhe %.0f mm' % (alle[:, 0].max(), alle[:, 1].max(), alle[:, 2].max()))
    schreibe_3mf(HIER + 'forstwald-wagen-druckplatte.3mf', platte)

    # --- Zusammenbau für die Vorschau ---
    yb = KORB_B / 2
    bau = [('silber', K)]
    for farbe, m in (('silber', RS), ('schwarz', RR)):
        bau.append((farbe, trafo(m, [1, 0, 0], [0, 0, 1], [0, 1, 0], [0, -yb - RAHMEN_D, 0])))
        bau.append((farbe, trafo(m, [1, 0, 0], [0, 0, 1], [0, -1, 0], [0, yb + RAHMEN_D, 0])))
    for farbe, (x, z) in (('gruen', GRIFF), ('silber', STREBE)):
        bau.append((farbe, trafo(ST, [0, 1, 0], [-1, 0, 0], [0, 0, 1], [x, 0, z - 3.4])))
    a = math.atan2(NEIGUNG, KORB_H)
    zm = loch_z(3) + LOCH / 2
    for n, m in SCH.items():
        bau.append(({'platte': 'weiss', 'gruen': 'gruen', 'grau': 'grau'}[n],
                    trafo(m, [0, 1, 0], [math.sin(a), 0, math.cos(a)], [math.cos(a), 0, -math.sin(a)],
                          [x_vorn(zm), 0, zm])))
    # Prüfung: stoßen Rahmen/Zapfen in massives Korbmaterial?
    for farbe, m in bau:
        assert m.volume > 0, farbe
    for farbe, m in bau[1:3]:
        ueber = K.intersection(m)
        print('Überschneidung Rahmen/Korb: %.2f mm³' % (ueber.volume if len(ueber.faces) else 0))
    np.savez(HIER + '_vorschau.npz', **{'%02d_%s_%s' % (i, f, t): a_ for i, (f, m) in enumerate(bau)
                                        for t, a_ in (('v', m.vertices), ('f', m.faces))})
