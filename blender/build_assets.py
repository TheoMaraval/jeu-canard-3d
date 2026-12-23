"""Construit le canard et les leurres jaunes, puis exporte assets/props.glb.

Lancement :
    blender --background --python blender/build_assets.py
ou coller dans Blender (MCP execute_blender_code), Blender lancé depuis la racine du projet.

Règle de camouflage : la masse JAUNE de chaque asset tient dans un cube de
GABARIT mètres de côté et utilise le même matériau MAT_Jaune. Le script le
vérifie et échoue sinon.
"""
import math
import os
import sys

import bpy

# Sans __file__ (code collé via MCP), lancer Blender depuis la racine du projet.
ROOT = (os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if "__file__" in globals() else os.getcwd())
sys.path.insert(0, os.path.join(ROOT, "blender"))

from citygen.geo import Builder, register, xf  # noqa: E402
from citygen.placement import LEURRES  # noqa: E402

GABARIT = 0.50  # m — côté du cube englobant la partie jaune
TOL = 0.005
COLLECTION = "Props"

COULEURS = {  # nom -> (sRGB hex, rugosité)
    "MAT_Jaune": ("#FFD21E", 0.45),
    "MAT_Orange": ("#FF7A00", 0.45),
    "MAT_Noir": ("#111111", 0.60),
    "MAT_Gris": ("#8A8F98", 0.60),
    "MAT_Blanc": ("#F2F2F2", 0.60),
    "MAT_Terre": ("#9C5A3C", 0.80),
    "MAT_Vert": ("#3E8E41", 0.70),
}
J, O, N, G, B, T, V = COULEURS  # raccourcis, dans l'ordre du dict
register(COULEURS)

H = math.pi / 2  # quart de tour


def canard(detail=True):
    """detail=False : niveau « loin », sans bec ni yeux (camouflage à zoom moyen)."""
    b = Builder("Canard" if detail else "Canard_Loin")
    b.sphere(J, 1, xf((0, 0, 0.13), (0.22, 0.16, 0.13)))            # corps
    b.sphere(J, 0.11, xf((0.12, 0, 0.33)))                           # tête
    b.cone(J, 0.07, 0.0, 0.12, xf((-0.19, 0, 0.21), rot=(0, -math.radians(60), 0)))  # queue
    if detail:
        b.cone(O, 0.05, 0.02, 0.10, xf((0.25, 0, 0.31), (0.5, 1, 1), (0, H, 0)))     # bec
        for y in (0.07, -0.07):
            b.sphere(N, 0.022, xf((0.19, y, 0.37)), u=8, v=6)        # yeux
    return b


def canard_loin():
    return canard(detail=False)


def plot():
    b = Builder("Leurre_Plot")
    b.box(N, (0.36, 0.36, 0.03), (0, 0, 0.015))
    b.cone(J, 0.15, 0.03, 0.45, xf((0, 0, 0.255)))
    return b


def borne_incendie():
    b = Builder("Leurre_BorneIncendie")
    b.cyl(J, 0.12, 0.04, xf((0, 0, 0.02)))
    b.cyl(J, 0.09, 0.34, xf((0, 0, 0.21)))
    b.sphere(J, 0.09, xf((0, 0, 0.38), (1, 1, 0.8)), half=True)
    b.cyl(J, 0.045, 0.30, xf((0, 0, 0.26), rot=(0, H, 0)), seg=10)
    b.cyl(G, 0.025, 0.04, xf((0, 0, 0.465)), seg=6)
    return b


def parasol():
    b = Builder("Leurre_Parasol")
    b.cyl(N, 0.12, 0.03, xf((0, 0, 0.015)))
    b.cyl(G, 0.012, 1.0, xf((0, 0, 0.5)), seg=8)
    b.cone(J, 0.25, 0.0, 0.16, xf((0, 0, 1.0)), seg=8)
    return b


def taxi():
    b = Builder("Leurre_Taxi")
    b.box(J, (0.46, 0.22, 0.12), (0, 0, 0.12))
    b.box(J, (0.24, 0.20, 0.10), (-0.02, 0, 0.23))
    b.box(B, (0.08, 0.05, 0.03), (-0.02, 0, 0.295))
    for x in (0.14, -0.14):
        for y in (0.11, -0.11):
            b.cyl(N, 0.05, 0.04, xf((x, y, 0.05), rot=(H, 0, 0)), seg=10)
    return b


