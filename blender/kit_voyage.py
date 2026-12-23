"""Troisième partie du kit : modèles des villes « voyage » (Tokyo, Venise, Strasbourg, Marrakech,
Rio, Londres, Luna Park). Importé par build_kit.py. Mêmes conventions que kit_loufoque.py :
+x vers l'avant, z = 0 au sol, T_<rôle> teinté par instance (4 rôles au plus), K_<nom> fixe,
modèles muraux dans le plan XZ, face visible vers -y.

En plus : N_<nom> (fixe) et T_lum / T_lum2 (teintés) sont LUMINEUX. L'app les dessine sans
ombre, avec un halo la nuit. Jamais jaunes : une lumière jaune cacherait les canards.

Ces modèles ne vont pas dans assets/kit.glb : chaque ville qui s'en sert embarque les siens
dans assets/scenes/<ville>/kit.glb (build_quartier.py).
"""
import math
import random

import bmesh

from citygen.geo import Builder, register, xf
from kit_loufoque import DESSINS

register({
    "T_lum": "#FF5FA8", "T_lum2": "#4FE3F2",
    "N_Creme": "#FFF0D2", "N_Rouge": "#FF5A4D", "N_Cyan": "#6FE8F5", "N_Rose": "#FF7FBB", "N_Vert": "#5BF29A",
    "K_Nuit": "#232A4A", "K_Neige": "#F4F8FF", "K_Glace": "#BFE6F5", "K_Pierre": "#CFC8BC", "K_Laque": "#C8362E",
    "K_Violet": "#8A55C8", "K_Turquoise": "#2FB8B0", "K_Dromadaire": "#CF9A62", "K_Flamant": "#F78FB3",
    "K_Kaiju": "#59B98A", "K_Sapin": "#2F7A52", "K_Brique": "#A8503A", "K_Roche": "#8D8794", "K_Mousse": "#6FA85A",
    "K_Bleute": "#4D6FA8", "K_Renard": "#D9702E", "K_Toile": "#F1E3C8",
})
H = math.pi / 2
TETE = 1.37


# ---- outils ------------------------------------------------------------------
def raye(b, mats, profil, matrix=None, seg=16):
    """Surface de révolution en fuseaux de couleurs alternées (chapiteau, montgolfière, parapluie)."""
    for k, mat in enumerate(mats):
        tmp = bmesh.new()
        for i in range(k, seg, len(mats)):
            a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            for (r0, z0), (r1, z1) in zip(profil, profil[1:]):
                pts = [(r0, a0, z0), (r0, a1, z0), (r1, a1, z1), (r1, a0, z1)]
                vus = []
                for r, a, z in pts:
                    p = (r * math.cos(a), r * math.sin(a), z)
                    if p not in vus:
                        vus.append(p)
                if len(vus) > 2:
                    tmp.faces.new([tmp.verts.new(p) for p in vus])
        bmesh.ops.remove_doubles(tmp, verts=tmp.verts, dist=1e-4)
        b._coller(tmp, mat, True, matrix)


def glyphes(b, mat, lignes, px, cx, z0, y, ep=0.05, perp=False):
    """Dessin en pixels sur un panneau (face -y), ou sur ses deux faces ±x si perp."""
    large = max(len(x) for x in lignes)
    for r, ligne in enumerate(lignes):
        z = z0 + (len(lignes) - 1 - r + 0.5) * px
        c = 0
        while c < len(ligne):
            if ligne[c] != "#":
                c += 1
                continue
            d = c
            while d < len(ligne) and ligne[d] == "#":
                d += 1
            u, w = ((c + d) / 2 - large / 2) * px, (d - c) * px
            if perp:
                b.box(mat, (ep, w, px), (cx, y + u, z))
            else:
                b.box(mat, (w, ep, px), (cx + u, y, z))
            c = d


def anneau(b, mat, r, ep, matrix=None, n=16, plan="xy"):
    """Tore à facettes, fait de petits tubes."""
    pt = {"xy": lambda a: (r * math.cos(a), r * math.sin(a), 0), "xz": lambda a: (r * math.cos(a), 0, r * math.sin(a)),
          "yz": lambda a: (0, r * math.cos(a), r * math.sin(a))}[plan]
    for i in range(n):
        p, q = pt(2 * math.pi * i / n), pt(2 * math.pi * (i + 1) / n)
        if matrix is not None:
            p, q = matrix @ xf(p).translation, matrix @ xf(q).translation
        b.tube(mat, p, q, ep, ep, seg=5)


def roue(b, x, y, r, larg=0.16):
    b.cyl("K_Pneu", r, larg, xf((x, y, r), rot=(H, 0, 0)), seg=12)
    b.cyl("K_Chrome", r * 0.45, larg + 0.03, xf((x, y, r), rot=(H, 0, 0)), seg=8)


def pattes(b, mat, xs, y, h, r0, r1, seg=5):
    for x in xs:
        for s in (1, -1):
            b.tube(mat, (x, s * y, 0.02), (x, s * y, h), r0, r1, seg=seg)


def yeux(b, x, y, z, r):
    for s in (1, -1):
        b.sphere("K_Oeil", r, xf((x, s * y, z)), u=5, v=3)


# ---- suspendus aux cordes et aux façades ---------------------------------------
def ampoule():
    b = Builder("Ampoule")
    b.ico("T_lum", 0.1, (0, 0, -0.12), sub=1)
    return b


def lanterne_papier():
    b = Builder("Lanterne_Papier")
    b.lathe("T_lum", [(0.12, -0.62), (0.24, -0.5), (0.27, -0.36), (0.24, -0.2), (0.12, -0.08)], seg=8)
    for z in (-0.64, -0.06):
        b.cyl("K_Fer", 0.13, 0.05, xf((0, 0, z)), seg=8)
    b.box("K_Rouge", (0.03, 0.03, 0.16), (0, 0, -0.74))
    return b


def fanion():
    b = Builder("Fanion")
    b.box("T_toile", (0.42, 0.02, 0.42), (0, 0, -0.21), rot=(math.pi, 0, 0), haut=(0.05, 1))
    return b


def linge():
    """Un vêtement ou un drap pendu, un peu de travers."""
    b = Builder("Linge")
    b.box("T_toile", (0.52, 0.03, 0.62), (0, 0, -0.33))
    for s in (1, -1):
        b.box("T_toile", (0.2, 0.03, 0.22), (s * 0.33, 0, -0.14), rot=(0, s * 0.5, 0))
        b.box("K_Bois", (0.03, 0.05, 0.08), (s * 0.2, 0, 0.0))
    return b


def etoile(nom="Etoile_Lum"):
    b = Builder(nom)
    for i in range(5):
        a = H + i * 2 * math.pi / 5
        b.box("T_lum", (0.24, 0.1, 0.42), (0.2 * math.cos(a), 0, 0.2 * math.sin(a)), rot=(0, H - a, 0), haut=(0.05, 0.4))
    b.ico("T_lum", 0.17, (0, 0, 0), (1, 0.6, 1), sub=1)
    return b


KATAKANA = {
    "KA": ["...#...", "#######", "...#..#", "..##..#", "..#...#", ".#...##", "#...##."],
    "MO": [".#####.", "...#...", "...#...", "#######", "...#...", "...#..#", "...####"],
    "RA": [".#####.", ".......", "#######", "......#", ".....#.", "...##..", "###...."],
    "-": ["...#..."] * 7,
    "ME": ["......#", ".....#.", ".#..#..", "..###..", "...##..", "..#..#.", "##....."],
    "N": ["##.....", "..#...#", "......#", ".....#.", "....#..", "..##...", "##....."],
    "SU": ["######.", "....#..", "....#..", "...#...", "..#.#..", ".#...#.", "#.....#"],
    "SHI": ["##.....", "..#....", "##....#", "..#..#.", "....#..", "..##...", "##....."],
    "BA": [".....##", "..#.#..", "..#..#.", ".#...#.", ".#....#", "#.....#", "......."],
}


def enseigne(nom, signes):
    """Enseigne verticale lumineuse : caisson sombre, cadre et signes en néon. カモ = canard."""
    b = Builder(nom)
    px, h = 0.095, 0.3 + len(signes) * 0.8
    b.box("K_Nuit", (0.96, 0.26, h), (0, -0.2, h / 2))
    for x in (-0.47, 0.47):
        b.box("T_lum2", (0.06, 0.3, h), (x, -0.2, h / 2))
    for z in (0.03, h - 0.03):
        b.box("T_lum2", (1.0, 0.3, 0.06), (0, -0.2, z))
    for i, s in enumerate(signes):
        glyphes(b, "T_lum", KATAKANA[s], px, 0, h - 0.12 - (i + 1) * 0.8 + 0.06, -0.35)
    return b


def enseigne_canard():
    b = Builder("Enseigne_Canard")
    b.box("K_Nuit", (1.5, 0.16, 1.2), (0, -0.12, 0.6))
    glyphes(b, "T_lum", DESSINS["Canard"], 0.14, 0, 0.12, -0.22)
    return b


def enseigne_perp(nom, dessin, fond="T_toile", trait="K_Blanc"):
    """Panneau de bois suspendu à une potence, perpendiculaire à la façade."""
    b = Builder(nom)
    b.tube("K_Fer", (0, 0, 0.72), (0, -1.0, 0.72), 0.025, 0.025, seg=4)
    b.tube("K_Fer", (0, 0, 0.45), (0, -0.4, 0.72), 0.02, 0.02, seg=4)
    b.rbox(fond, (0.08, 0.8, 0.62), (0, -0.62, 0.32), bevel=0.03, smooth=False)
    for s in (1, -1):
        glyphes(b, trait, dessin, 0.07, s * 0.05, 0.1, -0.62, 0.03, perp=True)
    return b


CHOPE = ["#####..", "#####.#", "#####.#", "#####.#", "#####..", "#####.."]
TASSE = ["#.#.#..", ".......", "#####..", "#####.#", "#####.#", ".###..."]


def climatiseur():
    b = Builder("Climatiseur")
    b.rbox("K_Ivoire", (0.85, 0.4, 0.6), (0, -0.22, 0.3), bevel=0.04, smooth=False)
    b.cyl("K_Chrome", 0.21, 0.04, xf((-0.14, -0.44, 0.3), rot=(H, 0, 0)), seg=10)
    b.box("K_Fer", (0.03, 0.05, 0.38), (-0.14, -0.45, 0.3))
    b.box("K_Fer", (0.38, 0.05, 0.03), (-0.14, -0.45, 0.3))
    b.tube("K_Ivoire", (0.38, -0.1, 0.1), (0.4, -0.06, -0.8), 0.035, 0.035, seg=4)
    return b


def couronne_noel():
    """Couronne de l'Avent accrochée à hauteur d'yeux au-dessus d'une porte."""
    b = Builder("Couronne_Noel")
    anneau(b, "K_Sapin", 0.36, 0.11, xf((0, -0.1, 1.75)), n=10, plan="xz")
    for i in range(6):
        a = i * math.pi / 3
        b.sphere("K_Rouge", 0.06, xf((0.36 * math.cos(a), -0.2, 1.75 + 0.36 * math.sin(a))), u=5, v=3)
    for s in (1, -1):
        b.box("K_Rouge", (0.24, 0.06, 0.13), (s * 0.13, -0.2, 1.4), rot=(0, s * 0.35, 0))
    return b


def bretzel():
    b = Builder("Bretzel")
    b.tube("K_Fer", (0, 0, 0.95), (0, -0.5, 0.95), 0.025, 0.025, seg=4)
    pts = [(0.0, 0.0), (0.24, 0.12), (0.42, 0.36), (0.32, 0.62), (0.1, 0.55), (0.0, 0.32), (-0.18, 0.05)]
    for s in (1, -1):
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            b.tube("K_Tronc", (s * x0, -0.42, z0 + 0.1), (s * x1, -0.42, z1 + 0.1), 0.065, 0.065, seg=5)
    return b


def arc(nom, genre):
    """Encadrement de fenêtre : ogive vénitienne ou arc outrepassé, posé sur l'appui."""
    b = Builder(nom)
    for s in (1, -1):
        b.box("T_toile", (0.14, 0.14, 1.12), (s * 0.62, -0.05, 0.56))
        b.box("T_toile", (0.24, 0.2, 0.1), (s * 0.62, -0.05, 1.12))
    if genre == "venise":  # deux arcs qui se rejoignent en pointe, avec un trèfle
        pts = [(0.62, 1.15), (0.58, 1.45), (0.4, 1.72), (0.16, 1.92), (0.0, 2.25)]
        b.sphere("T_toile", 0.09, xf((0, -0.06, 2.32)), u=6, v=4)
    else:
        pts = [(0.52, 1.12), (0.68, 1.32), (0.66, 1.6), (0.42, 1.85), (0.0, 1.95)]
        b.box("T_toile", (1.7, 0.08, 0.1), (0, -0.04, 2.1))
    for s in (1, -1):
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            b.tube("T_toile", (s * x0, -0.06, z0), (s * x1, -0.06, z1), 0.085, 0.085, seg=5)
    b.box("T_toile", (1.5, 0.22, 0.1), (0, -0.07, -0.03))
    return b


def moucharabieh():
    """Balcon de bois ajouré, sur la moitié basse de la fenêtre : on voit au-dessus."""
    b = Builder("Moucharabieh")
    b.box("K_Tronc", (1.5, 0.6, 0.1), (0, -0.3, -0.12))
    b.box("K_Tronc", (1.5, 0.06, 0.08), (0, -0.58, 0.45))
    for i in range(7):
        b.box("K_Bois", (0.07, 0.05, 0.55), (-0.69 + i * 0.23, -0.58, 0.17))
    for i in range(2):
        b.box("K_Bois", (1.45, 0.04, 0.05), (0, -0.59, 0.06 + i * 0.2))
    for s in (1, -1):
        b.box("K_Tronc", (0.07, 0.6, 0.6), (s * 0.72, -0.3, 0.17))
        b.tube("K_Tronc", (s * 0.6, 0, -0.6), (s * 0.6, -0.5, -0.15), 0.045, 0.045, seg=4)
    return b


def applique():
    """Lanterne d'applique, au-dessus d'une porte."""
    b = Builder("Applique")
    b.tube("K_Fer", (0.75, 0, 2.6), (0.75, -0.35, 2.7), 0.025, 0.025, seg=4)
    b.lathe("T_lum", [(0.07, 2.2), (0.12, 2.34), (0.09, 2.5)], xf((0.75, -0.35, 0)), seg=6)
    b.cone("K_Fer", 0.15, 0.02, 0.14, xf((0.75, -0.35, 2.57)), seg=6)
    return b


def cadre_ampoules():
    """Enseigne de théâtre bordée d'ampoules."""
    b = Builder("Cadre_Ampoules")
    b.rbox("T_toile", (2.6, 0.2, 0.85), (0, -0.12, 0.42), bevel=0.06, smooth=False)
    b.box("K_Nuit", (2.2, 0.06, 0.5), (0, -0.23, 0.42))
    for i in range(3):
        glyphes(b, "T_lum", DESSINS[("Coeur", "Canard", "Couronne")[i]], 0.062, -0.72 + i * 0.72, 0.22, -0.27, 0.04)
    for i in range(9):
        for z in (0.07, 0.78):
            b.ico("N_Creme", 0.055, (-1.2 + i * 0.3, -0.24, z), sub=1)
    return b


# ---- toits ---------------------------------------------------------------------
def panneau_toit():
    b = Builder("Panneau_Toit")
    for x in (-1.0, 1.0):
        b.tube("K_Fer", (x, 0, 0), (x, 0, 2.4), 0.05, 0.05, seg=5)
        b.tube("K_Fer", (x, 0.8, 0), (x, 0.05, 1.7), 0.035, 0.035, seg=4)
    b.box("K_Nuit", (3.0, 0.16, 1.7), (0, -0.05, 1.75))
    for x in (-1.5, 1.5):
        b.box("T_lum2", (0.08, 0.22, 1.78), (x, -0.05, 1.75))
    for z in (0.9, 2.6):
        b.box("T_lum2", (3.08, 0.22, 0.08), (0, -0.05, z))
    glyphes(b, "T_lum", DESSINS["Canard"], 0.15, -0.55, 1.22, -0.16)
    glyphes(b, "T_lum", DESSINS["Coeur"], 0.1, 0.85, 1.4, -0.16)
    return b


