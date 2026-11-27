"""Dije flor 55x55 mm, 5 mm grosor, agujero 5 mm, blanco con manchas negras (2 colores)."""
import numpy as np, trimesh
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from shapely import affinity
import manifold3d as m3d

ANCHO, GROSOR, AGUJERO = 55.0, 5.0, 5.0
PROF_MANCHA = 0.6          # profundidad de la mancha en cada cara (3 capas de 0.2)
rng = np.random.default_rng(7)

# --- contorno de flor de 5 pétalos, bordes orgánicos ---
d, rp = 15.0, 11.5
petalos = [Point(d*np.cos(a), d*np.sin(a)).buffer(rp, 128)
           for a in np.pi/2 + np.arange(5)*2*np.pi/5]
flor = unary_union(petalos + [Point(0, 0).buffer(d)]).buffer(-2.5, 128).buffer(2.5, 128)
minx, miny, maxx, maxy = flor.bounds
flor = affinity.scale(flor, ANCHO/(maxx-minx), ANCHO/(maxy-miny), origin=(0, 0))
minx, miny, maxx, maxy = flor.bounds
flor = affinity.translate(flor, -(minx+maxx)/2, -(miny+maxy)/2)

# agujero en el pétalo superior
cy_hole = flor.bounds[3] - 3.0 - AGUJERO/2 - 3.5
agujero = Point(0, cy_hole).buffer(AGUJERO/2, 96)
cuerpo2d = flor.difference(agujero)

# --- manchas tipo salpicadura ---
def blob(cx, cy, r):
    t = np.linspace(0, 2*np.pi, 64, endpoint=False)
    k = rng.integers(3, 6)
    rr = r*(1 + 0.18*np.sin(k*t + rng.uniform(0, 6)) + 0.08*np.sin((k+2)*t + rng.uniform(0, 6)))
    return Polygon(np.c_[cx + rr*np.cos(t)*rng.uniform(.85, 1.15), cy + rr*np.sin(t)])

zona = cuerpo2d.buffer(-1.2)
evitar = agujero.buffer(1.5)
manchas = []
for r, n in [(3.2, 9), (2.0, 14), (1.1, 22)]:
    intentos = 0
    while n and intentos < 4000:
        intentos += 1
        x, y = rng.uniform(-27, 27, 2)
        b = blob(x, y, r*rng.uniform(.75, 1.2))
        if zona.contains(b) and not b.intersects(evitar) and \
           all(b.distance(o) > 1.0 for o in manchas):
            manchas.append(b); n -= 1

def manchas_cara(espejo):
    g = unary_union(manchas)
    return affinity.scale(g, -1, 1, origin=(0, 0)) if espejo else g

def extruir(geom, h, z0=0.0):
    polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    out = None
    for p in polys:
        p = p.simplify(0.02)
        contornos = [np.asarray(p.exterior.coords)[:-1]] + \
                    [np.asarray(i.coords)[:-1][::-1] for i in p.interiors]
        cs = m3d.CrossSection([c.tolist() for c in contornos], m3d.FillRule.EvenOdd)
        sol = m3d.Manifold.extrude(cs, h).translate((0, 0, z0))
        out = sol if out is None else out + sol
    return out

def a_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))

cuerpo = extruir(cuerpo2d, GROSOR)
# cara superior y cara trasera (manchas distintas atrás: espejo) -> se ve pintada por ambos lados
negro = extruir(manchas_cara(False), PROF_MANCHA, GROSOR-PROF_MANCHA) + \
        extruir(manchas_cara(True).difference(evitar), PROF_MANCHA, 0)
blanco = cuerpo - negro
negro = negro ^ cuerpo  # intersección

mb, mn = a_trimesh(blanco), a_trimesh(negro)
mb.visual.face_colors = [245, 243, 238, 255]
mn.visual.face_colors = [25, 25, 25, 255]
mb.export("flor_blanco.stl"); mn.export("flor_negro.stl")
esc = trimesh.Scene(); esc.add_geometry(mb, "Blanco"); esc.add_geometry(mn, "Negro_manchas")
esc.export("flor_2colores.3mf")
print("vol blanco cm3 %.2f | negro cm3 %.2f | manchas %d" % (mb.volume/1000, mn.volume/1000, len(manchas)))
print("bbox", mb.bounds[1]-mb.bounds[0], "watertight", mb.is_watertight, mn.is_watertight)

# --- vista previa ---
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as P
fig, ax = plt.subplots(figsize=(6, 6), dpi=150)
def dib(g, **kw):
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        ax.add_patch(P(np.asarray(p.exterior.coords), **kw))
        for i in p.interiors: ax.add_patch(P(np.asarray(i.coords), fc="#f6c9d6", ec="none"))
ax.set_facecolor("#f6c9d6")
dib(cuerpo2d, fc="#f5f3ee", ec="#bbb", lw=1)
dib(unary_union(manchas), fc="#191919", ec="none")
ax.set_xlim(-31, 31); ax.set_ylim(-31, 31); ax.set_aspect("equal")
ax.set_title("Flor 55 x 55 mm · 5 mm · agujero Ø5 mm")
plt.savefig("vista_previa.png", bbox_inches="tight")