def boite_aux_lettres():
    b = Builder("Leurre_BoiteAuxLettres")
    b.box(N, (0.06, 0.06, 0.20), (0, 0, 0.10))
    b.box(J, (0.30, 0.22, 0.34), (0, 0, 0.37))
    b.cyl(J, 0.11, 0.30, xf((0, 0, 0.54), rot=(0, H, 0)))
    b.box(N, (0.18, 0.01, 0.02), (0, -0.111, 0.47))
    return b


def jardiniere():
    b = Builder("Leurre_Jardiniere")
    b.box(T, (0.46, 0.20, 0.18), (0, 0, 0.09))
    b.box(V, (0.42, 0.16, 0.06), (0, 0, 0.20))
    for i, x in enumerate((-0.17, -0.085, 0.0, 0.085, 0.17)):
        y = 0.035 if i % 2 else -0.035
        b.sphere(J, 0.05, xf((x, y, 0.26), (1, 1, 0.7)), u=8, v=6)
    return b


def casque():
    b = Builder("Leurre_CasqueChantier")
    b.cyl(J, 0.23, 0.02, xf((0.03, 0, 0.01), (1.0, 0.85, 1)))
    b.sphere(J, 0.19, xf((0, 0, 0.02), (1, 0.9, 0.8)), half=True)
    b.box(J, (0.30, 0.03, 0.02), (0, 0, 0.17))
    return b


def arrosoir():
    """Silhouette proche du canard : un corps rond et un bec... jaune, sans œil."""
    b = Builder("Leurre_Arrosoir")
    b.cyl(J, 0.13, 0.24, xf((-0.04, 0, 0.12)))
    b.cone(J, 0.04, 0.025, 0.22, xf((0.15, 0, 0.20), rot=(0, math.radians(55), 0)), seg=10)
    b.cyl(J, 0.05, 0.03, xf((0.245, 0, 0.265), rot=(0, math.radians(55), 0)), seg=10)
    b.box(J, (0.03, 0.03, 0.20), (-0.185, 0, 0.14))
    b.box(J, (0.05, 0.03, 0.03), (-0.165, 0, 0.235))
    return b


def botte():
    b = Builder("Leurre_Botte")
    b.box(N, (0.30, 0.12, 0.03), (0.03, 0, 0.015))
    b.sphere(J, 1, xf((0.04, 0, 0.085), (0.15, 0.065, 0.06)))
    b.cyl(J, 0.065, 0.30, xf((-0.05, 0, 0.20)))
    b.cyl(J, 0.075, 0.03, xf((-0.05, 0, 0.36)))
    return b


def ballon():
    b = Builder("Leurre_Ballon")
    b.sphere(J, 0.20, xf((0, 0, 0.20)))
    b.sphere(N, 0.02, xf((0, 0, 0.40)), u=8, v=6)
    return b


def banane():
    b = Builder("Leurre_Banane")
    pts = [(0.23 * math.cos(a), 0.0, 0.05 + 0.23 * (1 - math.sin(a))) for a in (0.45, 1.0, 1.57, 2.14, 2.69)]
    for p0, p1 in zip(pts, pts[1:]):
        b.tube(J, p0, p1, 0.055, 0.055, seg=6)
    for p in (pts[0], pts[-1]):
        b.sphere(N, 0.03, xf(p), u=5, v=3)
    return b


def citron():
    b = Builder("Leurre_Citron")
    b.sphere(J, 0.13, xf((0, 0, 0.13), (1.3, 1, 1)), u=10, v=6)
    for s in (1, -1):
        b.cone(J, 0.05, 0.0, 0.08, xf((s * 0.19, 0, 0.13), rot=(0, s * H, 0)), seg=6)
    b.box(V, (0.1, 0.06, 0.015), (-0.12, 0.05, 0.24), rot=(0, 0.4, 0.5))
    return b


def fromage():
    """Part de fromage : un prisme à trois côtés, et ses trous."""
    b = Builder("Leurre_Fromage")
    b.cyl(J, 0.27, 0.2, xf((0, 0, 0.1)), seg=3)
    for x, y in ((0.02, 0.02), (-0.08, 0.08), (0.1, -0.03)):
        b.sphere(T, 0.035, xf((x, y, 0.2), (1, 1, 0.3)), u=6, v=4)
    b.sphere(T, 0.04, xf((-0.135, 0.0, 0.1), (0.3, 1, 1)), u=6, v=4)
    return b