def antenne():
    b = Builder("Antenne")
    b.tube("K_Fer", (0, 0, 0), (0, 0, 2.2), 0.03, 0.02, seg=4)
    for i, z in enumerate((1.4, 1.7, 2.0)):
        b.box("K_Chrome", (0.03, 1.1 - i * 0.25, 0.03), (0, 0, z))
    return b


def parabole():
    b = Builder("Parabole")
    b.tube("K_Fer", (0, 0, 0), (0, 0, 0.7), 0.04, 0.04, seg=5)
    b.lathe("K_Ivoire", [(0, 0), (0.25, 0.04), (0.48, 0.18), (0.46, 0.21), (0.24, 0.08), (0, 0.05)],
            xf((0.05, 0, 0.75), rot=(0, 0.95, 0)), seg=12)
    b.tube("K_Fer", (0.1, 0, 0.72), (0.52, 0, 1.0), 0.02, 0.02, seg=4)
    return b


def tapis():
    b = Builder("Tapis")
    b.box("T_toile", (2.0, 1.2, 0.03), (0, 0, 0.015))
    b.box("T_b1", (1.6, 0.85, 0.03), (0, 0, 0.022))
    b.box("K_Toile", (0.5, 0.5, 0.03), (0, 0, 0.028), rot=(0, 0, math.pi / 4))
    for s in (1, -1):
        b.box("K_Toile", (0.24, 0.24, 0.03), (s * 0.55, 0, 0.028), rot=(0, 0, math.pi / 4))
        b.box("K_Toile", (0.1, 1.15, 0.02), (s * 1.03, 0, 0.012))
    return b


def theiere_set():
    b = Builder("Theiere_Set")
    b.cyl("K_Or", 0.36, 0.04, xf((0, 0, 0.3)), seg=12)
    b.cyl("K_Tronc", 0.1, 0.28, xf((0, 0, 0.14)), seg=6)
    b.lathe("K_Chrome", [(0.06, 0.32), (0.13, 0.4), (0.1, 0.52), (0.03, 0.58), (0, 0.64)], seg=8)
    b.tube("K_Chrome", (0.1, 0, 0.42), (0.24, 0, 0.55), 0.025, 0.015, seg=4)
    for a in (1.2, 2.6, 4.0):
        b.cyl("K_Turquoise", 0.035, 0.08, xf((0.25 * math.cos(a), 0.25 * math.sin(a), 0.36)), seg=6)
    return b


def pots_cheminee():
    b = Builder("Pots_Cheminee")
    for i, h in enumerate((0.55, 0.42, 0.6, 0.45)):
        b.lathe("K_Terre", [(0.13, 0), (0.1, h * 0.8), (0.14, h * 0.85), (0.13, h), (0.08, h)], xf((-0.84 + i * 0.56, 0, 0)), seg=7)
    return b


def caisse_eau():
    """Réservoir bleu des toits de Rio."""
    b = Builder("Caisse_Eau")
    b.lathe("K_Bleu", [(0.5, 0), (0.62, 0.75), (0.66, 0.78), (0.66, 0.86), (0.3, 1.0), (0, 1.02)], seg=10)
    return b


def cigogne():
    """Cigogne sur son nid, bec rouge et long."""
    b = Builder("Cigogne")
    b.lathe("K_Tronc", [(0.35, 0), (0.55, 0.18), (0.5, 0.26), (0.3, 0.16), (0, 0.14)], seg=9)
    for s in (1, -1):
        b.tube("K_Rouge", (0.0, s * 0.06, 0.15), (0.0, s * 0.06, 0.65), 0.018, 0.018, seg=4)
    b.sphere("K_Blanc", 0.2, xf((0, 0, 0.78), (1.4, 0.9, 0.9)), u=8, v=5)
    b.box("K_Fer", (0.3, 0.2, 0.1), (-0.26, 0, 0.78), rot=(0, -0.25, 0))
    b.tube("K_Blanc", (0.18, 0, 0.85), (0.27, 0, 1.2), 0.06, 0.045, seg=6)
    b.sphere("K_Blanc", 0.085, xf((0.3, 0, 1.25)), u=6, v=4)
    b.cone("K_Rouge", 0.03, 0.0, 0.38, xf((0.54, 0, 1.2), rot=(0, H + 0.18, 0)), seg=5)
    yeux(b, 0.35, 0.06, 1.28, 0.014)
    return b


def igloo():
    b = Builder("Igloo")
    b.sphere("K_Neige", 1.0, xf((0, 0, 0)), half=True, u=12, v=8)
    b.cyl("K_Neige", 0.45, 0.6, xf((1.05, 0, 0.12), rot=(0, H, 0)), seg=10)
    b.cyl("K_Interieur", 0.32, 0.62, xf((1.06, 0, 0.12), rot=(0, H, 0)), seg=10)
    return b


# ---- véhicules --------------------------------------------------------------------
def kei():
    """Petite voiture cube japonaise."""
    b = Builder("Kei")
    b.rbox("T_caisse", (3.1, 1.45, 0.8), (0, 0, 0.7), bevel=0.14)
    b.rbox("K_VitreAuto", (2.35, 1.36, 0.6), (-0.25, 0, 1.36), bevel=0.12)
    b.rbox("T_caisse", (2.3, 1.4, 0.12), (-0.25, 0, 1.7), bevel=0.05)
    for x in (-1.38, -0.2, 0.86):
        b.rbox("T_caisse", (0.1, 1.42, 0.6), (x, 0, 1.36), bevel=0.03)
    for x in (1.0, -1.0):
        for y in (0.66, -0.66):
            roue(b, x, y, 0.29)
    for s in (1, -1):
        b.sphere("K_Phare", 0.13, xf((1.52, s * 0.48, 0.78), (0.5, 1, 1)), u=6, v=4)
        b.rbox("K_Feu", (0.06, 0.14, 0.3), (-1.54, s * 0.55, 0.85), bevel=0.02)
    b.box("K_Blanc", (0.06, 1.2, 0.12), (1.55, 0, 0.48))
    return b


def scooter():
    b = Builder("Scooter")
    for x in (0.6, -0.55):
        roue(b, x, 0, 0.22, 0.12)
    b.rbox("T_caisse", (0.8, 0.34, 0.36), (-0.35, 0, 0.5), bevel=0.12)
    b.rbox("T_caisse", (0.7, 0.3, 0.1), (0.1, 0, 0.28), bevel=0.04)
    b.rbox("T_caisse", (0.12, 0.4, 0.62), (0.45, 0, 0.6), rot=(0, -0.2, 0), bevel=0.05)
    b.rbox("K_Fer", (0.6, 0.28, 0.1), (-0.35, 0, 0.72), bevel=0.04)
    b.tube("K_Fer", (0.4, -0.3, 1.0), (0.4, 0.3, 1.0), 0.025, 0.025, seg=4)
    b.sphere("K_Phare", 0.08, xf((0.5, 0, 0.9)), u=6, v=4)
    return b


def coque(b, mat, long, larg, haut, relevee=0.5, n=9):
    """Coque de bateau en tranches : pointue et relevée aux deux bouts. Flotte à z = 0."""
    for i in range(n):
        t0, t1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
        tm = (t0 + t1) / 2
        w = larg * math.sqrt(max(0.03, 1 - tm * tm))
        z = relevee * abs(tm) ** 3
        b.box(mat, (long / n * 1.02, w, haut), (tm * long / 2, 0, z + haut / 2 - 0.12))
    return b


def gondole():
    b = Builder("Gondole")
    coque(b, "K_Fer", 7.2, 1.25, 0.46, 0.75, 13)
    b.box("K_Tronc", (4.2, 0.8, 0.04), (0, 0, 0.36))
    b.tube("K_Chrome", (3.5, 0, 0.75), (3.75, 0, 1.45), 0.07, 0.04, seg=5)     # fer de proue
    for i in range(5):
        b.box("K_Chrome", (0.26, 0.05, 0.05), (3.78 - i * 0.03, 0, 0.85 + i * 0.12))
    b.tube("K_Fer", (-3.4, 0, 0.7), (-3.8, 0, 1.25), 0.07, 0.03, seg=5)
    b.rbox("T_toile", (0.8, 0.8, 0.25), (-0.4, 0, 0.45), bevel=0.08)
    b.rbox("T_toile", (0.2, 0.85, 0.6), (-0.8, 0, 0.65), bevel=0.08)
    b.tube("K_Bois", (-2.6, -0.5, 1.4), (-1.0, -1.1, -0.1), 0.025, 0.045, seg=4)
    return b


def barque():
    b = Builder("Barque")
    coque(b, "T_caisse", 4.0, 1.5, 0.5, 0.3, 9)
    b.box("K_Blanc", (3.2, 1.36, 0.05), (0, 0, 0.36))
    b.box("K_Bois", (2.9, 1.1, 0.05), (0, 0, 0.39))
    for x in (-0.8, 0.7):
        b.box("K_Tronc", (0.3, 1.3, 0.08), (x, 0, 0.5))
    b.tube("K_Bois", (0.0, -0.6, 0.55), (0.5, -1.7, 0.05), 0.03, 0.03, seg=4)
    b.tube("K_Bois", (0.0, 0.6, 0.55), (0.5, 1.7, 0.05), 0.03, 0.03, seg=4)
    return b


def vaporetto():
    b = Builder("Vaporetto")
    coque(b, "K_Blanc", 9.4, 2.6, 0.75, 0.25, 11)
    b.box("K_Bleute", (8.6, 2.5, 0.12), (0, 0, 0.42))
    b.rbox("K_Blanc", (5.6, 2.2, 0.8), (-0.6, 0, 1.1), bevel=0.08, smooth=False)
    b.box("K_VitreAuto", (5.3, 2.24, 0.6), (-0.6, 0, 1.75))
    for i in range(7):
        b.box("K_Blanc", (0.1, 2.28, 0.6), (-3.2 + i * 0.87, 0, 1.75))
    b.rbox("K_Blanc", (6.3, 2.5, 0.14), (-0.6, 0, 2.12), bevel=0.04)
    b.rbox("K_Bleute", (1.0, 1.4, 0.7), (1.6, 0, 2.5), bevel=0.08)
    b.tube("K_Fer", (-2.6, 0, 2.1), (-2.6, 0, 3.0), 0.03, 0.02, seg=4)
    b.box("K_Rouge", (0.5, 0.03, 0.3), (-2.9, 0, 2.85))
    for s in (1, -1):
        anneau(b, "K_Orange", 0.24, 0.06, xf((2.5, s * 1.18, 1.0)), n=8, plan="xz")
    return b


def bus_etage():
    """Autobus à impériale."""
    b = Builder("Bus_Etage")
    b.rbox("T_caisse", (8.2, 2.35, 3.7), (0, 0, 2.3), bevel=0.22)
    for z in (1.75, 3.35):
        b.box("K_VitreAuto", (7.5, 2.39, 0.8), (-0.05, 0, z))
        b.box("K_VitreAuto", (8.24, 1.95, 0.8), (0, 0, z))
        for i in range(7):
            b.box("T_caisse", (0.13, 2.42, 0.82), (-3.3 + i * 1.1, 0, z))
    b.box("K_Ivoire", (8.24, 2.4, 0.14), (0, 0, 2.55))
    for s in (1, -1):  # publicité : un canard, évidemment
        b.box("K_Blanc", (3.6, 0.04, 0.42), (-0.4, s * 1.2, 2.56))
        for i in range(3):
            glyphes(b, "K_Bleu", DESSINS["Canard"], 0.05, -1.5 + i * 1.1, 2.39, s * 1.225, 0.02)
    b.rbox("K_Blanc", (0.06, 1.3, 0.24), (4.1, 0, 2.6), bevel=0.02)
    for x in (2.6, -2.4):
        for y in (1.1, -1.1):
            roue(b, x, y, 0.48, 0.24)
    for s in (1, -1):
        b.sphere("K_Phare", 0.17, xf((4.1, s * 0.8, 0.95), (0.4, 1, 1)), u=6, v=4)
        b.rbox("K_Feu", (0.06, 0.2, 0.3), (-4.1, s * 0.9, 0.95), bevel=0.02)
    return b


def taxi_noir():
    b = Builder("Taxi_Noir")
    b.rbox("K_Fer", (4.2, 1.7, 0.7), (0, 0, 0.7), bevel=0.2)
    b.rbox("K_VitreAuto", (2.3, 1.52, 0.68), (-0.35, 0, 1.3), bevel=0.24)
    b.rbox("K_Fer", (2.0, 1.5, 0.12), (-0.35, 0, 1.64), bevel=0.05)
    for x in (-1.3, -0.35, 0.62):
        b.rbox("K_Fer", (0.1, 1.56, 0.62), (x, 0, 1.3), bevel=0.03)
    b.rbox("N_Creme", (0.2, 0.6, 0.16), (0.3, 0, 1.78), bevel=0.03)
    b.rbox("K_Chrome", (0.08, 0.7, 0.4), (2.1, 0, 0.75), bevel=0.03)
    for x in (1.3, -1.3):
        for y in (0.8, -0.8):
            roue(b, x, y, 0.34, 0.2)
    for s in (1, -1):
        b.sphere("K_Phare", 0.16, xf((2.08, s * 0.6, 0.82), (0.5, 1, 1)), u=6, v=4)
        b.rbox("K_Feu", (0.06, 0.16, 0.2), (-2.1, s * 0.65, 0.8), bevel=0.02)
    return b


def ane_corps(b, x0, mat, clair):
    b.sphere(mat, 0.34, xf((x0, 0, 0.92), (1.55, 0.85, 0.9)), u=8, v=5)
    pattes_x = (x0 + 0.33, x0 - 0.33)
    pattes(b, mat, pattes_x, 0.16, 0.75, 0.05, 0.07)
    b.tube(mat, (x0 + 0.4, 0, 1.05), (x0 + 0.72, 0, 1.45), 0.15, 0.11, seg=6)
    b.rbox(mat, (0.42, 0.22, 0.24), (x0 + 0.88, 0, 1.45), rot=(0, 0.35, 0), bevel=0.08)
    b.rbox(clair, (0.16, 0.2, 0.18), (x0 + 1.05, 0, 1.38), rot=(0, 0.35, 0), bevel=0.06)
    for s in (1, -1):
        b.box(mat, (0.06, 0.08, 0.34), (x0 + 0.7, s * 0.09, 1.74), rot=(s * -0.2, -0.15, 0), haut=(0.5, 0.4))
        b.sphere("K_Oeil", 0.03, xf((x0 + 0.88, s * 0.11, 1.53)), u=5, v=3)
    b.tube(mat, (x0 - 0.5, 0, 1.0), (x0 - 0.62, 0, 0.55), 0.03, 0.03, seg=4)


def ane():
    b = Builder("Ane")
    ane_corps(b, 0.0, "K_Gris", "K_Ivoire")
    b.box("K_Rouge", (0.5, 0.62, 0.06), (0, 0, 1.22))
    for s in (1, -1):
        b.rbox("K_Bois", (0.5, 0.24, 0.4), (0, s * 0.42, 0.95), bevel=0.05)
        b.ico("K_Orange", 0.17, (0, s * 0.42, 1.18), sub=1)
    return b