def sous_marin():
    b = Builder("Leurre_SousMarin")
    b.lathe(J, [(0, -0.21), (0.08, -0.17), (0.11, -0.05), (0.11, 0.1), (0.07, 0.19), (0, 0.22)],
            xf((0, 0, 0.14), rot=(0, H, 0)), seg=10)
    b.rbox(J, (0.14, 0.09, 0.1), (0.02, 0, 0.28), bevel=0.03)
    b.cyl(G, 0.012, 0.12, xf((0.05, 0, 0.38)), seg=5)
    b.box(G, (0.02, 0.2, 0.02), (-0.21, 0, 0.14))
    for x in (-0.06, 0.04, 0.12):
        b.sphere(B, 0.028, xf((x, -0.105, 0.15), (1, 0.3, 1)), u=6, v=4)
    return b


def bus_scolaire():
    b = Builder("Leurre_BusScolaire")
    b.rbox(J, (0.46, 0.18, 0.2), (0, 0, 0.17), bevel=0.03)
    b.box(N, (0.34, 0.185, 0.07), (-0.03, 0, 0.21))
    b.box(N, (0.47, 0.19, 0.02), (0, 0, 0.11))
    b.box(O, (0.02, 0.05, 0.05), (0.1, -0.1, 0.16))
    for x in (0.14, -0.14):
        for s in (1, -1):
            b.cyl(N, 0.045, 0.04, xf((x, s * 0.09, 0.045), rot=(H, 0, 0)), seg=8)
    return b


def seau():
    b = Builder("Leurre_Seau")
    b.lathe(J, [(0, 0.0), (0.13, 0.0), (0.18, 0.3), (0.16, 0.3), (0.12, 0.03), (0, 0.03)], seg=10)
    for s in (1, -1):
        b.tube(G, (0, s * 0.18, 0.28), (0, s * 0.09, 0.44), 0.012, 0.012, seg=4)
    b.tube(G, (0, 0.09, 0.44), (0, -0.09, 0.44), 0.012, 0.012, seg=4)
    return b


def eponge():
    b = Builder("Leurre_Eponge")
    b.rbox(J, (0.3, 0.2, 0.11), (0, 0, 0.055), bevel=0.03)
    b.rbox(V, (0.3, 0.2, 0.04), (0, 0, 0.13), bevel=0.015)
    return b


def smiley():
    """Balle à sourire : deux yeux noirs comme le canard, mais ni bec ni tête."""
    b = Builder("Leurre_Smiley")
    b.sphere(J, 0.2, xf((0, 0, 0.2)))
    for y in (0.07, -0.07):
        b.sphere(N, 0.028, xf((0.18, y, 0.27), (0.4, 1, 1.4)), u=6, v=4)
    for y, z in ((0.09, 0.16), (0.045, 0.13), (0.0, 0.12), (-0.045, 0.13), (-0.09, 0.16)):
        b.sphere(N, 0.018, xf((0.19 - abs(y) * 0.25, y, z)), u=5, v=3)
    return b


def tournesol():
    """Pétales jaunes, cœur orangé : la couleur du bec, sans bec."""
    b = Builder("Leurre_Tournesol")
    b.lathe(T, [(0.1, 0), (0.14, 0.18), (0.11, 0.2), (0, 0.2)], seg=8)
    b.tube(V, (0, 0, 0.2), (0.03, 0, 0.5), 0.02, 0.02, seg=5)
    b.box(V, (0.14, 0.07, 0.015), (0.06, 0.05, 0.34), rot=(0.3, 0, 0.6))
    for i in range(8):
        a = i * math.pi / 4
        b.box(J, (0.02, 0.09, 0.15), (0.05, 0.13 * math.sin(a), 0.6 + 0.13 * math.cos(a)), rot=(-a, 0, 0))
    b.cyl(O, 0.085, 0.035, xf((0.06, 0, 0.6), rot=(0, H, 0)), seg=10)
    return b


def valise():
    b = Builder("Leurre_Valise")
    b.rbox(J, (0.42, 0.15, 0.3), (0, 0, 0.19), bevel=0.04)
    b.box(G, (0.43, 0.155, 0.02), (0, 0, 0.19))
    b.box(G, (0.14, 0.03, 0.05), (0, 0, 0.365))
    for x in (0.15, -0.15):
        b.cyl(N, 0.03, 0.1, xf((x, 0, 0.03), rot=(H, 0, 0)), seg=6)
    return b


def parapluie():
    b = Builder("Leurre_Parapluie")
    b.lathe(J, [(0.245, 0.3), (0.2, 0.37), (0.1, 0.44), (0, 0.47)], seg=8)
    b.cyl(G, 0.012, 0.44, xf((0, 0, 0.25)), seg=5)
    b.tube(G, (0, 0, 0.03), (0.05, 0, 0.0), 0.012, 0.012, seg=4)
    b.sphere(G, 0.02, xf((0, 0, 0.48)), u=5, v=3)
    return b


def panneau():
    b = Builder("Leurre_Panneau")
    b.cyl(G, 0.02, 0.5, xf((0, 0, 0.25)), seg=6)
    b.box(J, (0.03, 0.3, 0.3), (0, 0, 0.62), rot=(math.pi / 4, 0, 0))
    b.box(N, (0.035, 0.05, 0.14), (0, 0, 0.64))
    b.box(N, (0.035, 0.05, 0.04), (0, 0, 0.53))
    return b


# ---- leurres des villes « voyage » (theme["leurres_plus"]) ----------------------
def bouee():
    b = Builder("Leurre_Bouee")
    for i in range(12):
        a, c = i * math.pi / 6, (i + 1) * math.pi / 6
        b.tube(B if i % 3 == 0 else J, (0.175 * math.cos(a), 0.175 * math.sin(a), 0.075),
               (0.175 * math.cos(c), 0.175 * math.sin(c), 0.075), 0.065, 0.065, seg=6)
    return b


def masque():
    """Masque de carnaval posé sur son pied, avec trois plumes."""
    b = Builder("Leurre_Masque")
    b.cyl(G, 0.09, 0.03, xf((0, 0, 0.015)), seg=8)
    b.cyl(G, 0.012, 0.2, xf((0, 0, 0.1)), seg=5)
    b.sphere(J, 0.15, xf((0, 0, 0.3), (0.45, 1, 1.1)), u=10, v=6)
    for s in (1, -1):
        b.sphere(N, 0.036, xf((0.06, s * 0.06, 0.33), (0.4, 1.1, 0.6)), u=6, v=4)
    for k in (-1, 0, 1):
        b.box(V if k else B, (0.015, 0.06, 0.2), (-0.01, k * 0.08, 0.5), rot=(-k * 0.35, 0, 0), haut=(1, 0.4))
    return b


def boule_noel():
    b = Builder("Leurre_BouleNoel")
    b.sphere(J, 0.17, xf((0, 0, 0.17)))
    b.lathe(B, [(0.168, 0.14), (0.174, 0.17), (0.168, 0.2)], seg=12)
    b.cyl(G, 0.04, 0.05, xf((0, 0, 0.35)), seg=8)
    return b


def cadeau():
    b = Builder("Leurre_Cadeau")
    b.rbox(J, (0.3, 0.3, 0.26), (0, 0, 0.13), bevel=0.015)
    b.box(B, (0.31, 0.05, 0.265), (0, 0, 0.133))
    b.box(B, (0.05, 0.31, 0.265), (0, 0, 0.133))
    for s in (1, -1):
        b.box(B, (0.12, 0.05, 0.06), (0, s * 0.06, 0.295), rot=(s * 0.4, 0, H))
    return b


def etoile():
    b = Builder("Leurre_Etoile")
    for i in range(5):
        a = H + i * 2 * math.pi / 5
        b.box(J, (0.06, 0.13, 0.17), (0, 0.1 * math.cos(a), 0.22 + 0.1 * math.sin(a)), rot=(a - H, 0, 0), haut=(0.5, 0.05))
    b.sphere(J, 0.085, xf((0, 0, 0.22), (0.6, 1, 1)), u=8, v=5)
    return b


def babouche():
    """Paire de babouches à pointe relevée."""
    b = Builder("Leurre_Babouche")
    for s in (1, -1):
        b.rbox(J, (0.3, 0.12, 0.07), (0, s * 0.08, 0.04), bevel=0.03)
        b.sphere(J, 0.07, xf((0.08, s * 0.08, 0.07), (1.3, 0.9, 0.8)), u=8, v=5)
        b.cone(J, 0.04, 0.0, 0.12, xf((0.19, s * 0.08, 0.1), rot=(0, 0.7, 0)), seg=5)
        b.box(T, (0.13, 0.08, 0.01), (-0.07, s * 0.08, 0.078))
    return b