def charrette():
    b = Builder("Charrette")
    ane_corps(b, 1.0, "K_Gris", "K_Ivoire")
    b.box("K_Bois", (1.7, 1.2, 0.1), (-0.95, 0, 0.75))
    for s in (1, -1):
        b.box("K_Bois", (1.7, 0.06, 0.34), (-0.95, s * 0.6, 0.95))
        b.cyl("K_Tronc", 0.5, 0.08, xf((-0.95, s * 0.72, 0.5), rot=(H, 0, 0)), seg=12)
        b.cyl("K_Bois", 0.4, 0.1, xf((-0.95, s * 0.72, 0.5), rot=(H, 0, 0)), seg=12)
        b.tube("K_Bois", (-0.1, s * 0.5, 0.78), (1.1, s * 0.36, 0.95), 0.035, 0.035, seg=4)
    rng = random.Random(2)
    for i in range(16):
        b.sphere(("K_Orange", "K_Rouge", "K_Pomme")[i % 3], 0.16,
                 xf((-1.65 + (i % 6) * 0.27, rng.uniform(-0.4, 0.4), 0.92 + 0.14 * (i // 6))), u=5, v=3)
    return b


def tram():
    b = Builder("Tram")
    for x in (-3.0, 3.0):
        b.rbox("T_caisse", (5.8, 2.25, 2.7), (x, 0, 1.75), bevel=0.3)
        b.box("K_VitreAuto", (5.1, 2.29, 1.1), (x, 0, 2.1))
        for i in range(4):
            b.box("T_caisse", (0.14, 2.32, 1.12), (x - 1.95 + i * 1.3, 0, 2.1))
        b.box("K_Fer", (4.6, 2.0, 0.4), (x, 0, 0.3))
        b.box("K_Blanc", (5.5, 2.3, 0.16), (x, 0, 1.2))
    b.box("K_Fer", (0.5, 1.9, 2.3), (0, 0, 1.7))
    for s in (1, -1):
        b.rbox("K_VitreAuto", (0.1, 1.8, 1.1), (s * 5.88, 0, 2.15), bevel=0.04)
        for y in (0.7, -0.7):
            b.sphere("N_Creme", 0.13, xf((s * 5.9, y, 1.05), (0.4, 1, 1)), u=6, v=4)
    b.tube("K_Fer", (-1.5, 0, 3.1), (-1.0, 0, 3.6), 0.03, 0.03, seg=4)
    b.tube("K_Fer", (-1.0, 0, 3.6), (-1.5, 0, 4.0), 0.03, 0.03, seg=4)
    b.box("K_Fer", (0.08, 1.2, 0.05), (-1.5, 0, 4.0))
    return b


def kombi():
    """Van de plage, deux tons, planche sur le toit."""
    b = Builder("Kombi")
    b.rbox("T_caisse", (4.2, 1.75, 0.75), (0, 0, 0.75), bevel=0.2)
    b.rbox("K_Blanc", (4.15, 1.7, 0.9), (0, 0, 1.45), bevel=0.28)
    b.box("K_VitreAuto", (3.3, 1.74, 0.46), (-0.1, 0, 1.45))
    for i in range(4):
        b.box("K_Blanc", (0.1, 1.78, 0.48), (-1.5 + i * 0.95, 0, 1.45))
    b.box("K_VitreAuto", (0.08, 1.3, 0.46), (2.05, 0, 1.45), rot=(0, -0.12, 0))
    b.cyl("K_Blanc", 0.24, 0.06, xf((2.11, 0, 0.9), rot=(0, H, 0)), seg=10)
    for x in (1.25, -1.25):
        for y in (0.78, -0.78):
            roue(b, x, y, 0.33, 0.2)
    for s in (1, -1):
        b.sphere("K_Phare", 0.15, xf((2.08, s * 0.58, 0.85), (0.4, 1, 1)), u=6, v=4)
    b.lathe("K_Turquoise", [(0, -1.3), (0.26, -0.7), (0.3, 0.2), (0.16, 1.0), (0, 1.3)], xf((-0.1, 0, 2.0), (0.14, 1, 1), (0, H, 0)), seg=8)
    return b


# ---- Tokyo --------------------------------------------------------------------------
def torii():
    """Portique rouge : montants le long de y, on passe dans l'axe x."""
    b = Builder("Torii")
    for s in (1, -1):
        b.tube("K_Laque", (0, s * 1.9, 0), (0, s * 1.7, 3.9), 0.2, 0.17, seg=8)
        b.cyl("K_Fer", 0.27, 0.35, xf((0, s * 1.9, 0.17)), seg=8)
    b.box("K_Laque", (0.22, 4.6, 0.26), (0, 0, 3.05))
    b.box("K_Laque", (0.3, 5.4, 0.3), (0, 0, 3.95))
    b.box("K_Fer", (0.42, 5.8, 0.16), (0, 0, 4.18))
    for s in (1, -1):
        b.box("K_Fer", (0.42, 0.6, 0.16), (0, s * 3.0, 4.27), rot=(s * 0.3, 0, 0))
    b.box("K_Laque", (0.18, 0.4, 0.62), (0, 0, 3.5))
    return b


def distributeur():
    b = Builder("Distributeur")
    b.rbox("T_caisse", (0.7, 0.9, 1.8), (0, 0, 0.92), bevel=0.05, smooth=False)
    b.box("N_Creme", (0.04, 0.74, 0.8), (0.35, 0, 1.3))
    for r in range(3):
        for c in range(4):
            b.cyl(("K_Rouge", "K_Vert", "K_Bleu", "K_Orange")[(r + c) % 4], 0.055, 0.17,
                  xf((0.38, -0.27 + c * 0.18, 1.04 + r * 0.25)), seg=6)
    b.box("K_Fer", (0.04, 0.6, 0.2), (0.35, 0, 0.45))
    b.box("N_Cyan", (0.04, 0.74, 0.1), (0.35, 0, 0.78))
    return b


def sumo():
    """Lutteur bien rond en position d'attaque."""
    b = Builder("Sumo")
    for s in (1, -1):
        b.tube("K_Peau", (0.05, s * 0.42, 0.05), (0, s * 0.25, 0.55), 0.15, 0.2, seg=7)
        b.tube("K_Peau", (0.05, s * 0.4, 0.95), (0.42, s * 0.42, 0.75), 0.13, 0.1, seg=6)
        b.sphere("K_Peau", 0.1, xf((0.46, s * 0.42, 0.75)), u=5, v=3)
    b.sphere("K_Peau", 0.46, xf((0, 0, 0.82), (0.95, 1.1, 0.95)), u=10, v=6)
    b.lathe("T_toile", [(0.42, 0.46), (0.49, 0.62), (0.46, 0.7)], seg=10)
    b.box("T_toile", (0.05, 0.3, 0.32), (0.44, 0, 0.46))
    b.sphere("K_Peau", 0.22, xf((0.12, 0, 1.4)), u=8, v=6)
    b.sphere("K_Fer", 0.225, xf((0.09, 0, 1.45)), half=True, u=8, v=6)
    b.sphere("K_Fer", 0.08, xf((0.08, 0, 1.7)), u=6, v=4)
    yeux(b, 0.31, 0.08, 1.42, 0.028)
    return b


def maneki():
    """Chat porte-bonheur de trois mètres et demi, patte levée."""
    b = Builder("Maneki")
    b.lathe("K_Blanc", [(1.15, 0), (1.3, 0.3), (1.25, 1.1), (0.95, 1.8), (0.6, 2.0), (0, 2.05)], seg=14)
    b.sphere("K_Blanc", 0.98, xf((0.1, 0, 2.65), (0.95, 1.1, 0.88)), u=14, v=9)
    for s in (1, -1):
        b.cone("K_Blanc", 0.32, 0.02, 0.6, xf((0.05, s * 0.62, 3.5), rot=(s * -0.3, 0, 0)), seg=6)
        b.cone("K_Rouge", 0.19, 0.02, 0.4, xf((0.16, s * 0.62, 3.46), rot=(s * -0.3, 0, 0)), seg=6)
        b.sphere("K_Oeil", 0.1, xf((0.98, s * 0.38, 2.78), (0.4, 1, 1.4)), u=6, v=4)
        for k in (-1, 0, 1):
            b.box("K_Fer", (0.03, 0.4, 0.03), (0.92, s * 0.72, 2.5 + k * 0.13), rot=(k * s * 0.2, 0, s * -0.5))
        b.sphere("K_Blanc", 0.36, xf((0.85, s * 0.6, 0.25), (1.2, 1, 0.8)), u=8, v=5)
    b.sphere("K_Rose", 0.08, xf((1.03, 0, 2.58)), u=6, v=4)
    b.lathe("K_Rouge", [(0.8, 1.86), (0.88, 1.95), (0.8, 2.06)], seg=14)
    b.sphere("K_Or", 0.2, xf((0.86, 0, 1.84)), u=8, v=5)
    b.tube("K_Blanc", (0.25, -1.0, 1.5), (0.5, -1.32, 2.9), 0.32, 0.3, seg=8)       # patte qui appelle
    b.sphere("K_Blanc", 0.36, xf((0.55, -1.33, 3.05)), u=8, v=6)
    b.sphere("K_Rose", 0.13, xf((0.88, -1.33, 3.05), (0.5, 1, 1)), u=6, v=4)
    b.cyl("K_Or", 0.5, 0.12, xf((1.1, 0.5, 1.1), rot=(0, H, 0)), seg=14)              # médaille : cœur rouge
    glyphes(b, "K_Rouge", DESSINS["Coeur"], 0.085, 1.17, 0.85, 0.5, 0.04, perp=True)
    return b


def yatai():
    """Échoppe de ramen à roulettes ; clients côté +x."""
    b = Builder("Yatai")
    b.rbox("K_Bois", (0.95, 2.0, 0.85), (0, 0, 0.62), bevel=0.03, smooth=False)
    b.box("K_Tronc", (0.35, 2.1, 0.06), (0.6, 0, 1.05))
    for x in (-0.42, 0.42):
        for y in (-0.95, 0.95):
            b.tube("K_Tronc", (x, y, 0.2), (x, y, 2.2), 0.035, 0.035, seg=4)
    b.box("T_toile", (1.5, 2.4, 0.5), (0, 0, 2.42), haut=(0.1, 1))
    for i in range(4):
        b.box("T_toile" if i % 2 else "K_Blanc", (0.03, 0.5, 0.36), (0.52, -0.78 + i * 0.52, 1.98))
    for y in (-0.85, 0.85):
        b.lathe("T_lum", [(0.09, 1.55), (0.17, 1.66), (0.17, 1.84), (0.09, 1.95)], xf((0.72, y, 0)), seg=8)
    for y in (-0.5, 0.05, 0.5):
        b.lathe("K_Ivoire", [(0.06, 1.08), (0.13, 1.18), (0, 1.16)], xf((0.58, y, 0)), seg=7)
    b.cyl("K_Chrome", 0.25, 0.3, xf((-0.1, 0.35, 1.18)), seg=9)
    b.ico("K_Neige", 0.16, (-0.1, 0.35, 1.55), sub=1)
    for y in (0.85, -0.85):
        roue(b, -0.2, y, 0.26, 0.1)
    return b


def kaiju():
    """Monstre géant très gentil, six mètres, un nœud papillon et un gratte-ciel de peluche."""
    b = Builder("Kaiju")
    m, v = "K_Kaiju", "K_Ivoire"
    for s in (1, -1):
        b.tube(m, (0.1, s * 1.0, 0.25), (0, s * 0.85, 1.6), 0.7, 0.75, seg=9)
        b.sphere(m, 0.75, xf((0.45, s * 1.05, 0.3), (1.25, 0.95, 0.5)), u=9, v=5)
        for k in (-1, 0, 1):
            b.cone(v, 0.12, 0.0, 0.35, xf((1.35, s * 1.05 + k * 0.32, 0.18), rot=(0, H, 0)), seg=5)
        b.tube(m, (0.6, s * 1.15, 3.3), (1.55, s * 1.0, 2.9), 0.32, 0.24, seg=7)
        b.sphere(m, 0.28, xf((1.65, s * 0.98, 2.9)), u=7, v=4)
    b.lathe(m, [(0.9, 0.6), (1.55, 1.2), (1.6, 2.2), (1.25, 3.3), (0.95, 4.0), (0, 4.2)], seg=14)
    b.sphere(v, 1.2, xf((0.62, 0, 2.0), (0.95, 0.95, 1.25)), u=12, v=8)
    b.sphere(m, 1.05, xf((0.35, 0, 4.7), (1.1, 1.05, 0.9)), u=13, v=8)
    b.rbox(m, (1.0, 1.25, 0.65), (1.25, 0, 4.45), bevel=0.26)
    for s in (1, -1):
        b.sphere("K_Blanc", 0.3, xf((0.95, s * 0.55, 5.25)), u=8, v=6)
        b.sphere("K_Oeil", 0.17, xf((1.17, s * 0.55, 5.28)), u=7, v=5)
        b.sphere("K_Oeil", 0.06, xf((1.76, s * 0.22, 4.62)), u=5, v=3)
        b.sphere("K_Rose", 0.17, xf((1.35, s * 0.66, 4.7), (0.8, 0.5, 0.8)), u=6, v=4)
        b.cone("K_Blanc", 0.09, 0.0, 0.2, xf((1.68, s * 0.3, 4.1), rot=(math.pi, 0, 0)), seg=4)
    b.box("K_Rouge", (0.1, 1.0, 0.07), (1.72, 0, 4.24))
    for i in range(9):  # crête
        t = i / 8
        x, z = -0.75 - 1.1 * t + (0.35 if i < 3 else 0), 5.5 - 4.6 * t
        b.cone("K_Orange", 0.3 - 0.1 * abs(t - 0.4), 0.0, 0.75 - 0.4 * t, xf((x, 0, z), (1, 0.4, 1), (0, -H * (0.55 + 0.4 * t), 0)), seg=5)
    b.tube(m, (-1.0, 0, 1.1), (-2.3, 0.4, 0.5), 0.75, 0.42, seg=9)
    b.tube(m, (-2.3, 0.4, 0.5), (-3.2, 1.2, 0.35), 0.42, 0.12, seg=8)
    for s in (1, -1):
        b.box("K_Rouge", (0.2, 0.6, 0.5), (1.2, s * 0.32, 3.75), rot=(0, 0, 0), haut=(1, 0.75))
    b.sphere("K_Blanc", 0.16, xf((1.32, 0, 3.75)), u=6, v=4)
    return b


def koinobori():
    """Mât de carpes volantes."""
    b = Builder("Koinobori")
    b.tube("K_Bois", (0, 0, 0), (0, 0, 7.5), 0.08, 0.05, seg=6)
    b.sphere("K_Or", 0.16, xf((0, 0, 7.6)), u=6, v=4)
    for i, (mat, l) in enumerate((("K_Bleute", 2.6), ("K_Rouge", 2.2), ("K_Turquoise", 1.7))):
        z = 6.9 - i * 1.05
        r = l * 0.13
        b.lathe(mat, [(r, 0), (r * 1.15, l * 0.3), (r * 0.8, l * 0.75), (r * 0.35, l * 0.86)],
                xf((0.1, 0, z), rot=(0, H + 0.12, 0)), seg=8)
        b.box(mat, (l * 0.18, 0.05, r * 2.6), (0.1 + l * 0.93, 0, z - l * 0.11), haut=(1.6, 1))
        b.cyl("K_Blanc", r * 1.06, 0.08, xf((0.14, 0, z), rot=(0, H, 0)), seg=8)
        for s in (1, -1):
            b.sphere("K_Blanc", r * 0.42, xf((0.1 + l * 0.14, s * r * 0.9, z + r * 0.25), (1, 0.4, 1)), u=6, v=4)
            b.sphere("K_Oeil", r * 0.22, xf((0.1 + l * 0.14, s * r * 1.07, z + r * 0.25), (1, 0.4, 1)), u=5, v=3)
    return b


def lanterne_pierre():
    b = Builder("Lanterne_Pierre")
    b.cyl("K_Pierre", 0.32, 0.14, xf((0, 0, 0.07)), seg=6)
    b.cyl("K_Pierre", 0.13, 0.75, xf((0, 0, 0.5)), seg=8)
    b.cyl("K_Pierre", 0.32, 0.12, xf((0, 0, 0.92)), seg=6)
    b.box("N_Creme", (0.3, 0.3, 0.32), (0, 0, 1.12))
    for x in (-0.17, 0.17):
        for y in (-0.17, 0.17):
            b.box("K_Pierre", (0.07, 0.07, 0.34), (x, y, 1.13))
    b.cone("K_Pierre", 0.5, 0.08, 0.28, xf((0, 0, 1.42)), seg=6)
    b.sphere("K_Pierre", 0.1, xf((0, 0, 1.6)), u=6, v=4)
    return b


def pont_rouge():
    b = Builder("Pont_Rouge")
    n = 9
    z = lambda t: 0.1 + 0.85 * math.sin(math.pi * t)  # noqa: E731
    for i in range(n):
        t = (i + 0.5) / n
        b.box("K_Laque", (6.4 / n * 1.05, 1.3, 0.14), ((t - 0.5) * 6.4, 0, z(t)), rot=(0, -0.41 * math.cos(math.pi * t), 0))
    for s in (1, -1):
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            b.tube("K_Laque", ((t0 - 0.5) * 6.4, s * 0.62, z(t0) + 0.6), ((t1 - 0.5) * 6.4, s * 0.62, z(t1) + 0.6), 0.05, 0.05, seg=5)
            if i % 2 == 0:
                t = (i + 0.5) / n
                b.box("K_Laque", (0.1, 0.1, 0.66), ((t - 0.5) * 6.4, s * 0.62, z(t) + 0.33))
                b.sphere("K_Or", 0.08, xf(((t - 0.5) * 6.4, s * 0.62, z(t) + 0.72)), u=5, v=3)
    return b


def carpe():
    b = Builder("Carpe")
    b.sphere("T_caisse", 0.13, xf((0, 0, 0.0), (2.0, 0.9, 0.6)), u=8, v=4)
    b.box("T_caisse", (0.2, 0.24, 0.03), (-0.33, 0, 0.02), rot=(0, 0, 0.3))
    b.sphere("K_Blanc", 0.07, xf((0.05, 0.02, 0.05), (1.4, 0.9, 0.5)), u=6, v=3)
    return b


# ---- Venise ---------------------------------------------------------------------------
def paline():
    """Pieu d'amarrage rayé en spirale (bandes alternées), planté dans le canal."""
    b = Builder("Paline")
    for i in range(9):
        b.cyl("T_toile" if i % 2 else "K_Blanc", 0.11, 0.34, xf((0, 0, i * 0.34 - 0.1), rot=(0.02 * i, 0, 0)), seg=8)
    b.sphere("K_Or", 0.14, xf((0, 0, 3.05)), u=7, v=5)
    return b


def chat_aile():
    """Un chat ailé très digne sur sa colonne."""
    b = Builder("Chat_Aile")
    m = "K_Or"
    b.lathe(m, [(0.3, 0), (0.34, 0.12), (0.28, 0.6), (0.17, 0.95), (0, 1.0)], seg=9)
    b.sphere(m, 0.26, xf((0.08, 0, 1.12)), u=9, v=6)
    for s in (1, -1):
        b.cone(m, 0.1, 0.0, 0.2, xf((0.05, s * 0.15, 1.4)), seg=4)
        b.sphere("K_Oeil", 0.035, xf((0.32, s * 0.09, 1.15)), u=5, v=3)
        for k in range(4):
            b.box(m, (0.16, 0.05, 0.75 - k * 0.12), (-0.12 - k * 0.12, s * (0.3 + k * 0.1), 0.85 - k * 0.03),
                  rot=(s * -0.5, -0.3 - k * 0.2, 0), haut=(0.6, 0.6))
    b.tube(m, (-0.25, 0, 0.1), (-0.5, 0.25, 0.5), 0.06, 0.05, seg=5)
    return b


def glacier():
    """Triporteur à glaces et son cornet géant."""
    b = Builder("Glacier")
    b.rbox("K_Blanc", (0.8, 1.3, 0.75), (0, 0, 0.65), bevel=0.08, smooth=False)
    b.box("T_toile", (0.82, 1.32, 0.14), (0, 0, 0.55))
    for y, m in ((-0.36, "K_Rose"), (0.0, "K_Ivoire"), (0.36, "K_Pomme")):
        b.sphere(m, 0.15, xf((0.05, y, 1.03)), u=7, v=5)
    for y in (0.55, -0.55):
        roue(b, 0.1, y, 0.28, 0.07)
    b.tube("K_Fer", (-0.2, 0, 1.0), (-0.2, 0, 2.2), 0.03, 0.03, seg=5)
    raye(b, ["T_toile", "K_Blanc"], [(1.05, 2.05), (0.6, 2.35), (0, 2.55)], xf((-0.2, 0, 0)), seg=12)
    b.cone("K_Tronc", 0.02, 0.2, 0.55, xf((0.35, 0.75, 1.2)), seg=8)
    b.sphere("K_Rose", 0.23, xf((0.35, 0.75, 1.58)), u=8, v=5)
    b.sphere("K_Turquoise", 0.18, xf((0.35, 0.75, 1.84)), u=8, v=5)
    return b


def mouette():
    b = Builder("Mouette")
    b.sphere("K_Blanc", 0.1, xf((0, 0, 0.2), (1.7, 1, 0.95)), u=7, v=4)
    b.sphere("K_Blanc", 0.065, xf((0.15, 0, 0.32)), u=6, v=4)
    b.cone("K_Orange", 0.02, 0.0, 0.08, xf((0.24, 0, 0.31), rot=(0, H, 0)), seg=4)
    b.box("K_Pigeon", (0.26, 0.17, 0.03), (-0.08, 0, 0.27), rot=(0, 0.12, 0), haut=(0.8, 0.7))
    yeux(b, 0.19, 0.045, 0.34, 0.012)
    for s in (1, -1):
        b.tube("K_Orange", (0, s * 0.04, 0), (0, s * 0.04, 0.12), 0.012, 0.012, seg=4)
    return b


def mouette_vol():
    b = Builder("Mouette_Vol")
    b.sphere("K_Blanc", 0.16, xf((0, 0, 0), (2.1, 0.9, 0.85)), u=8, v=5)
    b.sphere("K_Blanc", 0.12, xf((0.36, 0, 0.06)), u=7, v=5)
    b.cone("K_Orange", 0.04, 0.0, 0.16, xf((0.54, 0, 0.05), rot=(0, H, 0)), seg=4)
    b.box("K_Blanc", (0.26, 0.24, 0.04), (-0.4, 0, 0.02))
    for s in (1, -1):
        b.box("K_Blanc", (0.3, 0.62, 0.05), (0.03, s * 0.38, 0.12), rot=(s * 0.35, 0, 0))
        b.box("K_Pigeon", (0.24, 0.62, 0.05), (-0.04, s * 0.93, 0.18), rot=(s * -0.15, 0, s * -0.2))
    yeux(b, 0.43, 0.08, 0.1, 0.02)
    return b


# ---- Strasbourg --------------------------------------------------------------------------
def sapin():
    b = Builder("Sapin")
    b.cyl("K_Tronc", 0.16, 0.6, xf((0, 0, 0.3)), seg=7)
    for i in range(4):
        r = 1.35 - 0.3 * i
        b.cone("K_Sapin", r, r * 0.25, 1.25, xf((0, 0, 1.05 + i * 0.78)), seg=10)
        b.cone("K_Neige", r * 0.76, r * 0.27, 0.86, xf((0, 0, 1.31 + i * 0.78)), seg=10)
    rng = random.Random(6)
    for i in range(11):
        a, k = i * 2.4, i % 4
        r = (1.35 - 0.3 * k) * 0.93
        b.sphere(("K_Rouge", "N_Creme", "K_Bleu")[i % 3], 0.1, xf((r * math.cos(a), r * math.sin(a), 0.52 + k * 0.78 + rng.uniform(0, 0.1))), u=5, v=3)
    b.ico("N_Creme", 0.17, (0, 0, 4.1), sub=1)
    return b


def chalet():
    """Chalet de marché de Noël, comptoir côté +x, toit enneigé, guirlande."""
    b = Builder("Chalet")
    b.box("K_Bois", (1.9, 2.6, 0.95), (0, 0, 0.48))
    b.box("K_Interieur", (1.6, 2.5, 1.3), (-0.12, 0, 1.55))
    b.box("K_Bois", (0.1, 2.6, 1.4), (-0.93, 0, 1.6))
    for y in (-1.25, 1.25):
        b.box("K_Tronc", (1.9, 0.12, 1.4), (0, y, 1.6))
    b.box("K_Tronc", (0.5, 2.7, 0.08), (0.95, 0, 0.98))
    b.box("K_Tronc", (2.5, 3.1, 1.05), (0, 0, 2.78), haut=(0.06, 1))
    b.box("K_Neige", (2.3, 3.16, 0.98), (0, 0, 2.94), haut=(0.08, 1))
    for i in range(6):
        b.box("T_toile" if i % 2 else "K_Blanc", (0.05, 0.44, 0.3), (1.12, -1.1 + i * 0.44, 2.18))
        b.ico("T_lum", 0.07, (1.24, -1.25 + i * 0.5, 2.33 - 0.06 * (i % 2)), sub=1)
    for i, m in enumerate(("K_Rouge", "K_Vert", "K_Orange", "K_Rose")):
        b.sphere(m, 0.12, xf((0.92, -0.95 + i * 0.6, 1.12)), u=6, v=4)
    b.box("N_Creme", (0.04, 2.2, 0.5), (-0.86, 0, 1.8))
    return b


def bonhomme_neige():
    b = Builder("Bonhomme_Neige")
    b.sphere("K_Neige", 0.46, xf((0, 0, 0.4), (1, 1, 0.92)), u=10, v=6)
    b.sphere("K_Neige", 0.33, xf((0, 0, 1.0)), u=10, v=6)
    b.sphere("K_Neige", 0.23, xf((0, 0, 1.47)), u=9, v=6)
    b.lathe("T_toile", [(0.23, 1.24), (0.27, 1.3), (0.22, 1.37)], seg=9)
    b.box("T_toile", (0.06, 0.14, 0.4), (0.3, 0.14, 1.08))
    b.cone("K_Orange", 0.05, 0.0, 0.3, xf((0.35, 0, 1.46), rot=(0, H, 0)), seg=5)
    yeux(b, 0.2, 0.08, 1.54, 0.03)
    for z in (0.9, 1.05):
        b.sphere("K_Oeil", 0.035, xf((0.32, 0, z)), u=5, v=3)
    b.lathe("K_Fer", [(0, 1.62), (0.27, 1.62), (0.27, 1.65), (0.16, 1.66), (0.16, 1.92), (0, 1.93)], seg=9)
    for s in (1, -1):
        b.tube("K_Tronc", (0, s * 0.3, 1.05), (0.1, s * 0.75, 1.3), 0.025, 0.02, seg=4)
    return b


def traineau_corps(b, z=0.0):
    b.rbox("K_Rouge", (1.6, 1.0, 0.5), (0, 0, z + 0.55), bevel=0.14)
    b.rbox("K_Rouge", (0.28, 1.05, 0.95), (-0.75, 0, z + 0.9), rot=(0, -0.2, 0), bevel=0.1)
    b.rbox("K_Rouge", (0.24, 0.95, 0.5), (0.85, 0, z + 0.75), rot=(0, 0.35, 0), bevel=0.1)
    b.box("K_Or", (1.5, 1.04, 0.07), (0, 0, z + 0.78))
    for s in (1, -1):
        b.tube("K_Or", (-1.0, s * 0.42, z + 0.05), (0.9, s * 0.42, z + 0.05), 0.04, 0.04, seg=4)
        b.tube("K_Or", (0.9, s * 0.42, z + 0.05), (1.3, s * 0.42, z + 0.42), 0.04, 0.04, seg=4)
        for x in (-0.5, 0.5):
            b.tube("K_Or", (x, s * 0.42, z + 0.05), (x, s * 0.4, z + 0.35), 0.03, 0.03, seg=4)
    b.ico("K_Tronc", 0.5, (-0.45, 0, z + 1.2), (0.9, 1, 1.1), sub=1)


def traineau():
    b = Builder("Traineau")
    traineau_corps(b)
    return b


def renne_corps(b, x0, z=0.0, galop=False):
    m = "K_Tronc"
    b.sphere(m, 0.27, xf((x0, 0, z + 0.85), (1.6, 0.85, 0.9)), u=8, v=5)
    for x, d in ((0.3, 0.25), (-0.3, -0.25)):
        for s in (1, -1):
            b.tube(m, (x0 + x + (d if galop else 0), s * 0.13, z + (0.2 if galop else 0.02)), (x0 + x, s * 0.13, z + 0.7), 0.035, 0.055, seg=5)
    b.tube(m, (x0 + 0.35, 0, z + 0.95), (x0 + 0.55, 0, z + 1.3), 0.11, 0.09, seg=6)
    b.rbox(m, (0.34, 0.2, 0.2), (x0 + 0.68, 0, z + 1.36), bevel=0.07)
    b.sphere("K_Rouge", 0.06, xf((x0 + 0.87, 0, z + 1.36)), u=6, v=4)
    for s in (1, -1):
        b.sphere("K_Oeil", 0.024, xf((x0 + 0.74, s * 0.1, z + 1.42)), u=5, v=3)
        b.tube("K_Bois", (x0 + 0.58, s * 0.07, z + 1.44), (x0 + 0.48, s * 0.26, z + 1.8), 0.022, 0.018, seg=4)
        b.tube("K_Bois", (x0 + 0.53, s * 0.17, z + 1.62), (x0 + 0.66, s * 0.27, z + 1.78), 0.018, 0.014, seg=4)
    b.sphere("K_Blanc", 0.07, xf((x0 - 0.45, 0, z + 0.98)), u=5, v=3)


def renne():
    b = Builder("Renne")
    renne_corps(b, 0.0)
    b.box("K_Rouge", (0.4, 0.5, 0.05), (0, 0, 1.09))
    return b


def traineau_volant():
    """Le Père Noël traverse le ciel."""
    b = Builder("Traineau_Volant")
    traineau_corps(b)
    b.lathe("K_Rouge", [(0.24, 0.85), (0.28, 1.2), (0.12, 1.55), (0, 1.58)], xf((0.05, 0, 0)), seg=8)
    b.sphere("K_Peau", 0.19, xf((0.08, 0, 1.7)), u=8, v=5)
    b.sphere("K_Blanc", 0.17, xf((0.14, 0, 1.6), (0.9, 1, 0.9)), u=7, v=4)
    b.cone("K_Rouge", 0.2, 0.02, 0.4, xf((0.0, 0, 1.98), rot=(0, -0.3, 0)), seg=8)
    b.lathe("K_Blanc", [(0.21, 1.78), (0.22, 1.85), (0.19, 1.88)], xf((0.05, 0, 0)), seg=8)
    for i in range(3):
        renne_corps(b, 2.6 + i * 1.6, 0.1 + 0.12 * i, True)
    b.tube("K_Or", (0.9, 0, 0.8), (6.0, 0, 1.2), 0.02, 0.02, seg=4)
    return b


def cadeaux():
    b = Builder("Cadeaux")
    for x, y, z, t, m, r in ((0, 0, 0.25, 0.5, "K_Rouge", 0.2), (0.5, 0.25, 0.19, 0.38, "K_Vert", 0.7),
                             (0.1, -0.5, 0.17, 0.34, "K_Bleu", 0.4), (0.06, 0.02, 0.66, 0.32, "K_Violet", 0.9)):
        ruban = "K_Blanc" if m != "K_Vert" else "K_Rouge"
        b.rbox(m, (t, t, t), (x, y, z), rot=(0, 0, r), bevel=0.02, smooth=False)
        b.box(ruban, (t * 1.03, 0.07, t * 1.03), (x, y, z), rot=(0, 0, r))
        b.box(ruban, (0.07, t * 1.03, t * 1.03), (x, y, z), rot=(0, 0, r))
        for s in (1, -1):
            b.box(ruban, (0.14, 0.06, 0.09), (x + s * 0.08 * math.cos(r), y + s * 0.08 * math.sin(r), z + t / 2 + 0.05), rot=(0, s * 0.4, r))
    return b


def luge():
    b = Builder("Luge")
    for i in range(3):
        b.box("K_Bois", (1.1, 0.12, 0.04), (0, -0.16 + i * 0.16, 0.26))
    for s in (1, -1):
        b.tube("K_Rouge", (-0.6, s * 0.2, 0.03), (0.55, s * 0.2, 0.03), 0.025, 0.025, seg=4)
        b.tube("K_Rouge", (0.55, s * 0.2, 0.03), (0.75, s * 0.2, 0.3), 0.025, 0.025, seg=4)
        for x in (-0.4, 0.35):
            b.tube("K_Bois", (x, s * 0.2, 0.03), (x, s * 0.17, 0.25), 0.025, 0.025, seg=4)
    return b


def pingouin():
    b = Builder("Pingouin")
    b.lathe("K_Nuit", [(0, 0.02), (0.18, 0.05), (0.22, 0.3), (0.15, 0.6), (0, 0.68)], seg=9)
    b.sphere("K_Blanc", 0.17, xf((0.07, 0, 0.32), (0.95, 0.9, 1.5)), u=8, v=5)
    b.sphere("K_Nuit", 0.15, xf((0, 0, 0.72)), u=8, v=5)
    b.sphere("K_Blanc", 0.1, xf((0.07, 0, 0.71), (0.8, 1.1, 0.8)), u=7, v=4)
    b.cone("K_Orange", 0.035, 0.0, 0.12, xf((0.2, 0, 0.7), rot=(0, H, 0)), seg=4)
    yeux(b, 0.13, 0.06, 0.76, 0.018)
    for s in (1, -1):
        b.box("K_Nuit", (0.14, 0.04, 0.36), (0, s * 0.22, 0.4), rot=(s * 0.35, 0, 0))
        b.sphere("K_Orange", 0.07, xf((0.08, s * 0.09, 0.03), (1.4, 1, 0.4)), u=5, v=3)
    b.lathe("K_Rouge", [(0.16, 0.56), (0.19, 0.6), (0.15, 0.65)], seg=9)
    return b


def boule_noel():
    b = Builder("Boule_Noel")
    b.sphere("T_lum", 0.22, xf((0, 0, -0.2)), u=8, v=5)
    b.cyl("K_Chrome", 0.06, 0.08, xf((0, 0, 0.02)), seg=6)
    return b


def rosace():
    """Grande rosace de cathédrale, éclairée de l'intérieur."""
    b = Builder("Rosace")
    b.cyl("K_Pierre", 1.55, 0.16, xf((0, 0, 0), rot=(H, 0, 0)), seg=20)
    b.cyl("K_Interieur", 1.35, 0.2, xf((0, 0, 0), rot=(H, 0, 0)), seg=20)
    for i in range(12):
        a = i * math.pi / 6
        b.sphere("T_lum" if i % 2 else "N_Cyan", 0.27, xf((0.98 * math.cos(a), -0.1, 0.98 * math.sin(a)), (1, 0.25, 1)), u=6, v=4)
    b.sphere("N_Rose", 0.4, xf((0, -0.1, 0), (1, 0.3, 1)), u=8, v=4)
    return b


# ---- Marrakech ------------------------------------------------------------------------------
def dromadaire():
    b = Builder("Dromadaire")
    m = "K_Dromadaire"
    b.sphere(m, 0.52, xf((0, 0, 1.35), (1.55, 0.75, 0.85)), u=10, v=6)
    b.sphere(m, 0.36, xf((-0.05, 0, 1.75), (1.1, 0.8, 1)), u=8, v=5)
    for x in (0.5, -0.5):
        for s in (1, -1):
            b.tube(m, (x, s * 0.22, 0.05), (x, s * 0.2, 1.1), 0.065, 0.1, seg=6)
            b.sphere(m, 0.1, xf((x + 0.03, s * 0.22, 0.05), (1.2, 1, 0.6)), u=6, v=3)
    b.tube(m, (0.65, 0, 1.35), (1.1, 0, 1.3), 0.2, 0.16, seg=7)
    b.tube(m, (1.1, 0, 1.3), (1.4, 0, 2.05), 0.16, 0.11, seg=7)
    b.rbox(m, (0.5, 0.24, 0.24), (1.55, 0, 2.12), rot=(0, 0.2, 0), bevel=0.08)
    b.rbox("K_Ivoire", (0.16, 0.22, 0.18), (1.77, 0, 2.05), rot=(0, 0.2, 0), bevel=0.06)
    for s in (1, -1):
        b.sphere("K_Oeil", 0.035, xf((1.6, s * 0.12, 2.2)), u=5, v=3)
        b.box(m, (0.05, 0.1, 0.12), (1.36, s * 0.13, 2.26), rot=(s * -0.4, 0, 0))
        b.box("T_toile", (0.85, 0.05, 0.6), (-0.05, s * 0.4, 1.45), rot=(s * 0.12, 0, 0))
        for i in range(4):
            b.sphere("K_Rouge", 0.05, xf((-0.4 + i * 0.24, s * 0.45, 1.13)), u=5, v=3)
    b.rbox("T_toile", (0.95, 0.75, 0.12), (-0.05, 0, 1.95), bevel=0.04)
    b.tube(m, (-0.75, 0, 1.45), (-0.9, 0, 0.8), 0.03, 0.03, seg=4)
    return b


def tas_epices():
    """Trois cônes d'épices dans leurs paniers."""
    b = Builder("Tas_Epices")
    for x, y, m in ((-0.35, 0.18, "T_b1"), (0.35, 0.2, "T_b2"), (0.02, -0.32, "T_b3")):
        b.lathe("K_Bois", [(0.24, 0), (0.33, 0.24), (0.29, 0.25)], xf((x, y, 0)), seg=9)
        b.lathe(m, [(0.29, 0.22), (0.12, 0.52), (0, 0.64)], xf((x, y, 0)), seg=9)
    return b


def cobra():
    """Cobra dressé hors de son panier, regarde vers +x."""
    b = Builder("Cobra")
    b.lathe("K_Bois", [(0.22, 0), (0.32, 0.16), (0.24, 0.36), (0.2, 0.37), (0, 0.3)], seg=9)
    m = "K_Kaiju"
    b.tube(m, (0, 0, 0.3), (-0.08, 0, 0.62), 0.07, 0.065, seg=6)
    b.tube(m, (-0.08, 0, 0.62), (0.03, 0, 0.92), 0.065, 0.06, seg=6)
    b.sphere(m, 0.17, xf((0.02, 0, 0.98), (0.35, 1, 1.25)), u=8, v=5)
    b.sphere(m, 0.09, xf((0.1, 0, 1.16), (1.4, 0.9, 0.7)), u=7, v=4)
    yeux(b, 0.17, 0.05, 1.19, 0.02)
    b.box("K_Rouge", (0.12, 0.02, 0.01), (0.27, 0, 1.14))
    return b


def poteries():
    b = Builder("Poteries")
    for x, y, k, m in ((0, 0, 1.0, "K_Terre"), (0.42, 0.12, 0.75, "K_Turquoise"), (0.15, -0.38, 0.62, "K_Ivoire")):
        b.lathe(m, [(0.1 * k, 0), (0.24 * k, 0.28 * k), (0.2 * k, 0.5 * k), (0.08 * k, 0.62 * k), (0.13 * k, 0.7 * k), (0.07 * k, 0.7 * k)],
                xf((x, y, 0)), seg=9)
    return b


def etal_lampes():
    """Étal de lampes ajourées, allumées."""
    b = Builder("Etal_Lampes")
    b.box("T_toile", (0.8, 1.8, 0.75), (0, 0, 0.38))
    for y in (-0.85, 0.85):
        b.tube("K_Tronc", (0, y, 0), (0, y, 2.5), 0.04, 0.04, seg=5)
    b.tube("K_Tronc", (0, -0.95, 2.45), (0, 0.95, 2.45), 0.04, 0.04, seg=5)
    teintes = ("N_Rose", "N_Cyan", "N_Creme", "N_Vert", "N_Rouge")
    for i in range(5):
        y, z = -0.7 + i * 0.35, 1.95 - 0.25 * (i % 2)
        b.tube("K_Fer", (0, y, z + 0.15), (0, y, 2.45), 0.01, 0.01, seg=3)
        b.sphere(teintes[i], 0.14, xf((0, y, z), (1, 1, 1.25)), u=7, v=5)
        b.cone("K_Or", 0.09, 0.02, 0.1, xf((0, y, z + 0.2)), seg=6)
    for i in range(3):
        b.sphere(teintes[(i + 2) % 5], 0.15, xf((0.1, -0.55 + i * 0.55, 0.92)), u=7, v=5)
        b.cyl("K_Or", 0.09, 0.06, xf((0.1, -0.55 + i * 0.55, 0.77)), seg=6)
    return b


def tapis_volant():
    """Tapis ondulant, un voyageur en tailleur dessus."""
    b = Builder("Tapis_Volant")
    n = 8
    for i in range(n):
        x = -1.2 + 2.4 * (i + 0.5) / n
        z = 0.12 * math.sin(x * 2.8)
        a = -math.atan(0.12 * 2.8 * math.cos(x * 2.8))
        b.box("T_toile", (2.4 / n * 1.12, 1.5, 0.05), (x, 0, z), rot=(0, a, 0))
        b.box("T_b1", (2.4 / n * 1.12, 1.05, 0.05), (x, 0, z + 0.015), rot=(0, a, 0))
    for x in (-1.25, 1.25):
        for s in (1, -1):
            b.sphere("K_Or", 0.08, xf((x, s * 0.75, 0)), u=5, v=3)
    b.lathe("K_Blanc", [(0, 0.05), (0.42, 0.08), (0.36, 0.22), (0.2, 0.4), (0.17, 0.75), (0, 0.8)], seg=9)
    b.sphere("K_Peau", 0.2, xf((0.02, 0, 0.98)), u=8, v=6)
    yeux(b, 0.2, 0.075, 1.0, 0.028)
    b.sphere("K_Violet", 0.23, xf((-0.01, 0, 1.12), (1, 1, 0.7)), u=9, v=5)
    b.sphere("K_Rouge", 0.06, xf((0.2, 0, 1.18)), u=5, v=3)
    for s in (1, -1):
        b.tube("K_Blanc", (0, s * 0.18, 0.68), (0.4, s * 0.45, 0.62), 0.06, 0.05, seg=5)
    return b


# ---- Rio ---------------------------------------------------------------------------------------
def bronzeur():
    """Quelqu'un étendu sur sa serviette."""
    b = Builder("Bronzeur")
    b.box("T_toile", (2.0, 0.85, 0.03), (0, 0, 0.015))
    for x in (-0.8, 0.8):
        b.box("K_Blanc", (0.14, 0.86, 0.034), (x, 0, 0.016))
    b.rbox("T_peau", (0.55, 0.36, 0.18), (0.18, 0, 0.13), bevel=0.07)
    b.rbox("T_haut", (0.28, 0.37, 0.19), (-0.16, 0, 0.13), bevel=0.07)
    for s in (1, -1):
        b.tube("T_peau", (-0.25, s * 0.1, 0.11), (-0.85, s * 0.13, 0.08), 0.075, 0.055, seg=5)
        b.tube("T_peau", (0.38, s * 0.2, 0.12), (0.72, s * 0.3, 0.1), 0.05, 0.045, seg=5)
    b.sphere("T_peau", 0.19, xf((0.62, 0, 0.18)), u=8, v=5)
    b.box("K_Fer", (0.08, 0.3, 0.06), (0.66, 0, 0.35))
    return b


def planche_surf():
    """Planche plantée dans le sable."""
    b = Builder("Planche_Surf")
    b.lathe("T_toile", [(0, -0.2), (0.26, 0.3), (0.32, 1.0), (0.22, 1.75), (0, 2.15)], xf((0, 0, 0), (0.16, 1, 1), (0, 0.1, 0)), seg=8)
    b.box("K_Blanc", (0.11, 0.07, 1.9), (0.1, 0, 0.95), rot=(0, 0.1, 0))
    return b


def filet_volley():
    """Filet le long de x."""
    b = Builder("Filet_Volley")
    for x in (-2.8, 2.8):
        b.tube("K_Bois", (x, 0, 0), (x, 0, 2.3), 0.05, 0.05, seg=5)
    for z in (2.2, 1.45):
        b.box("K_Blanc", (5.6, 0.03, 0.07), (0, 0, z))
    for i in range(15):
        b.box("K_Blanc", (0.02, 0.02, 0.75), (-2.6 + i * 0.37, 0, 1.82))
    for z in (1.65, 1.85, 2.03):
        b.box("K_Blanc", (5.6, 0.02, 0.02), (0, 0, z))
    return b


def chateau_sable():
    b = Builder("Chateau_Sable")
    m = "K_Sable"
    b.box(m, (0.9, 0.9, 0.35), (0, 0, 0.17), haut=(0.92, 0.92))
    for x in (-0.42, 0.42):
        for y in (-0.42, 0.42):
            b.cyl(m, 0.17, 0.6, xf((x, y, 0.3)), seg=8)
            b.cone(m, 0.2, 0.0, 0.28, xf((x, y, 0.74)), seg=8)
    b.cyl(m, 0.24, 0.9, xf((0, 0, 0.45)), seg=8)
    b.cone(m, 0.28, 0.0, 0.36, xf((0, 0, 1.08)), seg=8)
    b.box("K_Rouge", (0.2, 0.02, 0.13), (0.1, 0, 1.4))
    b.tube("K_Bois", (0, 0, 1.2), (0, 0, 1.48), 0.012, 0.012, seg=4)
    b.lathe("K_Bleu", [(0.1, 0), (0.15, 0.24), (0.12, 0.24)], xf((0.8, -0.3, 0)), seg=8)
    return b


def flamant():
    """Bouée flamant rose géante."""
    b = Builder("Flamant")
    anneau(b, "K_Flamant", 0.72, 0.27, xf((0, 0, 0.12)), n=12)
    b.tube("K_Flamant", (0.72, 0, 0.2), (0.95, 0, 0.95), 0.17, 0.13, seg=7)
    b.tube("K_Flamant", (0.95, 0, 0.95), (0.78, 0, 1.4), 0.13, 0.12, seg=7)
    b.sphere("K_Flamant", 0.2, xf((0.86, 0, 1.52), (1.2, 0.9, 0.95)), u=8, v=5)
    b.cone("K_Blanc", 0.09, 0.05, 0.16, xf((1.12, 0, 1.46), rot=(0, H + 0.3, 0)), seg=6)
    b.cone("K_Fer", 0.055, 0.0, 0.15, xf((1.24, 0, 1.36), rot=(0, H + 0.8, 0)), seg=6)
    yeux(b, 0.95, 0.15, 1.57, 0.03)
    for s in (1, -1):
        b.rbox("K_Rose", (0.55, 0.12, 0.36), (-0.15, s * 0.86, 0.42), rot=(s * -0.35, 0, 0), bevel=0.05)
    return b


def toucan():
    b = Builder("Toucan")
    b.sphere("K_Fer", 0.15, xf((0, 0, 0.26), (1.3, 0.95, 1.2), (0, -0.5, 0)), u=8, v=5)
    b.sphere("K_Blanc", 0.1, xf((0.13, 0, 0.36)), u=7, v=4)
    b.sphere("K_Fer", 0.11, xf((0.08, 0, 0.47)), u=7, v=5)
    b.cone("K_Orange", 0.075, 0.02, 0.34, xf((0.32, 0, 0.45), rot=(0, H + 0.15, 0)), seg=6)
    b.sphere("K_Fer", 0.03, xf((0.49, 0, 0.42)), u=5, v=3)
    b.box("K_Fer", (0.3, 0.12, 0.04), (-0.25, 0, 0.14), rot=(0, -0.7, 0))
    yeux(b, 0.13, 0.085, 0.5, 0.022)
    for s in (1, -1):
        b.tube("K_Bleu", (0.02, s * 0.05, 0), (0.02, s * 0.05, 0.14), 0.014, 0.014, seg=4)
    return b


def char_carnaval():
    """Char de carnaval : paon géant, estrade à étages, danseuses."""
    b = Builder("Char_Carnaval")
    b.rbox("T_toile", (5.4, 2.6, 0.9), (0, 0, 0.6), bevel=0.15, smooth=False)
    for i in range(9):
        for s in (1, -1):
            b.sphere("N_Creme", 0.09, xf((-2.4 + i * 0.6, s * 1.33, 0.75)), u=5, v=3)
    b.rbox("T_b1", (3.6, 2.0, 0.7), (-0.5, 0, 1.35), bevel=0.12, smooth=False)
    b.rbox("T_b2", (2.0, 1.5, 0.7), (-0.9, 0, 2.0), bevel=0.12, smooth=False)
    for i in range(11):  # roue de plumes
        a = math.radians(-20 + i * 22)
        y, z = math.cos(a), math.sin(a)
        b.box(("T_b1", "T_b2")[i % 2], (0.08, 0.5, 2.1), (-1.6, 1.25 * y, 2.7 + 1.25 * z), rot=(-(H - a), 0, 0), haut=(1, 1.5))
        b.sphere("K_Turquoise", 0.24, xf((-1.52, 2.3 * y, 2.7 + 2.3 * z), (0.4, 1, 1)), u=7, v=4)
        b.sphere("K_Violet", 0.13, xf((-1.44, 2.3 * y, 2.7 + 2.3 * z), (0.4, 1, 1)), u=6, v=4)
    b.sphere("K_Bleu", 0.55, xf((-0.9, 0, 2.65), (1.2, 0.85, 0.9)), u=10, v=6)     # paon
    b.tube("K_Bleu", (-0.5, 0, 2.8), (-0.15, 0, 3.7), 0.26, 0.18, seg=7)
    b.sphere("K_Bleu", 0.27, xf((-0.08, 0, 3.85)), u=8, v=6)
    b.cone("K_Orange", 0.09, 0.0, 0.3, xf((0.27, 0, 3.82), rot=(0, H, 0)), seg=5)
    yeux(b, 0.1, 0.16, 3.93, 0.045)
    for k in (-1, 0, 1):
        b.tube("K_Bleu", (-0.1, 0, 4.05), (-0.15, k * 0.2, 4.45), 0.015, 0.015, seg=3)
        b.sphere("K_Turquoise", 0.07, xf((-0.15, k * 0.2, 4.5)), u=5, v=3)
    for x, y, m in ((1.5, 0.7, "K_Rose"), (1.5, -0.7, "K_Turquoise"), (2.3, 0.0, "K_Orange")):   # danseurs
        zb = 1.05
        for s in (1, -1):
            b.tube("K_Peau", (x, y + s * 0.09, zb), (x, y + s * 0.08, zb + 0.6), 0.055, 0.07, seg=5)
            b.tube("K_Peau", (x, y + s * 0.17, zb + 1.02), (x + 0.1, y + s * 0.42, zb + 1.5), 0.05, 0.045, seg=5)
        b.lathe(m, [(0.2, 0.52), (0.14, 0.75), (0.15, 1.05), (0, 1.12)], xf((x, y, zb)), seg=8)
        b.sphere("K_Peau", 0.2, xf((x, y, zb + 1.32)), u=8, v=5)
        for s in (1, -1):
            b.sphere("K_Oeil", 0.03, xf((x + 0.19, y + s * 0.075, zb + 1.34)), u=5, v=3)
        for i in range(5):
            a = (i - 2) * 0.45
            b.box(m, (0.05, 0.16, 0.6), (x - 0.08, y + 0.4 * math.sin(a), zb + 1.55 + 0.36 * math.cos(a)), rot=(-a, 0, 0), haut=(1, 1.7))
    for x in (1.8, -1.8):
        for y in (1.05, -1.05):
            roue(b, x, y, 0.3, 0.2)
    return b


def telepherique():
    """Cabine de téléphérique : le câble passe à z = 0, la cabine pend dessous."""
    b = Builder("Telepherique")
    b.box("K_Fer", (0.8, 0.12, 0.12), (0, 0, 0.05))
    b.tube("K_Fer", (0, 0, 0), (0, 0, -0.8), 0.05, 0.05, seg=5)
    b.rbox("T_caisse", (2.4, 1.5, 0.75), (0, 0, -2.0), bevel=0.2)
    b.rbox("K_VitreAuto", (2.3, 1.42, 0.7), (0, 0, -1.4), bevel=0.15)
    b.rbox("T_caisse", (2.35, 1.5, 0.22), (0, 0, -0.95), bevel=0.08)
    for x in (-1.0, 0.0, 1.0):
        b.box("T_caisse", (0.1, 1.46, 0.7), (x, 0, -1.4))
    return b


def cerf_volant():
    b = Builder("Cerf_Volant")
    b.box("T_toile", (0.9, 0.9, 0.05), (0, 0, 0), rot=(0, 0, math.pi / 4))
    b.box("K_Blanc", (1.2, 0.06, 0.06), (0, 0, 0.02))
    b.box("K_Blanc", (0.06, 1.2, 0.06), (0, 0, 0.02))
    for i in range(5):
        b.box("T_b1", (0.22, 0.16, 0.03), (-0.85 - i * 0.38, 0.12 * math.sin(i * 1.5), -0.04 * i), rot=(0, 0, 0.5 * (-1) ** i))
    return b


def statue_canard():
    """Le Canard rédempteur : statue de pierre, ailes ouvertes, sur son socle. Grise, jamais jaune."""
    b = Builder("Statue_Canard")
    m = "K_Pierre"
    b.box(m, (0.9, 0.9, 0.7), (0, 0, 0.35), haut=(0.85, 0.85))
    b.lathe(m, [(0.36, 0.7), (0.5, 1.0), (0.52, 1.5), (0.4, 2.1), (0.24, 2.5), (0, 2.55)], seg=11)
    b.sphere(m, 0.38, xf((0.04, 0, 2.8)), u=10, v=7)
    b.rbox(m, (0.46, 0.36, 0.12), (0.5, 0, 2.72), bevel=0.05)
    for s in (1, -1):
        for k in range(3):
            b.rbox(m, (0.16, 1.5 - 0.35 * k, 0.24), (0, s * (1.0 - 0.17 * k), 2.1 - 0.23 * k), bevel=0.06)
        b.sphere("K_Interieur", 0.05, xf((0.34, s * 0.16, 2.9)), u=5, v=3)
    return b


def morro():
    """Pain de sucre : gros rocher lisse coiffé de végétation, 17,6 m de haut pour un îlot de 24 m."""
    b = Builder("Morro")
    b.lathe("K_Roche", [(7.6, 0), (7.2, 3.0), (6.3, 7.0), (5.2, 11.0), (3.9, 14.5), (2.4, 17.0), (0, 17.6)], xf(scale=(1, 0.86, 1)), seg=13)
    rng = random.Random(12)
    for i in range(34):
        a, t = rng.uniform(-2.6, 1.2), rng.random()
        z = 1.0 + 12.0 * t * t
        r = 7.3 - 0.27 * z
        b.ico("K_Mousse" if i % 3 else "K_Sapin", rng.uniform(0.8, 1.5) * (1.1 - 0.4 * t), (r * math.cos(a), 0.86 * r * math.sin(a), z), (1, 1, 0.8), sub=1)
    for i in range(7):
        a = i * 0.9
        b.ico("K_Mousse", 0.8, (1.7 * math.cos(a), 1.5 * math.sin(a), 16.6), (1.2, 1.2, 0.6), sub=1)
    return b


def ballon_foot():
    b = Builder("Ballon_Foot")
    b.ico("T_toile", 0.14, (0, 0, 0.14), sub=2)
    b.sphere("K_Fer", 0.05, xf((0.07, -0.07, 0.24), (1, 1, 0.6)), u=5, v=3)
    b.sphere("K_Fer", 0.05, xf((0.11, -0.04, 0.09), (0.6, 1, 1)), u=5, v=3)
    return b


def voilier():
    b = Builder("Voilier")
    coque(b, "K_Blanc", 3.0, 1.1, 0.45, 0.15, 8)
    b.box("T_caisse", (2.5, 1.12, 0.1), (0, 0, 0.12))
    b.tube("K_Bois", (0.2, 0, 0.3), (0.2, 0, 3.6), 0.04, 0.03, seg=5)
    b.box("T_toile", (1.5, 0.04, 2.8), (-0.55, 0, 2.05), haut=(0.04, 1))
    b.box("K_Blanc", (0.9, 0.04, 2.2), (0.7, 0, 1.7), haut=(0.04, 1))
    return b


# ---- Londres --------------------------------------------------------------------------------------
def cabine_tel():
    b = Builder("Cabine_Tel")
    m = "K_Rouge"
    b.box(m, (0.95, 0.95, 0.22), (0, 0, 0.11))
    b.box("K_Glace", (0.78, 0.78, 1.8), (0, 0, 1.15))
    for x in (-0.42, 0.42):
        for y in (-0.42, 0.42):
            b.box(m, (0.12, 0.12, 2.0), (x, y, 1.15))
    for z in (0.35, 0.72, 1.09, 1.46, 1.83):
        b.box(m, (0.84, 0.84, 0.05), (0, 0, z))
    for d in (-0.13, 0.13):
        b.box(m, (0.84, 0.04, 1.8), (0, d, 1.15))
        b.box(m, (0.04, 0.84, 1.8), (d, 0, 1.15))
    b.box(m, (0.98, 0.98, 0.3), (0, 0, 2.2))
    b.box("N_Creme", (1.0, 0.7, 0.14), (0, 0, 2.22))
    b.box("N_Creme", (0.7, 1.0, 0.14), (0, 0, 2.22))
    b.sphere(m, 0.52, xf((0, 0, 2.33), (0.95, 0.95, 0.4)), half=True, u=10, v=6)
    return b


def boite_rouge():
    b = Builder("Boite_Rouge")
    b.lathe("K_Rouge", [(0.27, 0.12), (0.25, 0.16), (0.25, 1.25), (0.31, 1.29), (0.31, 1.38), (0.2, 1.48), (0, 1.52)], seg=12)
    b.cyl("K_Fer", 0.28, 0.14, xf((0, 0, 0.07)), seg=12)
    b.box("K_Interieur", (0.06, 0.24, 0.05), (0.24, 0, 1.15))
    b.box("K_Blanc", (0.04, 0.16, 0.2), (0.24, 0, 0.9))
    return b


def parapluie():
    """Tenu en main droite par un passant debout ; protège la tête."""
    b = Builder("Parapluie")
    b.tube("K_Fer", (0.12, -0.27, 0.72), (0.05, -0.12, 2.15), 0.015, 0.015, seg=4)
    raye(b, ["T_toile"], [(0.72, 1.86), (0.62, 1.99), (0.36, 2.13), (0, 2.2)], xf((0.05, -0.12, 0)), seg=8)
    raye(b, ["T_toile"], [(0, 2.16), (0.35, 2.09), (0.62, 1.95), (0.72, 1.86)], xf((0.05, -0.12, 0)), seg=8)
    b.cone("K_Fer", 0.02, 0.0, 0.12, xf((0.05, -0.12, 2.25)), seg=4)
    return b


def corgi():
    b = Builder("Corgi")
    m = "K_Renard"
    b.rbox(m, (0.62, 0.27, 0.26), (0, 0, 0.3), bevel=0.1)
    b.rbox("K_Blanc", (0.2, 0.25, 0.24), (0.27, 0, 0.27), bevel=0.08)
    b.sphere(m, 0.15, xf((0.4, 0, 0.5)), u=8, v=5)
    b.rbox("K_Blanc", (0.15, 0.1, 0.09), (0.54, 0, 0.45), bevel=0.03)
    b.sphere("K_Oeil", 0.025, xf((0.62, 0, 0.48)), u=5, v=3)
    yeux(b, 0.51, 0.07, 0.54, 0.02)
    for s in (1, -1):
        b.cone(m, 0.06, 0.0, 0.17, xf((0.36, s * 0.09, 0.68), rot=(s * -0.25, 0, 0)), seg=4)
    pattes(b, "K_Blanc", (0.2, -0.2), 0.09, 0.2, 0.035, 0.045)
    b.sphere("K_Blanc", 0.07, xf((-0.33, 0, 0.38)), u=6, v=4)
    return b


def renard():
    b = Builder("Renard")
    m = "K_Renard"
    b.rbox(m, (0.55, 0.2, 0.22), (0, 0, 0.42), bevel=0.08)
    b.sphere(m, 0.13, xf((0.36, 0, 0.6), (1, 1.05, 0.9)), u=8, v=5)
    b.cone("K_Blanc", 0.075, 0.01, 0.2, xf((0.52, 0, 0.56), rot=(0, H, 0)), seg=6)
    b.sphere("K_Oeil", 0.025, xf((0.62, 0, 0.57)), u=5, v=3)
    yeux(b, 0.45, 0.07, 0.65, 0.018)
    for s in (1, -1):
        b.cone(m, 0.06, 0.0, 0.17, xf((0.33, s * 0.085, 0.76)), seg=4)
    pattes(b, "K_Fer", (0.18, -0.18), 0.07, 0.34, 0.025, 0.035)
    b.tube(m, (-0.27, 0, 0.45), (-0.62, 0, 0.6), 0.07, 0.1, seg=7)
    b.sphere("K_Blanc", 0.1, xf((-0.7, 0, 0.64), (1.3, 1, 1)), u=7, v=4)
    return b


def theiere_geante():
    b = Builder("Theiere_Geante")
    b.lathe("T_toile", [(0.45, 0), (0.85, 0.35), (0.95, 0.8), (0.75, 1.25), (0.45, 1.45), (0, 1.5)], seg=14)
    b.lathe("T_b1", [(0.955, 0.66), (0.985, 0.8), (0.93, 0.95)], seg=14)
    b.lathe("T_b1", [(0.5, 1.42), (0.4, 1.58), (0, 1.66)], seg=12)
    b.sphere("T_b1", 0.13, xf((0, 0, 1.76)), u=8, v=5)
    b.tube("T_toile", (0.8, 0, 0.6), (1.45, 0, 1.35), 0.2, 0.11, seg=8)
    pts = [(-0.75, 1.2), (-1.3, 1.25), (-1.45, 0.85), (-1.2, 0.5), (-0.85, 0.45)]
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        b.tube("T_toile", (x0, 0, z0), (x1, 0, z1), 0.09, 0.09, seg=6)
    for i in range(6):
        a = i * math.pi / 3 + 0.4
        b.sphere("K_Rose", 0.13, xf((0.86 * math.cos(a), 0.86 * math.sin(a), 0.4), (0.7, 0.7, 0.7)), u=6, v=4)
    b.ico("K_Neige", 0.18, (1.6, 0, 1.65), sub=1)
    b.ico("K_Neige", 0.26, (1.75, 0.05, 2.05), sub=1)
    return b


def tasse_geante():
    b = Builder("Tasse_Geante")
    b.lathe("K_Blanc", [(0.3, 0), (0.62, 0.06), (0.62, 0.1), (0, 0.1)], seg=12)
    b.lathe("T_toile", [(0.22, 0.1), (0.42, 0.3), (0.47, 0.62), (0.42, 0.62)], seg=12)
    b.cyl("K_Tronc", 0.43, 0.03, xf((0, 0, 0.56)), seg=12)
    for (x0, z0), (x1, z1) in (((0.42, 0.5), (0.64, 0.5)), ((0.64, 0.5), (0.62, 0.28)), ((0.62, 0.28), (0.38, 0.24))):
        b.tube("T_toile", (x0, 0, z0), (x1, 0, z1), 0.045, 0.045, seg=5)
    return b


def guerite():
    b = Builder("Guerite")
    b.box("K_Bleute", (0.9, 1.0, 0.12), (0, 0, 0.06))
    b.box("K_Bleute", (0.1, 1.0, 2.1), (-0.4, 0, 1.15))
    for s in (1, -1):
        b.box("K_Bleute", (0.8, 0.1, 2.1), (0, s * 0.45, 1.15))
        b.box("K_Blanc", (0.06, 0.1, 2.1), (0.41, s * 0.45, 1.15))
    b.box("K_Interieur", (0.05, 0.8, 2.0), (-0.33, 0, 1.12))
    b.box("K_Bleute", (1.05, 1.15, 0.6), (0, 0, 2.5), haut=(1, 0.1))
    b.sphere("K_Or", 0.09, xf((0.3, 0, 2.84)), u=6, v=4)
    return b


def nounou():
    """Une nounou qui voyage à parapluie, son grand sac à la main."""
    b = Builder("Nounou_Volante")
    b.lathe("K_Nuit", [(0.05, 0.35), (0.33, 0.38), (0.2, 0.9), (0.17, 1.05), (0.07, 1.16), (0, 1.17)], seg=9)
    b.sphere("K_Peau", 0.2, xf((0.01, 0, 1.37)), u=8, v=6)
    yeux(b, 0.19, 0.075, 1.39, 0.03)
    b.lathe("K_Fer", [(0, 1.5), (0.26, 1.5), (0.26, 1.53), (0.15, 1.54), (0.14, 1.66), (0, 1.67)], seg=9)
    b.sphere("K_Rouge", 0.06, xf((0.1, 0.1, 1.62)), u=5, v=3)
    for s in (1, -1):
        b.tube("K_Fer", (0.02, s * 0.08, 0.1), (0, s * 0.08, 0.45), 0.045, 0.05, seg=5)
        b.box("K_Fer", (0.2, 0.08, 0.07), (0.06, s * 0.1, 0.08), rot=(0, 0.3, 0))
    b.tube("K_Nuit", (0, -0.18, 1.05), (0.1, -0.3, 1.75), 0.055, 0.045, seg=5)
    b.tube("K_Nuit", (0, 0.18, 1.05), (0.05, 0.36, 0.65), 0.055, 0.045, seg=5)
    b.rbox("K_Tronc", (0.42, 0.2, 0.32), (0.05, 0.4, 0.42), bevel=0.05)
    b.tube("K_Fer", (0.1, -0.3, 1.65), (0.1, -0.3, 2.75), 0.018, 0.018, seg=4)
    raye(b, ["T_toile", "K_Blanc"], [(0.85, 2.4), (0.72, 2.56), (0.4, 2.72), (0, 2.8)], xf((0.1, -0.3, 0)), seg=10)
    raye(b, ["T_toile", "K_Blanc"], [(0, 2.76), (0.4, 2.68), (0.72, 2.52), (0.85, 2.4)], xf((0.1, -0.3, 0)), seg=10)
    return b


# ---- Luna Park ---------------------------------------------------------------------------------------
def roue_tournante():
    """Grande roue (plan XZ, rayon 11), centrée sur son moyeu : l'app la fait tourner autour de y."""
    b = Builder("Roue_Tournante")
    n, r = 24, 11.0
    for y in (-0.7, 0.7):
        for i in range(n):
            a, c = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            b.tube("K_Blanc", (r * math.cos(a), y, r * math.sin(a)), (r * math.cos(c), y, r * math.sin(c)), 0.12, 0.12, seg=5)
            b.tube("K_Rose", (r * 0.62 * math.cos(a), y, r * 0.62 * math.sin(a)), (r * 0.62 * math.cos(c), y, r * 0.62 * math.sin(c)), 0.08, 0.08, seg=4)
            b.ico("N_Creme" if i % 2 else "N_Rose", 0.2, (r * math.cos(a), y * 1.25, r * math.sin(a)), sub=1)
        for i in range(12):
            a = 2 * math.pi * i / 12
            b.tube("K_Blanc", (0, y, 0), (r * math.cos(a), y, r * math.sin(a)), 0.07, 0.07, seg=4)
            for k in (0.3, 0.45, 0.8):
                b.ico("N_Cyan", 0.13, (r * k * math.cos(a), y * 1.15, r * k * math.sin(a)), sub=1)
    for i in range(12):
        a = 2 * math.pi * i / 12
        b.tube("K_Violet", (r * math.cos(a), -0.8, r * math.sin(a)), (r * math.cos(a), 0.8, r * math.sin(a)), 0.09, 0.09, seg=5)
    b.cyl("K_Violet", 0.9, 1.9, xf(rot=(H, 0, 0)), seg=14)
    b.cyl("N_Creme", 0.55, 2.0, xf(rot=(H, 0, 0)), seg=14)
    return b


def roue_pied():
    b = Builder("Roue_Pied")
    for y in (-1.35, 1.35):
        for x in (-4.6, 4.6):
            b.tube("K_Violet", (x, y * 1.5, 0), (0, y, 13.0), 0.3, 0.2, seg=7)
        b.box("K_Violet", (5.3, 0.16, 0.2), (0, y * 1.25, 5.6))
    b.cyl("K_Chrome", 0.28, 3.4, xf((0, 0, 13.0), rot=(H, 0, 0)), seg=10)
    b.rbox("K_Blanc", (6.5, 3.2, 0.5), (0, 0, 0.25), bevel=0.08, smooth=False)
    b.rbox("K_Rouge", (1.4, 1.2, 1.9), (3.9, -2.2, 1.0), bevel=0.08, smooth=False)
    b.box("N_Creme", (0.9, 0.06, 0.7), (3.9, -2.82, 1.35))
    return b


def nacelle():
    """Nacelle de grande roue, pendue à son pivot (z = 0)."""
    b = Builder("Nacelle")
    b.tube("K_Fer", (0, 0, 0), (0, 0, -0.55), 0.06, 0.06, seg=5)
    b.lathe("T_caisse", [(0, -0.45), (0.85, -0.62), (0.95, -0.78), (0, -0.78)], seg=10)
    for i in range(5):
        a = i * 2 * math.pi / 5 + 0.3
        b.tube("K_Blanc", (0.78 * math.cos(a), 0.78 * math.sin(a), -1.6), (0.78 * math.cos(a), 0.78 * math.sin(a), -0.75), 0.035, 0.035, seg=4)
    b.lathe("T_caisse", [(0.5, -2.35), (0.85, -2.05), (0.92, -1.55), (0.8, -1.55), (0, -1.75)], seg=10)
    b.lathe("K_Blanc", [(0.9, -1.88), (0.94, -1.78), (0.92, -1.68)], seg=10)
    for y, m in ((0.3, "K_Bleu"), (-0.3, "K_Rose")):
        b.lathe(m, [(0.18, -1.7), (0.16, -1.35), (0, -1.28)], xf((0, y, 0)), seg=7)
        b.sphere("K_Peau", 0.17, xf((0, y, -1.13)), u=7, v=5)
    return b


def carrousel_base():
    b = Builder("Carrousel_Base")
    b.cyl("K_Violet", 4.1, 0.3, xf((0, 0, 0.15)), seg=24)
    b.cyl("K_Blanc", 3.9, 0.34, xf((0, 0, 0.17)), seg=24)
    b.cyl("K_Rouge", 0.8, 3.6, xf((0, 0, 1.9)), seg=12)
    for i in range(6):
        a = i * math.pi / 3
        b.box("N_Creme", (0.3, 0.3, 2.0), (0.68 * math.cos(a), 0.68 * math.sin(a), 1.9), rot=(0, 0, a))
    return b


def cheval(b, mat, x, y, z, rot, k=1.0):
    """Cheval de bois simplifié, tangent au manège."""
    c, s = math.cos(rot), math.sin(rot)
    P = lambda a, o, h: (x + (a * c - o * s) * k, y + (a * s + o * c) * k, z + h * k)  # noqa: E731
    b.rbox(mat, (0.95 * k, 0.36 * k, 0.4 * k), P(0, 0, 0), rot=(0, 0, rot), bevel=0.14 * k)
    b.tube(mat, P(0.38, 0, 0.1), P(0.62, 0, 0.6), 0.16 * k, 0.12 * k, seg=6)
    b.rbox(mat, (0.44 * k, 0.2 * k, 0.22 * k), P(0.76, 0, 0.62), rot=(0, 0.35, rot), bevel=0.07 * k)
    b.box("K_Tronc", (0.1 * k, 0.08 * k, 0.5 * k), P(0.42, 0, 0.5), rot=(0, 0.4, rot))
    b.rbox("K_Rouge", (0.4 * k, 0.4 * k, 0.12 * k), P(-0.05, 0, 0.22), rot=(0, 0, rot), bevel=0.04 * k)
    for a, d in ((0.35, 0.25), (-0.35, -0.2)):
        for o in (0.12, -0.12):
            b.tube(mat, P(a, o, -0.1), P(a + d, o, -0.55), 0.06 * k, 0.045 * k, seg=5)
    b.tube("K_Tronc", P(-0.45, 0, 0.1), P(-0.7, 0, -0.3), 0.06 * k, 0.03 * k, seg=5)


def carrousel_tournant():
    """Partie mobile du manège : chapiteau rayé, barres et chevaux."""
    b = Builder("Carrousel_Tournant")
    raye(b, ["T_toile", "K_Blanc"], [(4.2, 3.75), (3.0, 4.5), (1.4, 5.2), (0, 6.0)], seg=20)
    b.lathe("T_b1", [(4.2, 3.35), (4.3, 3.55), (4.2, 3.78), (0, 3.78)], seg=20)
    b.sphere("N_Creme", 0.28, xf((0, 0, 6.15)), u=8, v=5)
    for i in range(20):
        a = i * math.pi / 10
        b.ico("N_Creme", 0.1, (4.28 * math.cos(a), 4.28 * math.sin(a), 3.56), sub=1)
    for i in range(8):
        a = i * math.pi / 4
        x, y = 3.0 * math.cos(a), 3.0 * math.sin(a)
        b.tube("K_Or", (x, y, 0.34), (x, y, 3.5), 0.045, 0.045, seg=5)
        cheval(b, ("K_Blanc", "T_b2", "K_Tronc", "T_b1")[i % 4], x, y, 1.25 + 0.35 * (i % 2), a + H)
    return b


def chapiteau():
    """Grand chapiteau de cirque (rayon 7,4), entrée côté +x."""
    b = Builder("Chapiteau")
    raye(b, ["T_toile", "K_Blanc"], [(7.3, 0), (7.3, 3.0)], seg=28)
    raye(b, ["T_toile", "K_Blanc"], [(7.6, 2.9), (5.0, 4.6), (2.6, 6.4), (0.9, 8.8), (0, 9.4)], seg=28)
    for i in range(28):
        a = (i + 0.5) * 2 * math.pi / 28
        b.box("K_Or", (0.06, 1.2, 0.36), (7.62 * math.cos(a), 7.62 * math.sin(a), 2.76), rot=(math.pi, 0, a), haut=(1, 0.25))
    b.tube("K_Bois", (0, 0, 9.2), (0, 0, 11.2), 0.07, 0.05, seg=5)
    b.box("K_Rouge", (1.2, 0.05, 0.6), (0.62, 0, 10.85), haut=(1, 1))
    b.box("K_Interieur", (0.3, 2.6, 2.7), (7.25, 0, 1.35))
    for s in (1, -1):
        b.box("K_Or", (0.35, 0.35, 3.3), (7.45, s * 1.5, 1.65))
        b.sphere("N_Creme", 0.26, xf((7.45, s * 1.5, 3.5)), u=7, v=5)
    b.rbox("K_Violet", (0.3, 3.6, 1.0), (7.6, 0, 3.8), bevel=0.08, smooth=False)
    glyphes(b, "N_Creme", DESSINS["Couronne"], 0.14, 7.78, 3.55, 0, 0.06, perp=True)
    for a in (-1.1, -0.5, 0.5, 1.1):
        b.tube("K_Bois", (7.3 * math.cos(a), 7.3 * math.sin(a), 2.9), (9.0 * math.cos(a), 9.0 * math.sin(a), 0), 0.03, 0.03, seg=4)
    return b


def auto_tampon():
    b = Builder("Auto_Tampon")
    b.lathe("K_Fer", [(0.62, 0.05), (0.7, 0.14), (0.7, 0.26), (0.62, 0.32), (0, 0.32)], xf(scale=(1.2, 0.95, 1)), seg=12)
    b.rbox("T_caisse", (1.3, 0.95, 0.42), (0, 0, 0.48), bevel=0.18)
    b.rbox("K_Interieur", (0.6, 0.7, 0.1), (-0.1, 0, 0.68), bevel=0.04)
    b.rbox("T_caisse", (0.18, 0.75, 0.45), (-0.5, 0, 0.8), bevel=0.07)
    b.tube("K_Fer", (0.3, 0, 0.6), (0.18, 0, 0.88), 0.025, 0.025, seg=4)
    b.cyl("K_Fer", 0.14, 0.03, xf((0.17, 0, 0.9), rot=(0, -0.5, 0)), seg=8)
    b.tube("K_Chrome", (-0.6, 0, 0.5), (-0.62, 0, 4.0), 0.02, 0.02, seg=4)
    for s in (1, -1):
        b.sphere("N_Creme", 0.08, xf((0.64, s * 0.28, 0.52)), u=6, v=4)
    return b


def wagonnet():
    """Wagonnet de montagnes russes, deux passagers les bras levés."""
    b = Builder("Wagonnet")
    b.rbox("T_caisse", (1.9, 1.15, 0.6), (0, 0, 0.5), bevel=0.2)
    b.rbox("K_Blanc", (1.92, 1.0, 0.12), (0, 0, 0.42), bevel=0.04)
    for x in (0.35, -0.45):
        b.rbox("K_Interieur", (0.16, 0.95, 0.55), (x - 0.3, 0, 0.95), bevel=0.05)
        for y, m in ((0.25, "K_Rouge"), (-0.25, "K_Turquoise")):
            b.lathe(m, [(0.17, 0.7), (0.15, 1.1), (0, 1.18)], xf((x, y, 0)), seg=7)
            b.sphere("K_Peau", 0.17, xf((x, y, 1.33)), u=7, v=5)
            for s in (1, -1):
                b.tube("K_Peau", (x, y + s * 0.14, 1.08), (x + 0.05, y + s * 0.2, 1.65), 0.04, 0.035, seg=4)
    b.sphere("N_Creme", 0.12, xf((0.93, 0, 0.55)), u=6, v=4)
    return b


def stand_foire():
    """Stand de tir et peluches : comptoir côté +x, toit rayé, ampoules."""
    b = Builder("Stand_Foire")
    b.box("T_b1", (2.2, 2.9, 0.85), (0, 0, 0.43))
    b.box("K_Blanc", (2.35, 3.05, 0.1), (0, 0, 0.9))
    b.box("T_b2", (0.1, 2.9, 1.7), (-1.05, 0, 1.8))
    for x in (-1.0, 1.05):
        for y in (-1.4, 1.4):
            b.tube("K_Blanc", (x, y, 0.9), (x, y, 2.6), 0.05, 0.05, seg=5)
    for i in range(6):
        b.box("T_toile" if i % 2 else "K_Blanc", (2.7, 0.53, 0.1), (0, -1.33 + i * 0.53, 2.75), rot=(0, 0.16, 0))
        b.box("T_toile" if i % 2 else "K_Blanc", (0.06, 0.53, 0.32), (1.33, -1.33 + i * 0.53, 2.4))
    for i in range(7):
        b.ico("T_lum", 0.09, (1.42, -1.44 + i * 0.48, 2.58), sub=1)
    for i, m in enumerate(("K_Rose", "K_Turquoise", "K_Violet", "K_Orange")):  # peluches à gagner
        y = -1.0 + i * 0.66
        b.sphere(m, 0.17, xf((-0.85, y, 1.9)), u=7, v=5)
        b.sphere(m, 0.13, xf((-0.8, y, 2.15)), u=7, v=5)
        for s in (1, -1):
            b.sphere(m, 0.05, xf((-0.8, y + s * 0.09, 2.27)), u=5, v=3)
        b.sphere(m, 0.14, xf((0.85, y, 1.07)), u=6, v=4)
    b.box("K_Nuit", (0.12, 1.7, 0.55), (1.2, 0, 3.15))
    glyphes(b, "T_lum", DESSINS["Fleche"], 0.07, 1.28, 2.97, 0.45, 0.04, perp=True)
    glyphes(b, "T_lum", DESSINS["Coeur"], 0.07, 1.28, 2.95, -0.35, 0.04, perp=True)
    return b


def barbe_a_papa():
    """Kiosque en forme de barbe à papa géante."""
    b = Builder("Barbe_A_Papa")
    b.cyl("T_toile", 0.62, 0.95, xf((0, 0, 0.48)), seg=12)
    b.cyl("K_Blanc", 0.72, 0.08, xf((0, 0, 0.98)), seg=12)
    b.cyl("K_Chrome", 0.35, 0.16, xf((0.1, 0, 1.08)), seg=10)
    b.tube("K_Blanc", (-0.35, 0, 0.9), (-0.35, 0, 2.3), 0.06, 0.06, seg=6)
    for x, y, z, r in ((0, 0, 0, 0.62), (0.35, 0.2, -0.12, 0.42), (-0.35, -0.2, 0.05, 0.45), (0.05, -0.38, 0.2, 0.4), (-0.02, 0.1, 0.45, 0.42)):
        b.ico("K_Rose", r, (x - 0.35, y, 2.75 + z), sub=2)
    for i in range(3):
        a = 0.5 + i * 1.0
        b.tube("K_Blanc", (0.55 * math.cos(a), 0.55 * math.sin(a), 1.0), (0.55 * math.cos(a), 0.55 * math.sin(a), 1.35), 0.015, 0.015, seg=4)
        b.ico(("K_Rose", "K_Turquoise", "K_Violet")[i], 0.17, (0.55 * math.cos(a), 0.55 * math.sin(a), 1.45), sub=1)
    return b


def peche_canards():
    """Pêche aux canards : bassin rond et petits canards roses, bleus, verts, blancs. Aucun jaune."""
    b = Builder("Peche_Canards")
    b.lathe("T_toile", [(1.25, 0), (1.3, 0.55), (1.12, 0.56)], seg=16)
    b.cyl("K_Eau", 1.18, 0.06, xf((0, 0, 0.47)), seg=16)
    for i in range(7):
        a = i * 0.9
        m = ("K_Rose", "K_Bleu", "K_Pomme", "K_Blanc", "K_Violet")[i % 5]
        x, y = 0.86 * math.cos(a), 0.86 * math.sin(a)
        b.sphere(m, 0.12, xf((x, y, 0.55), (1.3, 1, 0.8), (0, 0, a + H)), u=7, v=4)
        b.sphere(m, 0.075, xf((x - 0.09 * math.sin(a), y + 0.09 * math.cos(a), 0.68)), u=6, v=4)
        b.tube("K_Fer", (x, y, 0.68), (x, y, 0.86), 0.01, 0.01, seg=3)
    b.tube("K_Blanc", (0, 0, 0.4), (0, 0, 2.7), 0.07, 0.06, seg=6)
    raye(b, ["T_toile", "K_Blanc"], [(1.7, 2.5), (1.0, 2.95), (0, 3.3)], seg=16)
    for i in range(8):
        a = i * math.pi / 4
        b.ico("N_Creme", 0.08, (1.68 * math.cos(a), 1.68 * math.sin(a), 2.42), sub=1)
    return b


def canon():
    """Canon d'homme-canon : deux bottes dépassent de la gueule."""
    b = Builder("Canon")
    b.lathe("K_Rouge", [(0.3, -0.15), (0.52, 0.05), (0.5, 0.9), (0.42, 2.0), (0.5, 2.05), (0.5, 2.2), (0.34, 2.2)],
            xf((-0.6, 0, 0.75), rot=(0, 0.95, 0)), seg=12)
    for d in (0.55, 1.45):
        b.lathe("K_Or", [(0.52, 0), (0.55, 0.06), (0.5, 0.12)], xf((-0.6 + d * 0.813, 0, 0.75 + d * 0.582), rot=(0, 0.95, 0)), seg=12)
    for s in (1, -1):
        b.cyl("K_Tronc", 0.52, 0.12, xf((-0.15, s * 0.6, 0.52), rot=(H, 0, 0)), seg=12)
        b.cyl("K_Or", 0.2, 0.16, xf((-0.15, s * 0.6, 0.52), rot=(H, 0, 0)), seg=8)
        b.tube("K_Bleu", (1.05, s * 0.13, 1.95), (1.5, s * 0.16, 2.3), 0.1, 0.09, seg=6)
        b.rbox("K_Fer", (0.16, 0.15, 0.34), (1.6, s * 0.16, 2.44), rot=(0, 0.3, 0), bevel=0.05)
    return b


def lapin_geant():
    """Peluche géante, premier prix de la loterie."""
    b = Builder("Lapin_Geant")
    b.lathe("T_toile", [(0.9, 0), (1.15, 0.4), (1.05, 1.3), (0.6, 1.9), (0, 2.0)], seg=12)
    b.sphere("K_Blanc", 0.75, xf((0.5, 0, 0.95), (0.85, 1, 1.05)), u=10, v=6)
    b.sphere("T_toile", 0.85, xf((0.1, 0, 2.5), (0.95, 1.05, 0.95)), u=12, v=8)
    for s in (1, -1):
        b.rbox("T_toile", (0.24, 0.42, 1.5), (0, s * 0.4, 3.85), rot=(s * -0.15, 0, 0), bevel=0.11)
        b.rbox("K_Blanc", (0.1, 0.22, 1.1), (0.12, s * 0.4, 3.82), rot=(s * -0.15, 0, 0), bevel=0.04)
        b.sphere("K_Oeil", 0.1, xf((0.85, s * 0.32, 2.65)), u=6, v=4)
        b.sphere("T_toile", 0.42, xf((0.95, s * 0.75, 0.3), (1.25, 0.9, 0.75)), u=8, v=5)
        b.tube("T_toile", (0.2, s * 0.85, 1.55), (0.85, s * 1.05, 1.0), 0.26, 0.22, seg=7)
        b.box("K_Rouge", (0.12, 0.36, 0.3), (0.78, s * 0.2, 1.8), haut=(1, 0.6))
    b.sphere("K_Rose", 0.12, xf((0.93, 0, 2.45)), u=6, v=4)
    b.box("K_Blanc", (0.1, 0.24, 0.2), (0.88, 0, 2.2))
    return b


def montgolfiere():
    b = Builder("Montgolfiere")
    raye(b, ["T_toile", "K_Blanc", "T_b1", "K_Blanc"], [(0.5, 1.4), (1.5, 2.6), (2.1, 4.0), (1.95, 5.2), (1.2, 6.2), (0, 6.6)], seg=16)
    b.rbox("K_Bois", (0.85, 0.85, 0.65), (0, 0, 0.2), bevel=0.06, smooth=False)
    b.box("K_Tronc", (0.95, 0.95, 0.1), (0, 0, 0.52))
    for x in (-0.36, 0.36):
        for y in (-0.36, 0.36):
            b.tube("K_Fer", (x, y, 0.5), (x * 1.1, y * 1.1, 1.5), 0.015, 0.015, seg=3)
    for y, m in ((0.18, "K_Rouge"), (-0.18, "K_Bleu")):
        b.lathe(m, [(0.14, 0.4), (0.13, 0.72), (0, 0.78)], xf((0, y, 0)), seg=6)
        b.sphere("K_Peau", 0.15, xf((0, y, 0.92)), u=6, v=4)
    b.ico("N_Rouge", 0.13, (0, 0, 1.35), (1, 1, 1.5), sub=1)
    return b


def dirigeable():
    """Dirigeable publicitaire : カモ (« canard ») en néon sur ses flancs."""
    b = Builder("Dirigeable")
    b.lathe("T_toile", [(0, -3.2), (0.7, -2.7), (1.15, -1.2), (1.2, 0.6), (0.85, 2.3), (0.3, 3.1), (0, 3.2)], xf(rot=(0, H, 0)), seg=14)
    b.rbox("K_Blanc", (1.6, 0.6, 0.45), (0.2, 0, -1.35), bevel=0.12)
    b.box("K_VitreAuto", (1.3, 0.64, 0.18), (0.25, 0, -1.3))
    for rot, y, z in ((0, 0, 0.95), (H, 0.95, 0), (-H, -0.95, 0)):
        b.box("K_Rouge", (0.9, 0.08, 0.9), (-2.7, y, z), rot=(rot, 0, 0), haut=(0.6, 1))
    for s in (1, -1):
        for i, g in enumerate(("KA", "MO")):
            lignes = KATAKANA[g] if s < 0 else [x[::-1] for x in KATAKANA[g]]
            glyphes(b, "N_Rose", lignes, 0.15, (-0.65 + i * 1.3) * -s, -0.55, s * 1.2, 0.08)
    return b


# ---- coiffes (à la hauteur de tête d'un personnage debout) ---------------------------------------------
def coiffe(nom):
    b = Builder("Coiffe_" + nom)
    z = TETE + 0.13
    if nom == "Kasa":  # chapeau de paille conique
        b.lathe("K_Palme", [(0.42, z - 0.06), (0.2, z + 0.12), (0, z + 0.26), ], seg=10)
        b.lathe("K_Palme", [(0, z + 0.2), (0.42, z - 0.06)], seg=10)
    elif nom == "Tricorne":
        b.lathe("K_Fer", [(0, z), (0.18, z), (0.17, z + 0.16), (0, z + 0.2)], seg=9)
        for i in range(3):
            a = i * 2 * math.pi / 3 + math.pi / 3
            b.box("K_Fer", (0.04, 0.5, 0.15), (0.2 * math.cos(a), 0.2 * math.sin(a), z + 0.1), rot=(0, 0.25, a))
        b.sphere("T_chapeau", 0.08, xf((0.02, 0.2, z + 0.24), (0.7, 0.7, 1.6)), u=6, v=4)
    elif nom == "Masque":  # loup vénitien et plumes
        b.sphere("T_cheveux", 0.228, xf((-0.005, 0, TETE + 0.005), rot=(0, -0.38, 0)), half=True, u=10, v=6)
        b.box("T_chapeau", (0.06, 0.36, 0.14), (0.2, 0, TETE + 0.03))
        for s in (1, -1):
            b.sphere("K_Blanc", 0.045, xf((0.235, s * 0.08, TETE + 0.03), (0.3, 1, 0.8)), u=6, v=4)
            b.box("T_chapeau", (0.04, 0.12, 0.42), (0.1, s * 0.16, z + 0.2), rot=(s * -0.35, -0.2, 0), haut=(1, 0.3))
        b.box("K_Or", (0.04, 0.1, 0.5), (0.1, 0, z + 0.26), rot=(0, -0.2, 0), haut=(1, 0.3))
    elif nom == "Peste":  # médecin de la peste : long bec d'ivoire et chapeau plat
        b.sphere("K_Ivoire", 0.215, xf((0.03, 0, TETE), (1, 1, 1)), u=8, v=6)
        b.cone("K_Ivoire", 0.1, 0.015, 0.5, xf((0.42, 0, TETE - 0.1), rot=(0, H + 0.4, 0)), seg=7)
        for s in (1, -1):
            b.cyl("K_Fer", 0.055, 0.05, xf((0.21, s * 0.09, TETE + 0.06), rot=(0, H, 0)), seg=8)
        b.lathe("K_Fer", [(0, z), (0.38, z), (0.38, z + 0.03), (0.19, z + 0.04), (0.17, z + 0.22), (0, z + 0.23)], seg=11)
    elif nom == "Canotier":
        b.lathe("K_Toile", [(0, z), (0.31, z), (0.31, z + 0.03), (0.18, z + 0.035), (0.18, z + 0.16), (0, z + 0.165)], seg=11)
        b.lathe("K_Rouge", [(0.183, z + 0.04), (0.185, z + 0.1)], seg=11)
    elif nom == "Noel":
        b.lathe("K_Blanc", [(0.21, z - 0.05), (0.25, z), (0.21, z + 0.06)], seg=9)
        b.tube("T_chapeau", (0, 0, z + 0.02), (-0.1, 0, z + 0.26), 0.2, 0.11, seg=8)
        b.tube("T_chapeau", (-0.1, 0, z + 0.26), (-0.26, 0.04, z + 0.3), 0.11, 0.03, seg=7)
        b.sphere("K_Blanc", 0.065, xf((-0.31, 0.05, z + 0.27)), u=6, v=4)
    elif nom == "Bonnet":
        b.sphere("T_chapeau", 0.235, xf((-0.005, 0, TETE + 0.02)), half=True, u=10, v=6)
        b.lathe("K_Blanc", [(0.235, TETE + 0.0), (0.255, TETE + 0.05), (0.235, TETE + 0.1)], seg=10)
        b.sphere("K_Blanc", 0.075, xf((-0.01, 0, TETE + 0.3)), u=6, v=4)
    elif nom == "Fez":
        b.lathe("K_Rouge", [(0.17, z), (0.13, z + 0.22), (0, z + 0.225)], seg=9)
        b.tube("K_Fer", (0, 0, z + 0.22), (-0.15, 0.05, z + 0.12), 0.012, 0.012, seg=3)
    elif nom == "Turban":
        b.lathe("T_chapeau", [(0.2, z - 0.05), (0.27, z + 0.03), (0.24, z + 0.13), (0.12, z + 0.2), (0, z + 0.22)], seg=9)
        b.sphere("K_Turquoise", 0.045, xf((0.25, 0, z + 0.06)), u=5, v=3)
    elif nom == "Plumes":  # coiffe de carnaval
        b.lathe("K_Or", [(0.2, z - 0.03), (0.23, z + 0.05), (0.2, z + 0.1)], seg=9)
        for i in range(7):
            a = (i - 3) * 0.38
            b.box("T_chapeau" if i % 2 else "K_Turquoise", (0.05, 0.17, 0.62), (-0.06, 0.45 * math.sin(a), z + 0.02 + 0.42 * math.cos(a)),
                  rot=(-a, 0, 0), haut=(1, 1.6))
        b.sphere("K_Rose", 0.05, xf((0.23, 0, z + 0.04)), u=5, v=3)
    elif nom == "Garde":  # bonnet à poil
        b.lathe("K_Fer", [(0.21, TETE + 0.06), (0.25, z + 0.12), (0.23, z + 0.34), (0.12, z + 0.44), (0, z + 0.45)], seg=9)
        b.box("K_Or", (0.03, 0.3, 0.025), (0.17, 0, TETE - 0.13))
    elif nom == "Melon":
        b.lathe("K_Fer", [(0, z), (0.28, z + 0.02), (0.28, z + 0.05), (0.18, z + 0.04), (0.17, z + 0.16), (0.09, z + 0.24), (0, z + 0.25)], seg=10)
    elif nom == "Clown":
        for s in (1, -1):
            b.ico("T_chapeau", 0.16, (-0.03, s * 0.2, TETE + 0.08), sub=1)
        b.ico("T_chapeau", 0.13, (-0.16, 0, TETE + 0.1), sub=1)
        b.cone("K_Blanc", 0.12, 0.01, 0.3, xf((0, 0.02, z + 0.2), rot=(0.1, 0, 0)), seg=8)
        b.sphere("K_Rouge", 0.05, xf((0, 0.04, z + 0.36)), u=5, v=3)
        b.sphere("K_Rouge", 0.06, xf((0.24, 0, TETE - 0.02)), u=6, v=4)
    return b


ASSETS_VOYAGE = [
    ampoule, lanterne_papier, fanion, linge, etoile,
    lambda: enseigne("Enseigne_Kamo", ["KA", "MO"]), lambda: enseigne("Enseigne_Ramen", ["RA", "-", "ME", "N"]),
    lambda: enseigne("Enseigne_Sushi", ["SU", "SHI"]), lambda: enseigne("Enseigne_Bar", ["BA", "-"]), enseigne_canard,
    lambda: enseigne_perp("Enseigne_Pub", CHOPE), lambda: enseigne_perp("Enseigne_Cafe", TASSE),
    climatiseur, couronne_noel, bretzel, lambda: arc("Arc_Venise", "venise"), lambda: arc("Arc_Maure", "maure"),
    moucharabieh, applique, cadre_ampoules,
    panneau_toit, antenne, parabole, tapis, theiere_set, pots_cheminee, caisse_eau, cigogne, igloo,
    kei, scooter, gondole, barque, vaporetto, bus_etage, taxi_noir, ane, charrette, tram, kombi,
    torii, distributeur, sumo, maneki, yatai, kaiju, koinobori, lanterne_pierre, pont_rouge, carpe, dirigeable,
    paline, chat_aile, glacier, mouette, mouette_vol,
    sapin, chalet, bonhomme_neige, traineau, renne, traineau_volant, cadeaux, luge, pingouin, boule_noel, rosace,
    dromadaire, tas_epices, cobra, poteries, etal_lampes, tapis_volant,
    bronzeur, planche_surf, filet_volley, chateau_sable, flamant, toucan, char_carnaval, telepherique, cerf_volant,
    statue_canard, morro, ballon_foot, voilier,
    cabine_tel, boite_rouge, parapluie, corgi, renard, theiere_geante, tasse_geante, guerite, nounou,
    roue_tournante, roue_pied, nacelle, carrousel_base, carrousel_tournant, chapiteau, auto_tampon, wagonnet,
    stand_foire, barbe_a_papa, peche_canards, canon, lapin_geant, montgolfiere,
    *[(lambda n=n: coiffe(n)) for n in ("Kasa", "Tricorne", "Masque", "Peste", "Canotier", "Noel", "Bonnet", "Fez", "Turban",
                                       "Plumes", "Garde", "Melon", "Clown")],
]