def lampe():
    """Lampe à huile : son bec verseur a la silhouette d'un cou, mais rien d'orange."""
    b = Builder("Leurre_Lampe")
    b.lathe(J, [(0.07, 0), (0.05, 0.03), (0.13, 0.08), (0.14, 0.13), (0.06, 0.18), (0.03, 0.22), (0, 0.24)], seg=10)
    b.tube(J, (0.1, 0, 0.12), (0.24, 0, 0.21), 0.045, 0.022, seg=6)
    for p, q in (((-0.12, 0, 0.14), (-0.21, 0, 0.18)), ((-0.21, 0, 0.18), (-0.2, 0, 0.09)), ((-0.2, 0, 0.09), (-0.12, 0, 0.1))):
        b.tube(J, p, q, 0.014, 0.014, seg=5)
    b.sphere(G, 0.02, xf((0, 0, 0.25)), u=5, v=3)
    return b


def ananas():
    b = Builder("Leurre_Ananas")
    b.lathe(J, [(0.07, 0), (0.13, 0.08), (0.14, 0.2), (0.1, 0.32), (0, 0.35)], seg=9)
    for i in range(12):
        a, z = i * 2.4, 0.06 + 0.02 * i
        r = 0.137 if z < 0.24 else 0.118
        b.sphere(T, 0.014, xf((r * math.cos(a), r * math.sin(a), z)), u=4, v=3)
    for i in range(7):
        a = i * 0.9
        b.box(V, (0.05, 0.02, 0.2), (0.045 * math.cos(a), 0.045 * math.sin(a), 0.43), rot=(0, 0.35, a), haut=(0.1, 1))
    return b


def chat_porte_bonheur():
    """Chat doré, patte levée : des yeux et des oreilles, ni bec ni queue de canard."""
    b = Builder("Leurre_ManekiNeko")
    b.lathe(J, [(0.12, 0), (0.14, 0.05), (0.11, 0.18), (0.07, 0.22), (0, 0.23)], seg=10)
    b.sphere(J, 0.115, xf((0.01, 0, 0.3), (0.95, 1.08, 0.9)), u=10, v=7)
    for s in (1, -1):
        b.cone(J, 0.04, 0.0, 0.08, xf((0, s * 0.075, 0.41), rot=(s * -0.3, 0, 0)), seg=5)
        b.sphere(N, 0.014, xf((0.11, s * 0.045, 0.32)), u=5, v=3)
    b.tube(J, (0.02, -0.12, 0.17), (0.05, -0.16, 0.34), 0.035, 0.035, seg=6)
    b.lathe(O, [(0.095, 0.2), (0.105, 0.21), (0.095, 0.225)], seg=10)
    return b


def popcorn():
    b = Builder("Leurre_Popcorn")
    b.box(B, (0.22, 0.22, 0.24), (0, 0, 0.12), rot=(math.pi, 0, 0), haut=(0.75, 0.75))
    for d in (-0.07, 0.07):
        b.box(O, (0.04, 0.226, 0.24), (d, 0, 0.12), rot=(math.pi, 0, 0), haut=(0.75, 0.755))
        b.box(O, (0.226, 0.04, 0.24), (0, d, 0.12), rot=(math.pi, 0, 0), haut=(0.755, 0.75))
    for i in range(11):
        a, r = i * 2.4, 0.03 + 0.008 * i
        b.ico(J, 0.055, (r * math.cos(a), r * math.sin(a), 0.33 - 0.55 * r), sub=1)
    return b


def petit_bateau():
    """Bateau de papier : il flotte sur les canaux et la mer."""
    b = Builder("Leurre_PetitBateau")
    b.box(J, (0.28, 0.12, 0.12), (0, 0, 0.07), rot=(math.pi, 0, 0), haut=(0.55, 0.5))
    for s in (1, -1):
        b.cone(J, 0.08, 0.0, 0.14, xf((s * 0.17, 0, 0.13), (1, 0.6, 1), (0, s * 0.75, 0)), seg=4)
    b.box(J, (0.2, 0.03, 0.22), (0, 0, 0.23), haut=(0.02, 0.5))
    b.box(B, (0.21, 0.035, 0.02), (0, 0, 0.135))
    return b


def theiere():
    b = Builder("Leurre_Theiere")
    b.lathe(J, [(0.07, 0), (0.13, 0.05), (0.145, 0.14), (0.1, 0.22), (0.05, 0.25), (0, 0.26)], seg=11)
    b.tube(J, (0.11, 0, 0.1), (0.23, 0, 0.21), 0.035, 0.02, seg=6)
    for p, q in (((-0.12, 0, 0.19), (-0.22, 0, 0.18)), ((-0.22, 0, 0.18), (-0.21, 0, 0.08)), ((-0.21, 0, 0.08), (-0.13, 0, 0.07))):
        b.tube(J, p, q, 0.016, 0.016, seg=5)
    b.sphere(N, 0.022, xf((0, 0, 0.28)), u=6, v=4)
    b.lathe(B, [(0.143, 0.11), (0.149, 0.14), (0.136, 0.165)], seg=11)
    return b


def suroit():
    """Chapeau de pluie de marin, oublié sous l'averse."""
    b = Builder("Leurre_Suroit")
    b.lathe(J, [(0.2, 0.02), (0.21, 0.04), (0.12, 0.09), (0.11, 0.16), (0.07, 0.21), (0, 0.225)], xf((0.0, 0, 0), (1.1, 0.95, 1)), seg=10)
    b.lathe(N, [(0.122, 0.092), (0.12, 0.115)], xf((0.0, 0, 0), (1.1, 0.95, 1)), seg=10)
    return b


def lanterne():
    b = Builder("Leurre_Lanterne")
    b.cyl(N, 0.09, 0.03, xf((0, 0, 0.015)), seg=8)
    b.lathe(J, [(0.09, 0.03), (0.16, 0.1), (0.175, 0.2), (0.16, 0.3), (0.09, 0.37)], seg=10)
    b.cyl(N, 0.09, 0.03, xf((0, 0, 0.385)), seg=8)
    b.tube(N, (0, 0, 0.4), (0, 0, 0.47), 0.01, 0.01, seg=4)
    return b


ASSETS_VOYAGE = [bouee, masque, boule_noel, cadeau, etoile, babouche, lampe, ananas, chat_porte_bonheur, popcorn,
                 petit_bateau, theiere, suroit, lanterne]

ASSETS = [banane, citron, fromage, sous_marin, bus_scolaire, seau, eponge, smiley, tournesol, valise,
          parapluie, panneau, arrosoir, botte, ballon, canard, canard_loin, plot, borne_incendie, parasol, taxi, boite_aux_lettres, jardiniere, casque,
          *ASSETS_VOYAGE]


def taille_jaune(obj):
    """Dimensions (x, y, z) de la boîte englobant les faces jaunes."""
    mesh = obj.data
    idx = [i for i, m in enumerate(mesh.materials) if m.name == J]
    pts = [mesh.vertices[v].co for p in mesh.polygons if p.material_index in idx for v in p.vertices]
    return [round(max(p[a] for p in pts) - min(p[a] for p in pts), 3) for a in range(3)]


def main():
    noms = {fn().name for fn in ASSETS}
    assert noms - {"Canard", "Canard_Loin"} == LEURRES, (
        f"citygen/placement.py:LEURRES n'est pas à jour : {sorted(noms ^ (LEURRES | {'Canard', 'Canard_Loin'}))}")
    if bpy.app.background:  # pas de cube/caméra par défaut dans props.blend
        bpy.ops.wm.read_factory_settings(use_empty=True)
    old =bpy.data.collections.get(COLLECTION)
    if old:  # reconstruction idempotente : on ne touche qu'à notre collection
        for o in list(old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    col = old or bpy.data.collections.new(COLLECTION)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    report, errors = {}, []
    for i, fn in enumerate(ASSETS):
        obj = fn().build(col, i * 1.0)
        size = taille_jaune(obj)
        obj.data.calc_loop_triangles()
        report[obj.name] = {"jaune_xyz": size, "tris": len(obj.data.loop_triangles)}
        if max(size) > GABARIT + TOL:
            errors.append(f"{obj.name}: jaune {size} > gabarit {GABARIT}")
    if errors:
        raise ValueError("; ".join(errors))

    blend = os.path.join(ROOT, "blender", "props.blend")
    glb = os.path.join(ROOT, "assets", "props.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True,
                              export_apply=True, export_yup=True)
    return {"assets": report, "blend": blend, "glb": glb}


result = main()
print(result)
