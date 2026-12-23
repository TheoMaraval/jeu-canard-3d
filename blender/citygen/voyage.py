"""Briques des villes « voyage » : canaux, plage, neige, colombages, enseignes, guirlandes,
places multiples et leurs saynètes. Python pur (pas de bpy).

Voyage est la classe mère de Plan (layout.py) : elle se sert de ses méthodes (box, inst, slot,
poser, figurant…). Règle à respecter : une brique éteinte dans le thème ne tire RIEN au sort,
sinon les canards des premières villes changeraient de place (test_cachettes_denses.py).

Animations : une instance peut porter une clé "anim" (repère Blender), que l'app joue :
  {"t": "tourne", "axe": [x, y, z], "v": rad/s}         rotation sur place
  {"t": "orbite", "centre": [x, y, z], "plan": angle, "r": rayon, "phase": rad, "v": rad/s}
                                                         nacelle de grande roue (reste droite)
  {"t": "chemin", "pts": [[x, y, z], …], "duree": s, "phase": 0-1}   circuit fermé
"""
import math
import random

H_TROTTOIR = 0.15
Z_EAU = -0.55      # surface des canaux et de la mer, sous le niveau des quais
Z_SABLE = 0.12
SE = math.pi / 4   # rotation qui tourne vers la caméra un modèle mural (face vers -y)
FACE = -math.pi / 4  # rotation qui tourne vers la caméra un modèle qui regarde vers +x

# type du thème -> (modèle, longueur, largeur, hauteur)
VEHICULES_VOYAGE = {
    "kei": ("Kei", 3.3, 1.5, 1.9), "scooter": ("Scooter", 1.7, 0.6, 1.2),
    "gondole": ("Gondole", 7.6, 1.3, 1.4), "barque": ("Barque", 4.2, 1.6, 1.0),
    "vaporetto": ("Vaporetto", 9.6, 2.7, 2.9), "bus_etage": ("Bus_Etage", 8.4, 2.5, 4.3),
    "taxi_noir": ("Taxi_Noir", 4.4, 1.8, 1.7), "charrette": ("Charrette", 3.6, 1.5, 1.5),
    "tram": ("Tram", 12.0, 2.3, 3.4), "kombi": ("Kombi", 4.4, 1.8, 2.0),
}
COULEURS_VEHICULES = {
    "kei": lambda p: {"caisse": p.choix("voitures")}, "scooter": lambda p: {"caisse": p.choix("couleurs")},
    "gondole": lambda p: {"toile": p.toile()[0]}, "barque": lambda p: {"caisse": p.choix("couleurs")},
    "vaporetto": lambda p: {}, "bus_etage": lambda p: {"caisse": "v_rouge"}, "taxi_noir": lambda p: {},
    "charrette": lambda p: {}, "tram": lambda p: {"caisse": p.choix("bus")}, "kombi": lambda p: {"caisse": p.choix("voitures")},
}
TOITS_VOYAGE = {"merlons"}
EXTRAS_VOYAGE = {"panneau", "antenne", "parabole", "tapis", "the", "pots", "piscine", "torii", "caisse_eau", "sapin",
                 "bonhomme", "igloo", "altana", "mouettes"}
ENSEIGNES = ["Enseigne_Kamo", "Enseigne_Ramen", "Enseigne_Sushi", "Enseigne_Bar"]
KIT_VOYAGE = {
    # tendu en travers des rues, accroché aux façades
    "Ampoule", "Lanterne_Papier", "Fanion", "Linge", "Etoile_Lum", *ENSEIGNES, "Enseigne_Canard", "Enseigne_Pub",
    "Enseigne_Cafe", "Climatiseur", "Couronne_Noel", "Bretzel", "Arc_Venise", "Arc_Maure", "Moucharabieh", "Applique",
    "Cadre_Ampoules",
    # toits
    "Panneau_Toit", "Antenne", "Parabole", "Tapis", "Theiere_Set", "Pots_Cheminee", "Caisse_Eau", "Cigogne", "Igloo",
    # véhicules
    "Kei", "Scooter", "Gondole", "Barque", "Vaporetto", "Bus_Etage", "Taxi_Noir", "Charrette", "Tram", "Kombi",
    # Tokyo
    "Torii", "Distributeur", "Sumo", "Maneki", "Yatai", "Kaiju", "Koinobori", "Lanterne_Pierre", "Pont_Rouge", "Carpe",
    "Dirigeable", "Coiffe_Kasa",
    # Venise
    "Paline", "Chat_Aile", "Glacier", "Mouette", "Mouette_Vol", "Coiffe_Tricorne", "Coiffe_Masque", "Coiffe_Peste", "Coiffe_Canotier",
    # Strasbourg
    "Sapin", "Chalet", "Bonhomme_Neige", "Traineau", "Traineau_Volant", "Renne", "Cadeaux", "Luge", "Pingouin", "Boule_Noel", "Coiffe_Noel",
    "Coiffe_Bonnet", "Rosace",
    # Marrakech
    "Dromadaire", "Ane", "Tas_Epices", "Cobra", "Poteries", "Etal_Lampes", "Tapis_Volant", "Coiffe_Fez", "Coiffe_Turban",
    # Rio
    "Bronzeur", "Planche_Surf", "Filet_Volley", "Chateau_Sable", "Flamant", "Toucan", "Char_Carnaval", "Coiffe_Plumes",
    "Telepherique", "Cerf_Volant", "Statue_Canard", "Morro", "Ballon_Foot", "Voilier",
    # Londres
    "Cabine_Tel", "Boite_Rouge", "Parapluie", "Corgi", "Renard", "Theiere_Geante", "Tasse_Geante", "Guerite", "Nounou_Volante",
    "Coiffe_Garde", "Coiffe_Melon",
    # Luna Park
    "Roue_Tournante", "Roue_Pied", "Nacelle", "Carrousel_Base", "Carrousel_Tournant", "Chapiteau", "Auto_Tampon",
    "Wagonnet", "Stand_Foire", "Barbe_A_Papa", "Peche_Canards", "Canon", "Lapin_Geant", "Coiffe_Clown", "Montgolfiere",
}


def _chevauche(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Voyage:
    """Méthodes ajoutées à Plan. `self.canal`, `self.mer`… sont fixés par preparer_voyage()."""

    def preparer_voyage(self):
        self.canal = self.s["chaussee"] == "canal"
        self.z_rue = Z_EAU if self.canal else 0.0
        self.mer = self.t.get("mer")
        self.sols = []  # (rectangle, hauteur, lieu) prioritaires sur trottoirs et chaussée

    def lieu_sol(self, x, y):
        for rect, _z, lieu in self.sols:
            if self._dans(x, y, [rect]):
                return lieu
        return "eau" if self.canal and not self._dans(x, y, self.blocs) else "sol"

    def dans_mer(self, by):
        return bool(self.mer) and by < -self.demi + self.mer["largeur"] - 1

    def barre(self, mat, p0, p1, larg, ep=None, n=(0.0, 0.0, 1.0)):
        """Câble, poutre ou toile entre deux points ; `ep` se mesure dans la direction n."""
        self.prims.append({"t": "barre", "mat": mat, "p0": [round(c, 4) for c in p0], "p1": [round(c, 4) for c in p1],
                           "larg": larg, "ep": ep or larg, "n": list(n),
                           "pos": [(a + b) / 2 for a, b in zip(p0, p1)]})

    def animer(self, **anim):
        """Animation de la dernière instance posée."""
        self.insts[-1]["anim"] = anim

    def vehicule_voyage(self, typ, x, y, rot, le_long_de_x):
        modele, long, larg, h = VEHICULES_VOYAGE[typ]
        z = self.z_rue
        self.inst(modele, x, y, z, rot, **COULEURS_VEHICULES[typ](self))
        devant = lambda d: (x + d * math.cos(rot), y + d * math.sin(rot))  # noqa: E731
        if typ == "gondole":
            self._personne("Perso_Raye", *devant(-2.3), z + 0.42, rot, coiffe="Coiffe_Canotier")
            if self.rng.random() < 0.7:
                for d in (0.2, -0.5):
                    self._personne("Perso_Assis", *devant(d), z + 0.05, rot)
        elif typ == "barque" and self.rng.random() < 0.6:
            self._personne("Perso_Assis", *devant(-0.6), z - 0.05, rot)
        elif typ == "scooter" and self.rng.random() < 0.6:
            self._personne("Perso_Assis", *devant(-0.25), z + 0.2, rot)
        if self.s["neige"] and typ == "tram":
            self.box("neige", (11.4, 2.0, 0.12) if le_long_de_x else (2.0, 11.4, 0.12), (x, y, z + 3.45))
        self.emprise(x, y, *((long / 2, larg / 2) if le_long_de_x else (larg / 2, long / 2)))
        self.slot_derriere(x, y, larg / 2 + 0.1, h)
        return long

    # ---- canaux --------------------------------------------------------------
    def fond_canal(self, taille):
        self.box("eau_canal", (taille, taille, 0.5), (0, 0, Z_EAU - 0.25))

    def quai(self, bx, by, bloc):
        """Mur du quai, qui plonge dans l'eau, et ses pieux d'amarrage rayés."""
        self.box("quai", (bloc + 0.24, bloc + 0.24, 1.1), (bx + bloc / 2, by + bloc / 2, 0.02 - 0.55))
        for _ in range(9):
            a = self.rng.uniform(1.5, bloc - 1.5)
            x, y = self.rng.choice([(bx + a, by - 0.45), (bx + bloc + 0.45, by + a)])
            self.inst("Paline", x, y, Z_EAU, 0.0, self.rng.uniform(0.85, 1.1), toile=self.toile()[0])
            self.emprise(x, y, 0.12)

    def eau_libre(self, x, y, veh, le_long_de_x):
        """Vrai si un bateau tient ici sans toucher quai, pont ni autre bateau."""
        hx, hy = (veh[1] / 2, veh[2] / 2) if le_long_de_x else (veh[2] / 2, veh[1] / 2)
        r = (x - hx - 0.2, y - hy - 0.2, x + hx + 0.2, y + hy + 0.2)
        dans_la_carte = max(-r[0], -r[1], r[2], r[3]) < self.demi - 0.2
        return dans_la_carte and not any(_chevauche(r, e) for e in self.emprises + self.blocs)

    def pont(self, x, y, le_long_de_x, portee, haut=1.7, larg=2.6):
        """Pont en arc à marches, d'un quai à l'autre ; cachettes derrière ses parapets."""
        rng, n, long = self.rng, 14, portee + 2.0
        P = (lambda a, b: (x + a, y + b)) if le_long_de_x else (lambda a, b: (x + b, y + a))
        D = (lambda a, b, c: (a, b, c)) if le_long_de_x else (lambda a, b, c: (b, a, c))
        dessus = lambda t: H_TROTTOIR + haut * math.sin(math.pi * t) ** 0.8  # noqa: E731
        ouvert = portee / 2 - 0.9
        for i in range(n):
            t = (i + 0.5) / n
            a, zh = (t - 0.5) * long, dessus(t)
            arc = Z_EAU + (haut + 0.35) * math.sqrt(max(0.0, 1 - (a / ouvert) ** 2)) if abs(a) < ouvert else Z_EAU - 0.4
            zb = min(arc, zh - 0.3)
            self.box("pont", D(long / n, larg, zh - zb), (*P(a, 0), (zh + zb) / 2))
            self.box("pierre", D(long / n, larg - 0.3, 0.06), (*P(a, 0), zh + 0.03))
            for b in (-larg / 2 + 0.09, larg / 2 - 0.09):
                self.box("pont", D(long / n, 0.18, 0.62), (*P(a, b), zh + 0.31))
                self.box("pierre", D(long / n, 0.26, 0.08), (*P(a, b), zh + 0.66))
            if 1 <= i <= n - 2:
                self.slot("sol", *P(a, rng.uniform(-0.75, 0.75)), zh + 0.06)
        self.emprise(x, y, *((long / 2, larg / 2) if le_long_de_x else (larg / 2, long / 2)))
        for _ in range(rng.randint(1, 3)):
            i = rng.randint(3, n - 4)
            self._personne("Perso_Debout", *P(((i + 0.5) / n - 0.5) * long, rng.uniform(-0.6, 0.6)),
                           dessus((i + 0.5) / n) + 0.06, rng.uniform(0, 6.28))

    def canaux(self, origines, bloc, rue):
        """Ponts, puis bateaux, puis cachettes à la surface de l'eau."""
        rng = self.rng
        for c in origines[1:]:
            axe = c - rue / 2
            for o in origines:
                for vertical in (True, False):
                    if rng.random() < 0.8:
                        a = o + bloc * rng.uniform(0.3, 0.7)
                        self.pont(*((axe, a) if vertical else (a, axe)), vertical, rue)
        for c in origines[1:]:
            axe = c - rue / 2
            for _ in range(self.s["trafic"] * 4):
                a, d, le_long = rng.uniform(-self.demi + 6, self.demi - 6), rng.uniform(-1, 1) * rue * 0.25, rng.random() < 0.5
                typ = self.choix("vehicules")
                x, y = (a, axe + d) if le_long else (axe + d, a)
                if self.eau_libre(x, y, VEHICULES_VOYAGE[typ], le_long):
                    self.vehicule(x, y, le_long, typ)
            for _ in range(110):
                a, d = rng.uniform(-self.demi + 1, self.demi - 1), rng.uniform(-0.45, 0.45) * rue
                self.slot_sol(*((a, axe + d) if rng.random() < 0.5 else (axe + d, a)))
        for _ in range(120):  # demi-canaux du bord de la carte
            a, d = rng.uniform(-self.demi + 1, self.demi - 1), rng.uniform(1.0, rue / 2 - 0.4)
            self.slot_sol(*rng.choice([(a, -self.demi + d), (self.demi - d, a), (-self.demi + d, a), (a, self.demi - d)]))

    # ---- bord de mer ---------------------------------------------------------
    def rue_bord_de_mer(self, c, origines, bloc, rue):
        """Marquage et circulation d'une rue, sans déborder sur la plage (voir construire)."""
        rng, axe, s = self.rng, c - rue / 2, self.s
        bas = -self.demi + self.mer["largeur"]
        a = -self.demi + 2
        while a < self.demi - 2:
            if a > bas + 1:
                self.box("marquage", (0.15, 1.6, 0.02), (axe, a, 0.01))
            self.box("marquage", (1.6, 0.15, 0.02), (a, axe, 0.01))
            a += 4.0
        for o in origines:
            for bout in (o + 1.8, o + bloc - 1.8):
                for k in range(int((rue - 1.5) / 1.3)):
                    d = axe - rue / 2 + 1.0 + k * 1.3
                    if not self.dans_mer(o):
                        self.box("marquage", (0.6, 2.6, 0.02), (d, bout, 0.012))
                    self.box("marquage", (2.6, 0.6, 0.02), (bout, d, 0.012))
        for _ in range(s["trafic"]):
            voie, o = rng.choice((-1, 1)) * rue * 0.2, rng.choice(origines)
            a = rng.uniform(o + 5, o + bloc - 5)
            if rng.random() < 0.5 and not self.dans_mer(o):
                self.vehicule(axe + voie, a, False)
            else:
                self.vehicule(a, axe + voie, True)

    def bord_de_mer(self):
        """Promenade en mosaïque, sable, écume et mer, avec tout ce qu'on y trouve."""
        rng, d, large = self.rng, self.demi, self.mer["largeur"]
        haut = -d + large                 # bord de la chaussée
        y_sable, y_mer = haut - 5.0, -d + large * 0.42
        self.box("mosaique", (2 * d, 5.0, 0.2), (0, haut - 2.5, 0.05))
        self.box("sable", (2 * d, y_sable - y_mer, 0.6), (0, (y_sable + y_mer) / 2, Z_SABLE - 0.3))
        self.box("sable", (2 * d, 1.6, 0.6), (0, y_mer - 0.8, Z_SABLE - 0.6))   # pente mouillée
        self.box("ecume", (2 * d, 0.9, 0.5), (0, y_mer - 1.9, Z_EAU - 0.2))
        self.box("eau_mer", (2 * d, y_mer + d - 0.4, 0.5), (0, (y_mer - 0.4 - d) / 2, Z_EAU - 0.25))
        self.sols += [((-d, haut - 5.0, d, haut), H_TROTTOIR, "sol"), ((-d, y_mer, d, y_sable), Z_SABLE, "sol"),
                      ((-d, y_mer - 1.6, d, y_mer), Z_SABLE - 0.3, "sol"), ((-d, -d, d, y_mer - 1.6), Z_EAU, "eau")]
        x = -d + 4
        while x < d - 3:  # palmiers et kiosques de la promenade
            if rng.random() < 0.75:
                self.inst("Palmier", x, haut - 1.0, H_TROTTOIR, rng.uniform(0, 6.28), rng.uniform(0.9, 1.25),
                          feuille=self.choix("feuillages"))
                self.emprise(x, haut - 1.0, 0.2)
                self.slot_derriere(x, haut - 1.0, 0.2, 2.4, n=2)
            else:
                self.etal(x, haut - 1.2, H_TROTTOIR, True)
            x += rng.uniform(5.0, 8.0)
        dans = lambda y0, y1: (rng.uniform(-d + 2, d - 2), rng.uniform(y0, y1))  # noqa: E731
        for _ in range(26):  # parasol, serviette, bronzeur
            px, py = dans(y_mer + 1.2, y_sable - 1.2)
            if self.poser("Parasol", (px, py), Z_SABLE, r=0.4, toile=self.toile()[0]):
                self.poser("Bronzeur", (px + 0.9, py - 0.5), Z_SABLE, rng.uniform(-0.6, 0.6), r=0.7,
                           toile=self.choix("auvents"), peau=self.choix("peaux"), haut=self.choix("couleurs"))
                self.slot_derriere(px, py, 0.4, 0.9, n=2)
        for x in (-34.0, 22.0):
            if self.poser("Filet_Volley", (x, (y_mer + y_sable) / 2), Z_SABLE, math.pi / 2, r=0.6):
                for a, b in ((-2, 0.5), (-3, -1.2), (2.2, 0.8), (3, -1)):
                    self.figurant((x + a, (y_mer + y_sable) / 2 + b), Z_SABLE, 0.0 if a < 0 else math.pi, "Perso_Salue")
        for modele, nb, r in (("Chateau_Sable", 6, 0.7), ("Planche_Surf", 12, 0.25), ("Ballon_Foot", 6, 0.2)):
            for _ in range(nb):
                p = dans(y_mer + 0.8, y_sable - 0.8)
                if self.poser(modele, p, Z_SABLE, rng.uniform(0, 6.28), r=r, toile=self.choix("couleurs")):
                    self.slot_derriere(*p, r, 1.0, n=2)
        for modele, nb, r in (("Flamant", 5, 1.0), ("Voilier", 5, 1.4), ("Barque", 4, 1.6)):
            for _ in range(nb):
                p = dans(-d + 2, y_mer - 3.5)
                if self.poser(modele, p, Z_EAU, rng.uniform(0, 6.28), r=r, toile=self.choix("auvents"), caisse=self.choix("couleurs")):
                    self.slot_derriere(*p, r * 0.6, 1.4, n=3)
        for _ in range(14):  # baigneurs : seul le buste dépasse
            p = dans(-d + 1.5, y_mer - 2.5)
            if self.libre(*p):
                self.buste(*p, Z_EAU - 0.35, rng.uniform(0, 6.28))
                self.emprise(*p, 0.3)
        for _ in range(420):
            self.slot_sol(rng.uniform(-d + 1, d - 1), rng.uniform(-d + 0.8, haut - 0.3))
        self.foule(110, lambda: dans(y_mer + 0.3, haut - 0.4))

    # ---- façades ---------------------------------------------------------------
    def _colombages(self, f, n, centres, wf, al):
        """Pans de bois : sablières, poteaux de part et d'autre des fenêtres, croix sous les appuis."""
        s, long, z0 = self.s, f[3], H_TROTTOIR
        he, rdc, normale = s["hauteur_etage"], s["rdc"], (f[2][0], f[2][1], 0.0)

        def biais(s0, za, s1, zb):
            self.barre("poutre", (*self._pt(f, s0, 0.09), za), (*self._pt(f, s1, 0.09), zb), 0.12, 0.06, normale)

        for e in range(n):
            zb = z0 + rdc + e * he
            bas, appui, linteau = zb - 0.4, zb + al, zb + he - 0.5
            self._el(f, "poutre", 0, long, 0.06, 0.14, bas - 0.09, bas + 0.09)
            self._el(f, "poutre", 0, long, 0.06, 0.13, appui - 0.12, appui)
            for c in centres:
                for d in (-wf / 2 - 0.08, wf / 2 + 0.08):
                    self._el(f, "poutre", c + d - 0.08, c + d + 0.08, 0.06, 0.13, bas, linteau)
                biais(c - wf / 2, bas + 0.1, c + wf / 2, appui - 0.14)
                biais(c + wf / 2, bas + 0.1, c - wf / 2, appui - 0.14)
            for a, b in zip([0.0] + centres, centres + [long]):
                s0, s1 = a + (wf / 2 + 0.2 if a else 0.1), b - (wf / 2 + 0.2 if b != long else 0.1)
                if s1 - s0 > 0.45:
                    biais(s0, appui, s1, linteau) if (e + int(a)) % 2 else biais(s1, appui, s0, linteau)
        for d in (0.08, long - 0.08):
            self._el(f, "poutre", d - 0.08, d + 0.08, 0.06, 0.13, z0 + rdc, z0 + rdc + n * he - 0.05)

    def _mur_aveugle(self, rect, cote, n, trim):
        """Petites fenêtres plates sur les murs qui donnent sur la cour ; la nuit, certaines s'allument."""
        rng = random.Random(round(rect[0] * 100) * 7919 + round(rect[1] * 100))  # sans toucher au tirage du plan
        f, s = self._facade(rect, cote), self.s
        long, k = f[3], max(1, round(f[3] / 3.2))
        allumees = self.t["ambiance"]["nuit"] * self.t["ambiance"]["part_fenetres"]
        for i in range(k):
            if rng.random() < 0.25:
                continue  # une travée sans fenêtre
            c = long * (i + 0.5) / k
            for e in range(n):
                if rng.random() < s["aveugles"]:
                    z = H_TROTTOIR + s["rdc"] + (e + 0.32) * s["hauteur_etage"]
                    self._el(f, trim, c - 0.55, c + 0.55, 0.0, 0.03, z - 0.12, z + 1.42)
                    self._el(f, "fenetre_lum" if rng.random() < allumees else "interieur", c - 0.42, c + 0.42, 0.0, 0.05, z, z + 1.3)

    def _pignon_mur(self, rect, cote, haut, hr, mur):
        """Triangle de façade devant un toit à pignon, avec sa lucarne (et ses poutres)."""
        f = self._facade(rect, cote)
        long, z = f[3], H_TROTTOIR + haut
        x, y = self._pt(f, long / 2, -0.02)
        le_long = bool(f[1][0])
        self.box(mur, (long, 0.3, hr * 0.96) if le_long else (0.3, long, hr * 0.96), (x, y, z + hr * 0.48),
                 haut=(0.04, 1) if le_long else (1, 0.04))
        c = long / 2
        self._el(f, "interieur", c - 0.35, c + 0.35, 0.12, 0.15, z + hr * 0.28, z + hr * 0.28 + 0.8)
        self._el(f, "blanc", c - 0.42, c + 0.42, 0.12, 0.19, z + hr * 0.28 - 0.1, z + hr * 0.28)
        if self.s["colombages"]:
            normale = (f[2][0], f[2][1], 0.0)
            for s0, z0, s1, z1 in ((0.1, 0.05, c, hr * 0.95), (long - 0.1, 0.05, c, hr * 0.95),
                                   (long * 0.22, hr * 0.4, long * 0.78, hr * 0.4), (0.1, 0.08, long - 0.1, 0.08),
                                   (c, hr * 0.55, c, hr * 0.92)):
                self.barre("poutre", (*self._pt(f, s0, 0.16), z + z0), (*self._pt(f, s1, 0.16), z + z1), 0.13, 0.06, normale)

    def _couleurs_ornement(self, o):
        """{"rôle": "nom"} : nom d'une liste du style (tirage) ou couleur de la palette."""
        return {r: (self.choix(v) if isinstance(self.s.get(v), list) else v) for r, v in o.get("c", {}).items()}

    def _ornements(self, f, n, centres, bords, porte, al, mural):
        """Modèles muraux du thème : arcs aux fenêtres, enseignes sur les trumeaux, au-dessus des boutiques."""
        rng, s, long, z0 = self.rng, self.s, f[3], H_TROTTOIR
        he, rdc = s["hauteur_etage"], s["rdc"]
        trumeaux = [(a + b) / 2 for a, b in zip(bords[::2], bords[1::2])][1:-1] or [0.35]
        for o in s["ornements"]:
            k = o.get("k", 1.0)
            if o["ou"] == "fenetre":
                for e in range(n):
                    for c in centres:
                        if rng.random() < o["p"]:
                            mural(o["modele"], c, 0.065, z0 + rdc + e * he + al, k, **self._couleurs_ornement(o))
            elif o["ou"] == "trumeau":
                for _ in range(o.get("nb", 1)):
                    if rng.random() < o["p"]:
                        zmin, zmax = o.get("z", [0.4, 3.0])
                        z = z0 + rdc + rng.uniform(zmin, max(zmin, min(zmax, n * he - 2.6 * k)))
                        mural(o["modele"], rng.choice(trumeaux), 0.07, z, k, **self._couleurs_ornement(o))
            elif o["ou"] == "boutique" and long > 3.4 and rng.random() < o["p"]:
                mural(o["modele"], rng.uniform(1.6, long - 1.6), 0.1, z0 + rdc - 0.35, k, **self._couleurs_ornement(o))
            elif o["ou"] == "porte" and porte and rng.random() < o["p"]:
                mural(o["modele"], porte, 0.07, z0, k, **self._couleurs_ornement(o))

    # ---- toits --------------------------------------------------------------------
    def _neige_pignon(self, rect, haut, hr, faitage_y):
        """Manteau de neige posé sur les deux pentes ; la tuile dépasse à l'égout."""
        x0, y0, x1, y1 = rect
        lx, ly = x1 - x0 + 0.3, y1 - y0 + 0.3
        demi = (lx if faitage_y else ly) / 2
        r = (demi - 0.45) / demi
        taille = (lx * r, ly + 0.08, hr * r) if faitage_y else (lx + 0.08, ly * r, hr * r)
        self.box("neige", taille, ((x0 + x1) / 2, (y0 + y1) / 2, H_TROTTOIR + haut + hr * (1 - r / 2) + 0.16),
                 haut=(0.04, 1) if faitage_y else (1, 0.04))

    def _neige_acrotere(self, x0, y0, x1, y1, z):
        for taille, pos in (((x1 - x0 + 0.1, 0.36, 0.14), ((x0 + x1) / 2, y0 + 0.13, z)),
                            ((0.36, y1 - y0 + 0.1, 0.14), (x1 - 0.13, (y0 + y1) / 2, z))):
            self.box("neige", taille, (pos[0], pos[1], z + 0.05))

    def toit_merlons(self, rect, haut, mur):
        """Toit-terrasse de médina : muret crénelé."""
        self.toit_plat(rect, haut, mur)
        x0, y0, x1, y1 = rect
        z = H_TROTTOIR + haut + 0.7
        for a0, a1, pt in ((x0, x1, lambda a: (a, y0 + 0.13)), (y0, y1, lambda a: (x1 - 0.13, a))):
            k = max(2, int((a1 - a0) / 1.1))
            for i in range(k):
                x, y = pt(a0 + (i + 0.5) * (a1 - a0) / k)
                self.box(mur, (0.5, 0.26, 0.4) if a0 == x0 and a1 == x1 else (0.26, 0.5, 0.4), (x, y, z + 0.2), haut=(0.55, 0.55))

    def x_panneau(self, x, y, z):
        self.inst("Panneau_Toit", x, y, z, SE, self.rng.uniform(0.85, 1.15), lum=self.choix("neons"), lum2=self.choix("neons"))
        return 1.4, 2.8

    def x_antenne(self, x, y, z):
        self.inst("Antenne", x, y, z, self.rng.uniform(0, 3.1))
        return 0.3, 1.0

    def x_parabole(self, x, y, z):
        self.inst("Parabole", x, y, z, FACE + self.rng.uniform(-0.5, 0.5), self.rng.uniform(0.8, 1.2))
        return 0.5, 1.0

    def x_tapis(self, x, y, z):
        for _ in range(2):
            self.inst("Tapis", x + self.rng.uniform(-0.8, 0.8), y + self.rng.uniform(-0.8, 0.8), z + self.rng.uniform(0, 0.02),
                      self.rng.uniform(0, 6.28), self.rng.uniform(0.7, 1.0), toile=self.choix("auvents"), b1=self.choix("couleurs"))
        self.inst("Poteries", x + 0.9, y + 0.7, z, self.rng.uniform(0, 6))
        return 0.6, 0.7

    def x_the(self, x, y, z):
        self.inst("Tapis", x, y, z, 0.4, toile=self.choix("auvents"), b1=self.choix("couleurs"))
        self.inst("Theiere_Set", x, y, z)
        for a in (0.3, 2.4, 4.5):
            self._personne("Perso_Assis", x + 0.85 * math.cos(a), y + 0.85 * math.sin(a), z - 0.35, a + math.pi)
        return 0.9, 0.9

    def x_pots(self, x, y, z):
        self.box("brique", (2.4, 0.6, 1.1), (x, y, z + 0.55))
        self.inst("Pots_Cheminee", x, y, z + 1.1)
        return 1.2, 1.6

    def x_piscine(self, x, y, z):
        self.box("blanc", (2.8, 2.0, 0.42), (x, y, z + 0.21))
        self.box("eau_mer", (2.5, 1.7, 0.02), (x, y, z + 0.425))
        self.buste(x + 0.4, y + 0.2, z - 0.05, self.rng.uniform(0, 6.28))
        return 1.4, 0.6

    def x_torii(self, x, y, z):
        self.inst("Torii", x, y, z, FACE + 0.3, 0.45)
        self.inst("Lanterne_Pierre", x + 0.8, y - 0.8, z, 0.0, 0.7)
        return 0.9, 1.8

    def x_caisse_eau(self, x, y, z):
        self.inst("Caisse_Eau", x, y, z)
        return 0.7, 1.2

    def x_sapin(self, x, y, z):
        self.inst("Sapin", x, y, z, self.rng.uniform(0, 6), self.rng.uniform(0.4, 0.6))
        return 0.6, 1.8

    def x_bonhomme(self, x, y, z):
        self.inst("Bonhomme_Neige", x, y, z, FACE + self.rng.uniform(-0.6, 0.6), self.rng.uniform(0.8, 1.1), toile=self.choix("auvents"))
        return 0.45, 1.5

    def x_igloo(self, x, y, z):
        self.inst("Igloo", x, y, z, FACE)
        self.inst("Pingouin", x + 0.7, y - 1.3, z, FACE)
        return 1.0, 1.1

    def x_altana(self, x, y, z):
        """Terrasse de bois vénitienne, sur pilotis, avec sa toile."""
        self.box("bois", (2.6, 2.0, 0.1), (x, y, z + 0.6))
        for dx in (-1.2, 1.2):
            for dy in (-0.9, 0.9):
                self.box("bois", (0.1, 0.1, 2.6), (x + dx, y + dy, z + 1.3))
        self.box(self.choix("auvents"), (2.7, 1.0, 0.06), (x, y + 0.5, z + 2.6))
        self._personne("Perso_Debout", x + 0.3, y - 0.2, z + 0.65, self.rng.uniform(0, 6.28))
        return 1.3, 0.7

    def x_mouettes(self, x, y, z):
        for _ in range(4):
            self.inst("Mouette", x + self.rng.uniform(-0.9, 0.9), y + self.rng.uniform(-0.9, 0.9), z, self.rng.uniform(0, 6.28))
        return 0.3, 0.5

    # ---- guirlandes, lanternes, fanions, toiles ----------------------------------
    def corde(self, p0, p1, typ, pente=0.07):
        """Une corde qui pend entre deux points et ce qu'elle porte."""
        long = math.dist(p0, p1)
        creux = lambda t: [a + (b - a) * t for a, b in zip(p0, p1)][:2] + [  # noqa: E731
            p0[2] + (p1[2] - p0[2]) * t - long * pente * 4 * t * (1 - t)]
        pts = [creux(i / 8) for i in range(9)]
        if typ == "toiles":  # bandes de toile qui font de l'ombre au souk
            a, b = self.choix("auvents"), self.choix("auvents")
            for i, (p, q) in enumerate(zip(pts, pts[1:])):
                self.barre(a if i % 2 else b, p, q, 1.7, 0.04)
            return
        for p, q in zip(pts, pts[1:]):
            self.barre("fer", p, q, 0.035)
        rot = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        pas = {"guirlande": 0.9, "lanternes": 1.5, "fanions": 0.62, "linge": 0.85, "etoiles": 2.4}[typ]
        for i in range(1, int(long / pas)):
            x, y, z = creux(i * pas / long)
            if typ == "guirlande":
                self.inst("Ampoule", x, y, z, 0.0, 1.0, lum=self.choix("neons"))
            elif typ == "lanternes":
                self.inst("Lanterne_Papier", x, y, z, 0.0, self.rng.uniform(0.8, 1.25), lum=self.choix("neons"))
            elif typ == "etoiles":
                self.inst("Etoile_Lum", x, y, z - 0.45, SE, self.rng.uniform(0.7, 1.1), lum=self.choix("neons"))
            elif typ == "fanions":
                self.inst("Fanion", x, y, z, rot, toile=self.choix("couleurs"))
            elif self.rng.random() < 0.8:
                self.inst("Linge", x, y, z, rot, self.rng.uniform(0.8, 1.15), toile=self.choix("linge"))

    def cordes(self, origines, bloc, rue):
        rng, ecart = self.rng, rue / 2 + self.t["trottoir"]
        for c in origines[1:]:
            axe = c - rue / 2
            for o in origines:
                for vertical in (True, False):
                    for cfg in self.s["cordes"]:
                        a = o + rng.uniform(3.0, 3.0 + cfg["pas"])
                        while a < o + bloc - 3.0:
                            if rng.random() < cfg["p"]:
                                pt = (lambda e, a=a: (axe + e, a)) if vertical else (lambda e, a=a: (a, axe + e))
                                # accrochée seulement entre deux immeubles
                                if self._dans(*pt(-ecart - 0.4), self.lots) and self._dans(*pt(ecart + 0.4), self.lots):
                                    z = rng.uniform(*cfg["z"])
                                    self.corde((*pt(-ecart), z), (*pt(ecart), z + rng.uniform(-0.6, 0.6)), cfg["type"])
                            a += cfg["pas"]

    # ---- fin de construction ---------------------------------------------------------
    def finir_voyage(self, origines, bloc, rue):
        if self.mer:
            self.bord_de_mer()
        if self.s["cordes"]:
            self.cordes(origines, bloc, rue)
        if self.s["geant_rue"]:  # une créature au carrefour du fond
            x, y = origines[1] - rue / 2, origines[-1] - rue / 2
            self.inst(self.s["geant_rue"], x, y, self.z_rue, FACE - 0.25)
            self.emprise(x, y, 2.4)
            self.slot_derriere(x, y, 2.4, 5.0, n=6)
        for i, v in enumerate(self.s["volants"]):  # ce qui traverse le ciel, en boucle
            n, phase = 28, i / max(1, len(self.s["volants"]))
            pts = [[round(v["r"] * 1.15 * math.cos(a), 2), round(v["r"] * 0.8 * math.sin(a), 2),
                    round(v["z"] + v.get("dz", 2.0) * math.sin(3 * a), 2)]
                   for a in (2 * math.pi * j / n for j in range(n))]
            depart = pts[int(phase * n + n * 0.4) % n]
            couleurs = {"toile": self.choix("auvents"), "b1": self.choix("couleurs"), "poil": self.choix("poils")}
            self.inst(v["modele"], *depart, 0.0, v.get("k", 1.0), **couleurs)
            self.animer(t="chemin", pts=pts, duree=v["duree"], phase=round(phase, 3))

    # ---- petites scènes ------------------------------------------------------------------
    def _rond(self, P, z, n, r, modele=None, vers_centre=True, **options):
        """n personnages en cercle de rayon r autour de P(0), tournés vers le centre."""
        x, y = P(0)
        for i in range(n):
            a = 2 * math.pi * i / n + self.rng.uniform(-0.15, 0.15)
            self.figurant((x + r * math.cos(a), y + r * math.sin(a)), z, a + (math.pi if vers_centre else 0), modele, **options)

    def s_sumo(self, P, ra, rd, z, m):
        x, y = P(0)
        self.cyl("terre_battue", 1.5, 0.12, (x, y, z), seg=16)
        for s in (1, -1):
            self.inst("Sumo", x + 0.62 * s, y, z + 0.12, 0.0 if s < 0 else math.pi, toile=self.choix("couleurs"))
        self.emprise(x, y, 1.4)
        self._rond(P, z, 9, 2.2)

    def s_yatai(self, P, ra, rd, z, m):
        self.poser("Yatai", P(0, -0.2), z, rd, r=0.9, toile=self.choix("auvents"), lum=self.choix("neons"))
        for a in (-0.6, 0.0, 0.6):
            self.figurant(P(a, 1.0), z, rd + math.pi, "Perso_Assis")
        self.figurant(P(0.1, -1.0), z, rd, "Perso_Debout", coiffe="Coiffe_Toque")

    def s_distributeurs(self, P, ra, rd, z, m):
        for i in range(self.rng.randint(2, 4)):
            self.poser("Distributeur", P(i * 0.95, -(m or 0.6) + 0.45), z, rd, r=0.35, caisse=self.choix("couleurs"))
        self.figurant(P(0.4, 0.5), z, rd + math.pi)

    def s_masques(self, P, ra, rd, z, m):
        """Carnaval : robes, tricornes, et le long bec du médecin de la peste."""
        for i, c in enumerate(("Coiffe_Masque", "Coiffe_Peste", "Coiffe_Tricorne", "Coiffe_Masque", "Coiffe_Peste")):
            self.figurant(P(-1.4 + i * 0.7, 0.25 * (i % 2)), z, rd + self.rng.uniform(-0.5, 0.5),
                          "Perso_Robe" if i % 2 == 0 else "Perso_Salue", coiffe=c, chapeau=self.choix("couleurs"))

    def s_glacier(self, P, ra, rd, z, m):
        self.poser("Glacier", P(0), z, rd, r=0.7, toile=self.choix("auvents"))
        for i in range(self.rng.randint(3, 6)):
            self.figurant(P(1.2 + i * 0.6, 0.3), z, ra + math.pi, k=0.68 if self.rng.random() < 0.5 else None)

    def s_pere_noel(self, P, ra, rd, z, m):
        self.poser("Cadeaux", P(-0.9, -0.3), z, self.rng.uniform(0, 6), r=0.5)
        self.figurant(P(0), z, ra, "Perso_Salue", k=1.15, haut="v_rouge", coiffe="Coiffe_Noel", chapeau="v_rouge")
        for i in range(self.rng.randint(4, 6)):
            self.figurant(P(1.1 + i * 0.6, self.rng.uniform(-0.1, 0.1)), z, ra + math.pi, k=0.68)

    def s_boules_neige(self, P, ra, rd, z, m):
        """Bataille de boules de neige, un bonhomme au milieu."""
        self.poser("Bonhomme_Neige", P(0), z, rd, r=0.4, toile=self.choix("auvents"))
        for a, b in ((-1.7, 0.2), (-2.1, -0.3), (1.6, 0.3), (2.2, -0.2)):
            if self.figurant(P(a, b), z, ra + (0 if a < 0 else math.pi), "Perso_Salue", k=0.72):
                x, y = P(a * 0.55, b)
                self.inst("Ballon_Foot", x, y, z + 0.9, 0.0, 0.6, toile="neige")

    def s_luge(self, P, ra, rd, z, m):
        x, y = P(0)
        if self.poser("Luge", P(0), z, ra, r=0.6):
            self._personne("Perso_Assis", x, y, z - 0.18, ra, 0.75)
        self.figurant(P(1.3), z, ra, "Perso_Marche")
        self.poser("Chien", P(2.1, 0.2), z, ra, r=0.2, poil=self.choix("poils"))

    def s_chorale(self, P, ra, rd, z, m):
        for i in range(7):
            self.figurant(P(-1.6 + i * 0.54, -0.35 * (i % 2)), z, rd, "Perso_Robe", haut="v_rouge" if i % 2 else "v_vert",
                          coiffe="Coiffe_Noel", chapeau="v_rouge")

    def s_charmeur(self, P, ra, rd, z, m):
        self.poser("Cobra", P(0, 0.4), z, rd + math.pi, r=0.3)
        self.figurant(P(0, -0.5), z, rd, "Perso_Assis", coiffe="Coiffe_Turban")
        for i in range(6):
            self.figurant(P(-1.5 + i * 0.6, 1.5 + 0.25 * (i % 2)), z, rd + math.pi)

    def s_dromadaires(self, P, ra, rd, z, m):
        for i in range(2):
            if self.poser("Dromadaire", P(i * 2.7), z, ra, r=1.0, toile=self.choix("auvents")) and i:
                x, y = P(i * 2.7 - 0.1)
                self._personne("Perso_Assis", x, y, z + 1.78, ra, coiffe="Coiffe_Turban")
        self.figurant(P(4.6, 0.2), z, ra, "Perso_Marche", coiffe="Coiffe_Turban")

    def s_epices(self, P, ra, rd, z, m):
        teintes = ["v_orange", "v_rouge", "terre", "v_vert", "jaune"]
        for i in range(3):
            b = [self.rng.choice(teintes) for _ in range(3)]
            self.poser("Tas_Epices", P(-1.5 + i * 1.5, -0.2), z, ra, r=0.65, b1=b[0], b2=b[1], b3=b[2])
        self.figurant(P(0, -0.95), z, rd, coiffe="Coiffe_Fez", chapeau="v_rouge")
        self.figurant(P(0.8, 0.9), z, rd + math.pi)

    def s_tapis(self, P, ra, rd, z, m):
        for i in range(4):
            x, y = P(-1.8 + i * 1.3, self.rng.uniform(-0.2, 0.2))
            self.inst("Tapis", x, y, z + 0.004 * i, ra + self.rng.uniform(-0.3, 0.3), 0.85, toile=self.choix("auvents"), b1=self.choix("couleurs"))
        self.figurant(P(0.3, -0.7), z, rd, "Perso_Salue", coiffe="Coiffe_Fez", chapeau="v_rouge")
        self.poser("Poteries", P(2.6, -0.2), z, 0.3, r=0.4)

    def s_samba(self, P, ra, rd, z, m):
        for i in range(6):
            self.figurant(P(-1.9 + i * 0.75, 0.2 * (i % 2)), z, rd + self.rng.uniform(-0.6, 0.6), "Perso_Salue",
                          coiffe="Coiffe_Plumes", chapeau=self.choix("couleurs"))
        x, y = P(2.8)
        self.inst("Tambour", x, y, z + 0.85, ra)
        self.figurant(P(3.2), z, ra + math.pi, "Perso_Marche")

    def s_foot(self, P, ra, rd, z, m):
        self.poser("Ballon_Foot", P(0.3, 0.2), z, r=0.15, toile="blanc")
        for a, b in ((-0.8, 0), (1.2, 0.5), (0.4, -0.7), (-1.6, 0.7), (2.1, -0.3)):
            self.figurant(P(a, b), z, self.rng.uniform(0, 6.28), "Perso_Marche", k=0.72)

    def s_garde(self, P, ra, rd, z, m):
        self.poser("Guerite", P(-1.0, -0.4), z, rd, r=0.5)
        for i in range(4):
            self.figurant(P(i * 0.8, -0.1), z, rd, "Perso_Debout", haut="v_rouge", coiffe="Coiffe_Garde")
        self.figurant(P(1.3, 0.9), z, rd + math.pi, "Perso_Salue")

    def s_the_fou(self, P, ra, rd, z, m):
        """Un thé chez les fous : théière géante, lapins et hauts-de-forme."""
        if self.poser("Theiere_Geante", P(0), z, ra, r=0.9, toile=self.choix("auvents"), b1="blanc"):
            self.slot_derriere(*P(0), 0.9, 1.6, n=2)
        for a in (-1.7, 1.7):
            self.poser("Tasse_Geante", P(a, 0.3), z, ra, r=0.45, toile=self.choix("couleurs"))
        for i, c in enumerate(("Coiffe_Lapin", "Coiffe_HautDeForme", "Coiffe_Lapin", "Coiffe_HautDeForme")):
            self.figurant(P(-1.8 + i * 1.2, -1.1 + 2.3 * (i % 2)), z, rd + math.pi * (i % 2), coiffe=c)

    def s_telephone(self, P, ra, rd, z, m):
        self.poser("Cabine_Tel", P(0, -(m or 0.6) + 0.6), z, rd, r=0.5)
        self.slot_derriere(*P(0), 0.5, 2.2, n=2)
        self.poser("Boite_Rouge", P(1.1, -(m or 0.6) + 0.5), z, rd, r=0.3)
        for i in range(3):
            self.figurant(P(-0.9 - i * 0.6, 0.0), z, ra)

    def s_clowns(self, P, ra, rd, z, m):
        for i in range(4):
            self.figurant(P(-1.2 + i * 0.8, 0.2 * (i % 2)), z, rd, "Perso_Salue" if i % 2 else "Perso_Raye",
                          coiffe="Coiffe_Clown", chapeau=self.choix("couleurs"))
        self._public(P, z, rd, 5, 1.5)

    def _public(self, P, z, rd, n, b):
        for i in range(n):
            self.figurant(P(-1.5 + i * 0.65, b + 0.25 * (i % 2)), z, rd + math.pi)

    def s_barbe_a_papa(self, P, ra, rd, z, m):
        self.poser("Barbe_A_Papa", P(0), z, rd, r=0.6, toile=self.choix("auvents"))
        for i in range(4):
            self.figurant(P(1.0 + 0.6 * i, 0.2), z, ra + math.pi, k=0.68 if i % 2 else None)

    def s_canon(self, P, ra, rd, z, m):
        """L'homme-canon : il ne reste que ses bottes."""
        self.poser("Canon", P(0), z, ra, r=0.9)
        self.figurant(P(-1.4, 0.3), z, ra, "Perso_Salue", coiffe="Coiffe_HautDeForme", haut="v_rouge")
        self._public(P, z, rd, 6, 1.4)

    def s_peche_canards(self, P, ra, rd, z, m):
        """La pêche aux canards : roses, bleus, verts, blancs… jamais jaunes."""
        if self.poser("Peche_Canards", P(0), z, ra, r=1.2, toile=self.choix("auvents")):
            x, y = P(0)
            for _ in range(3):
                a = self.rng.uniform(0, 6.28)
                self.slot("sol", x + 0.6 * math.cos(a), y + 0.6 * math.sin(a), z + 0.52)
        self._rond(P, z, 6, 1.7, k=0.72)

    # ---- places centrales ----------------------------------------------------------------
    def pagode(self, x, y, z, etages=5):
        for i in range(etages):
            c, zb = 4.0 - 0.5 * i, z + 0.4 + i * 2.55
            self.box("laque", (c, c, 1.9), (x, y, zb + 0.95))
            for d in (-c / 4, c / 4):
                self.box("fenetre_lum", (c * 0.28, 0.06, 1.0), (x + d, y - c / 2, zb + 0.95))
                self.box("fenetre_lum", (0.06, c * 0.28, 1.0), (x + c / 2, y + d, zb + 0.95))
            self.box("tuile_nuit", (c + 2.4, c + 2.4, 0.8), (x, y, zb + 2.25), haut=(0.52, 0.52))
            self.box("laque", (c + 2.5, c + 2.5, 0.1), (x, y, zb + 1.82))
        self.box("pierre", (5.4, 5.4, 0.4), (x, y, z + 0.2), emprise=True)
        self.cyl("bronze", 0.09, 3.0, (x, y, z + 0.4 + etages * 2.55), seg=8)
        for i in range(4):
            self.cyl("bronze", 0.42 - 0.07 * i, 0.08, (x, y, z + 1.0 + etages * 2.55 + i * 0.5), seg=10)

    def bassin(self, x, y, z, r, mat="eau_mer", bord="pierre"):
        self.cyl(bord, r + 0.35, 0.28, (x, y, z), seg=20)
        self.cyl(mat, r, 0.3, (x, y, z), seg=20)
        self.emprise(x, y, r + 0.1)
        for _ in range(8):
            a, d = self.rng.uniform(0, 2 * math.pi), self.rng.uniform(0.2, r - 0.3)
            self.slot("sol", x + d * math.cos(a), y + d * math.sin(a), z + 0.3)

    def square_tokyo(self, bx, by, bloc):
        cx, cy, z = self._place(bx, by, bloc, "gravier")
        self.pagode(bx + 6.0, by + bloc - 6.0, z)
        self.poser("Maneki", (bx + bloc - 6.0, by + bloc - 5.0), z, FACE, r=1.6)
        self.slot_derriere(bx + bloc - 6.0, by + bloc - 5.0, 1.6, 3.4, n=4)
        self.poser("Torii", (cx, by + 4.0), z, -math.pi / 2, r=0)
        for d in (-1.9, 1.9):
            self.emprise(cx + d, by + 4.0, 0.35)
            self.poser("Lanterne_Pierre", (cx + d * 1.6, by + 5.2), z, r=0.4)
        self.bassin(cx + 5.5, cy - 2.0, z, 2.9)
        self.inst("Pont_Rouge", cx + 5.5, cy - 2.0, z + 0.1, 0.5)
        for a in (0.6, 2.5, 4.3):
            self.inst("Carpe", cx + 5.5 + 1.7 * math.cos(a), cy - 2.0 + 1.7 * math.sin(a), z + 0.3, a, caisse="v_orange" if a > 1 else "blanc")
        for i in range(3):
            self.saynete("yatai", lambda a, b=0.0, i=i: (bx + 5.0 + a, by + 5.0 + i * 4.4 - b), 0.0, -math.pi / 2, z, None)
        self.poser("Koinobori", (cx - 2.5, cy + 4.0), z, FACE, r=0.3)
        self.saynete("sumo", lambda a, b=0.0: (cx - 3.0 + a, cy - 1.5 - b), 0.0, -math.pi / 2, z, None)
        self._animer_place(bx, by, bloc, cx, cy, z, 9, 60, rayon_libre=5.0)

    def square_venise(self, bx, by, bloc):
        cx, cy, z = self._place(bx, by, bloc, "dalles")
        tx, ty = bx + 4.5, by + bloc - 4.5  # campanile
        self.box("brique", (4.0, 4.0, 19.0), (tx, ty, z + 9.5), emprise=True)
        for d in (-1.2, 0.0, 1.2):
            self.box("brique_claire", (0.3, 0.1, 17.0), (tx + d, ty - 2.03, z + 9.0))
            self.box("brique_claire", (0.1, 0.3, 17.0), (tx + 2.03, ty + d, z + 9.0))
        self.box("pierre", (4.4, 4.4, 0.5), (tx, ty, z + 19.2))
        self.box("pierre", (3.8, 3.8, 3.0), (tx, ty, z + 20.9))
        for d in (-1.1, 0.0, 1.1):
            self.box("interieur", (0.7, 0.06, 2.1), (tx + d, ty - 1.92, z + 20.8))
            self.box("interieur", (0.06, 0.7, 2.1), (tx + 1.92, ty + d, z + 20.8))
        self.box("brique", (4.2, 4.2, 1.4), (tx, ty, z + 23.1))
        self.box("bronze", (4.0, 4.0, 5.4), (tx, ty, z + 26.5), haut=(0.03, 0.03))
        kx, ky = bx + bloc - 9.5, by + bloc - 5.0  # basilique aux cinq dômes
        self.box("pierre", (14.0, 6.0, 5.6), (kx, ky, z + 2.8), emprise=True)
        self.box("rose_venise", (14.3, 6.3, 0.5), (kx, ky, z + 5.7))
        for i in range(5):
            d = -5.4 + i * 2.7
            self.box("interieur", (1.5 if i == 2 else 1.1, 0.08, 2.9), (kx + d, ky - 3.03, z + 1.45))
            self.inst("Arc_Venise", kx + d, ky - 3.05, z + 1.5, 0.0, 1.35, toile="blanc")
            self.sph("plomb", 1.45 if i == 2 else 1.05, (kx + d, ky + (0.0 if i % 2 == 0 else 1.0), z + 6.0), (1, 1, 1.15))
            self.cyl("bronze", 0.07, 1.0, (kx + d, ky + (0.0 if i % 2 == 0 else 1.0), z + 7.0), seg=6)
        for d in (-3.2, 3.2):  # colonnes de l'embarcadère
            self.cyl("gres_rose", 0.34, 6.4, (cx + d, by + 3.6, z), seg=10, emprise=True)
            self.box("pierre", (0.95, 0.95, 0.4), (cx + d, by + 3.6, z + 6.5))
            self.inst("Chat_Aile", cx + d, by + 3.6, z + 6.7, FACE)
        self._terrasse(bx + bloc - 9.0, by + 5.5, z)
        self.saynete("masques", lambda a, b=0.0: (cx - 5.0 + a, cy - 2.0 - b), 0.0, -math.pi / 2, z, None)
        self.saynete("glacier", lambda a, b=0.0: (bx + 4.5 + a, by + 5.0 - b), 0.0, -math.pi / 2, z, None)
        self._animer_place(bx, by, bloc, cx, cy, z, 0, 95, rayon_libre=3.0)

    def sapin_geant(self, x, y, z):
        """Sapin de quatorze mètres : étages de branches enneigées, boules et étoile."""
        self.cyl("tronc", 0.5, 1.6, (x, y, z), seg=8)
        for i in range(6):
            r, zb = 4.0 - 0.58 * i, z + 1.2 + i * 1.95
            self.cyl("sapin", r, 3.0, (x, y, zb), r2=r * 0.3, seg=14)
            self.cyl("neige", r * 0.62, 1.7, (x, y, zb + 1.42), r2=r * 0.24, seg=14)
            for j in range(9 - i):
                a = 2 * math.pi * (j + 0.5 * (i % 2)) / (9 - i)
                self.inst("Boule_Noel", x + r * 0.97 * math.cos(a), y + r * 0.97 * math.sin(a), zb - 0.05, 0.0,
                          1.0, lum=self.choix("neons"))
        self.inst("Etoile_Lum", x, y, z + 14.2, SE, 2.8, lum="lum_creme")
        self.emprise(x, y, 2.6)
        self.slot_derriere(x, y, 2.6, 2.5, n=5)
        for a in range(7):
            self.poser("Cadeaux", (x + 3.2 * math.cos(a * 0.9), y + 3.2 * math.sin(a * 0.9)), z, a, r=0.5)

    def square_strasbourg(self, bx, by, bloc):
        cx, cy, z = self._place(bx, by, bloc, "neige_tassee")
        tx, ty = bx + 5.0, by + bloc - 5.0  # cathédrale à une seule flèche
        self.box("gres_rose", (5.0, 5.0, 17.0), (tx, ty, z + 8.5), emprise=True)
        self.box("gres_rose", (9.0, 5.0, 11.0), (tx + 7.0, ty + 0.4, z + 5.5), emprise=True)
        self.box("neige", (9.2, 5.4, 3.0), (tx + 7.0, ty + 0.4, z + 12.5), haut=(1, 0.05))
        self.inst("Rosace", tx, ty - 2.55, z + 9.5, 0.0, lum="v_rose")
        self.inst("Rosace", tx + 2.55, ty, z + 13.2, math.pi / 2, 0.7, lum="v_turquoise")
        for d in (-1.5, 0.0, 1.5):
            self.box("interieur", (1.0, 0.1, 3.0 if d else 4.0), (tx + d, ty - 2.52, z + (1.5 if d else 2.0)))
            for zz in (13.0, 15.0):
                self.box("interieur", (0.6, 0.08, 1.5), (tx + d, ty - 2.52, z + zz))
        for i in range(5):  # hautes fenêtres de la nef
            self.box("fenetre_lum", (0.8, 0.08, 5.0), (tx + 4.0 + i * 1.6, ty - 2.12, z + 5.5))
        for dx in (-2.2, 2.2):
            for dy in (-2.2, 2.2):
                self.box("gres_rose", (0.7, 0.7, 5.0), (tx + dx, ty + dy, z + 19.0), haut=(0.1, 0.1))
        self.box("gres_rose", (3.6, 3.6, 5.0), (tx, ty, z + 19.5))
        self.box("gres_rose", (3.4, 3.4, 11.0), (tx, ty, z + 27.5), haut=(0.04, 0.04))
        self.sapin_geant(cx + 1.0, cy + 2.5, z)
        gx, gy = bx + bloc - 7.0, by + 7.0  # patinoire
        self.cyl("bois", 5.0, 0.5, (gx, gy, z), seg=24)
        self.cyl("glace", 4.7, 0.52, (gx, gy, z), seg=24)
        self.emprise(gx, gy, 4.9)
        for i in range(11):
            a, d = self.rng.uniform(0, 6.28), self.rng.uniform(0.8, 4.1)
            self._personne(self.rng.choice(["Perso_Marche", "Perso_Salue", "Perso_Robe"]), gx + d * math.cos(a), gy + d * math.sin(a),
                           z + 0.52, a + math.pi / 2, 0.72 if i % 3 == 0 else 1.0)
        self.inst("Pingouin", gx + 1.2, gy - 2.0, z + 0.52, FACE)
        for i in range(10):
            a, d = i * 0.63, self.rng.uniform(1.0, 4.2)
            self.slot("sol", gx + d * math.cos(a), gy + d * math.sin(a), z + 0.52)
        for i in range(10):  # chalets : une rangée au sud, une à l'ouest, une devant la nef
            x, y, rot = ((bx + 4.5 + i * 3.6, by + 4.0, -math.pi / 2) if i < 4 else
                         (bx + 4.5, by + 8.5 + (i - 4) * 3.6, 0.0) if i < 7 else
                         (bx + bloc - 4.0 - (i - 7) * 3.8, by + bloc - 11.0, -math.pi / 2))
            if self.poser("Chalet", (x, y), z, rot, r=1.4, toile=self.choix("auvents"), lum=self.choix("neons")):
                self._personne("Perso_Buste", x, y, z + 0.75, rot, coiffe="Coiffe_Noel", chapeau="v_rouge")
                self.slot_derriere(x, y, 1.4, 2.0, n=3)
        if self.poser("Traineau", (cx - 5.5, cy + 0.5), z, math.pi, r=1.2):
            self._personne("Perso_Assis", cx - 5.3, cy + 0.5, z + 0.25, math.pi, 1.1, haut="v_rouge", coiffe="Coiffe_Noel", chapeau="v_rouge")
            for i in range(2):
                self.poser("Renne", (cx - 8.0 - i * 1.6, cy + 0.5), z, math.pi, r=0.6)
        self._animer_place(bx, by, bloc, cx, cy, z, 5, 85, rayon_libre=6.0)

    def square_marrakech(self, bx, by, bloc):
        cx, cy, z = self._place(bx, by, bloc, "terre_battue")
        tx, ty = bx + 4.0, by + bloc - 4.0  # minaret
        self.box("ocre_minaret", (4.0, 4.0, 15.0), (tx, ty, z + 7.5), emprise=True)
        for zz in (4.0, 8.5):
            self.box("interieur", (0.8, 0.08, 1.8), (tx, ty - 2.02, z + zz))
            self.box("interieur", (0.08, 0.8, 1.8), (tx + 2.02, ty, z + zz))
            self.inst("Arc_Maure", tx, ty - 2.02, z + zz - 0.9, 0.0, toile="blanc")
            self.inst("Arc_Maure", tx + 2.02, ty, z + zz - 0.9, math.pi / 2, toile="blanc")
        self.box("zellige", (4.1, 4.1, 1.2), (tx, ty, z + 13.4))
        for i in range(4):
            for dx, dy in ((-1.6 + i * 1.07, -1.85), (1.85, -1.6 + i * 1.07)):
                self.box("ocre_minaret", (0.6, 0.6, 0.8), (tx + dx, ty + dy, z + 15.4), haut=(0.5, 0.5))
        self.box("ocre_minaret", (1.9, 1.9, 3.4), (tx, ty, z + 16.7))
        self.sph("zellige", 1.0, (tx, ty, z + 18.6), (1, 1, 0.9))
        for i, r in enumerate((0.34, 0.26, 0.18)):
            self.sph("bronze", r, (tx, ty, z + 19.7 + i * 0.55))
        for i in range(6):
            self.etal(bx + bloc - 3.6 - (i % 3) * 3.6, by + 3.6 + (i // 3) * 4.2, z, True)
        for x, y in ((bx + bloc - 3.5, cy + 3.5), (bx + bloc - 3.5, cy + 6.5)):
            self.poser("Etal_Lampes", (x, y), z, -math.pi / 2, r=0.9, toile=self.choix("auvents"))
            self.slot_derriere(x, y, 0.9, 0.9, n=2)
        for nom, dx, dy in (("charmeur", -4.0, -3.5), ("epices", 2.5, 1.5), ("dromadaires", -3.0, 4.0), ("tapis", -4.5, -7.5)):
            self.saynete(nom, lambda a, b=0.0, dx=dx, dy=dy: (cx + dx + a, cy + dy - b), 0.0, -math.pi / 2, z, None)
        self._animer_place(bx, by, bloc, cx, cy, z, 4, 70, rayon_libre=3.0)

    def square_rio(self, bx, by, bloc):
        """Défilé de carnaval : un char, des plumes et des tambours."""
        cx, cy, z = self._place(bx, by, bloc, "mosaique")
        self.poser("Char_Carnaval", (cx + 0.5, cy + 1.5), z, FACE + 0.35, r=2.6, toile="v_rose", b1="v_turquoise", b2="v_violet")
        self.slot_derriere(cx + 0.5, cy + 1.5, 2.4, 3.0, n=6)
        for i in range(3):
            self.saynete("samba", lambda a, b=0.0, i=i: (cx - 3.0 + i * 1.2 + a, by + 3.6 + i * 2.2 - b), 0.0, -math.pi / 2, z, None)
        for i in range(8):
            self.figurant((bx + 3.4 + (i % 2) * 0.9, cy - 3.0 + (i // 2) * 1.3), z, 0.0, "Perso_Marche", haut="blanc",
                          coiffe="Coiffe_Canotier")
        self.saynete("foot", lambda a, b=0.0: (bx + bloc - 5.0 + a, by + bloc - 5.0 - b), 0.0, -math.pi / 2, z, None)
        x, y = cx, cy - 1.8
        self.inst("Confettis", x, y, z + 0.01, 0.0, 1.8)
        self._animer_place(bx, by, bloc, cx, cy, z, 6, 75, rayon_libre=5.0)

    def place_morro(self, bx, by, bloc):
        """Le morro : gros rocher boisé, maisons en gradins et statue d'un canard aux ailes ouvertes."""
        rng = self.rng
        cx, cy, z = self._place(bx, by, bloc, "herbe")
        rx, ry = bx + bloc * 0.40, by + bloc * 0.62
        self.inst("Morro", rx, ry, z, 0.0, bloc / 24)
        self.emprise(rx, ry, bloc * 0.3)
        self.inst("Statue_Canard", rx, ry, z + bloc / 24 * 17.6, FACE, 1.5)
        for rang in range(4):  # quatre terrasses de maisons, du bas vers le rocher
            zb, y = z + rang * 2.3, by + 3.0 + rang * 2.7
            x = bx + 2.4
            while x < bx + bloc - 3.2:
                lx, ly, h = rng.uniform(2.4, 3.4), 2.5, 2.3 + rng.uniform(0.0, 0.7)
                if rang and rng.random() < 0.12:
                    x += lx
                    continue
                mur = self.choix("murs")
                self.box(mur, (lx - 0.12, ly, zb + h - z), (x + lx / 2, y, z + (zb + h - z) / 2), emprise=True)
                self.box("interieur", (0.6, 0.06, 0.7), (x + lx * 0.3, y - ly / 2, zb + 1.3))
                self.box("porte", (0.7, 0.06, 1.6), (x + lx * 0.72, y - ly / 2, zb + 0.85))
                self.box("interieur", (0.06, 0.7, 0.7), (x + lx - 0.06, y, zb + 1.3))
                self.lots.append([x, y - ly / 2, x + lx, y + ly / 2])
                for _ in range(2):
                    self.slot("toit", x + rng.uniform(0.4, lx - 0.4), y + rng.uniform(-0.8, 0.8), zb + h)
                if rng.random() < 0.55:
                    self.extra_toit(rng.choice(["caisse_eau", "antenne", "parabole", "chat"]), x + lx * 0.65, y + 0.3, zb + h)
                x += lx
        for i in range(9):  # arbres sur les pentes
            a = rng.uniform(-0.4, 1.9)
            d = bloc * rng.uniform(0.33, 0.42)
            px, py = rx + d * math.cos(a), ry + d * math.sin(a)
            if bx + 2 < px < bx + bloc - 2 and by + 13 < py < by + bloc - 2 and self.libre(px, py):
                self.arbre(px, py, z)
        self.foule(16, lambda: (rng.uniform(bx + 1, bx + bloc - 1), rng.uniform(by + 0.4, by + 1.6)))
        for _ in range(60):
            self.slot_sol(rng.uniform(bx + 0.5, bx + bloc - 0.5), rng.uniform(by + 0.5, by + bloc - 0.5))
        # téléphérique : du sommet au bord est de la carte
        p0, p1 = (rx + 2.0, ry, z + bloc / 24 * 17.0), (self.demi - 4.0, ry + 1.0, 17.0)
        self.box("metal", (0.5, 0.5, p1[2]), (p1[0], p1[1], p1[2] / 2))
        self.barre("fer", p0, p1, 0.06)
        for phase in (0.0, 0.5):
            aller = [[p0[i] + (p1[i] - p0[i]) * t for i in range(3)] for t in (0.04, 0.35, 0.65, 0.96)]
            pts = [[round(c, 2) for c in p] for p in aller + aller[-2:0:-1]]
            self.inst("Telepherique", *pts[0 if not phase else 3], 0.0, caisse=self.choix("couleurs"))
            self.animer(t="chemin", pts=pts, duree=60, phase=phase, fixe=True)

    def square_londres(self, bx, by, bloc):
        cx, cy, z = self._place(bx, by, bloc, "herbe")
        tx, ty = bx + 4.5, by + bloc - 4.5  # la tour de l'horloge
        self.box("calcaire", (4.0, 4.0, 19.0), (tx, ty, z + 9.5), emprise=True)
        for d in (-1.4, -0.7, 0.0, 0.7, 1.4):
            self.box("pierre", (0.18, 0.1, 13.5), (tx + d, ty - 2.03, z + 7.0))
            self.box("pierre", (0.1, 0.18, 13.5), (tx + 2.03, ty + d, z + 7.0))
        self.box("calcaire", (4.7, 4.7, 4.4), (tx, ty, z + 17.4))
        self.box("ardoise", (5.0, 5.0, 0.3), (tx, ty, z + 19.8))
        for face in (0.0, math.pi / 2):  # cadrans : neuf heures dix
            c, s = math.cos(face), math.sin(face)
            pt = lambda a, o, c=c, s=s: (tx + a * c + o * s, ty + a * s - o * c)  # noqa: E731
            n = (s, -c, 0.0)
            self.box("fenetre_lum", (3.2, 0.1, 3.2) if not face else (0.1, 3.2, 3.2), (*pt(0, 2.38), z + 17.4))
            self.barre("fer", (*pt(0, 2.46), z + 17.4), (*pt(-0.9, 2.46), z + 17.9), 0.16, 0.05, n)
            self.barre("fer", (*pt(0, 2.46), z + 17.4), (*pt(1.2, 2.46), z + 18.0), 0.1, 0.05, n)
            for i in range(12):
                a = i * math.pi / 6
                self.box("fer", (0.14, 0.06, 0.14) if not face else (0.06, 0.14, 0.14), (*pt(1.4 * math.cos(a), 2.45), z + 17.4 + 1.4 * math.sin(a)))
        self.box("ardoise", (4.6, 4.6, 2.6), (tx, ty, z + 21.2), haut=(0.55, 0.55))
        self.box("calcaire", (2.4, 2.4, 1.4), (tx, ty, z + 23.0))
        self.box("ardoise", (2.8, 2.8, 5.0), (tx, ty, z + 26.2), haut=(0.03, 0.03))
        self.saynete("the_fou", lambda a, b=0.0: (cx + 5.0 + a, cy - 3.5 - b), 0.0, -math.pi / 2, z, None)
        self.saynete("garde", lambda a, b=0.0: (bx + 5.0 + a, by + 5.0 - b), 0.0, -math.pi / 2, z, None)
        self.saynete("telephone", lambda a, b=0.0: (cx + 2.0 + a, cy + 9.0 - b), 0.0, -math.pi / 2, z, None)
        self.cyl("pierre", 0.45, 9.0, (cx - 1.0, cy + 2.0, z + 1.0), seg=10)  # colonne ; un pigeon en guise d'amiral
        self.box("pierre", (2.2, 2.2, 1.0), (cx - 1.0, cy + 2.0, z + 0.5), emprise=True)
        self.box("pierre", (1.2, 1.2, 0.3), (cx - 1.0, cy + 2.0, z + 10.1))
        self.inst("Pigeon", cx - 1.0, cy + 2.0, z + 10.25, FACE, 7.0)
        self.slot_derriere(cx - 1.0, cy + 2.0, 1.1, 1.0, n=4)
        self.bassin(bx + bloc - 6.0, by + bloc - 6.0, z, 3.0)
        for dx, dy, le_long in ((-6.5, -4.0, True), (0.5, -8.5, True), (-9.0, 1.5, False), (10.5, 1.0, False)):
            self.haie(cx + dx, cy + dy, 5.0, le_long)
        for i in range(5):
            self.poser("Corgi", (cx - 5.0 + i * 0.7, cy - 6.5 + 0.3 * (i % 2)), z, 0.2, r=0.2)
        self.poser("Renard", (cx + 9.0, cy - 9.0), z, 2.0, r=0.3)
        self._animer_place(bx, by, bloc, cx, cy, z, 9, 55, rayon_libre=5.0)

    # ---- fête foraine : un îlot par attraction --------------------------------------------
    def stand(self, x, y, z, rot):
        if self.poser("Stand_Foire", (x, y), z, rot, r=1.5, toile=self.choix("auvents"), b1=self.choix("couleurs"), b2=self.choix("couleurs"),
                      lum=self.choix("neons")):
            self._personne("Perso_Buste", x, y, z + 0.55, rot, coiffe="Coiffe_Canotier")
            self.slot_derriere(x, y, 1.5, 2.2, n=3)

    def mats(self, bx, by, bloc, z):
        """Mâts aux quatre coins et au centre des côtés, reliés par des guirlandes d'ampoules."""
        m, h = 2.2, 5.2
        coins = [(bx + m, by + m), (bx + bloc - m, by + m), (bx + bloc - m, by + bloc - m), (bx + m, by + bloc - m)]
        for (x0, y0), (x1, y1) in zip(coins, coins[1:] + coins[:1]):
            self.cyl("fer", 0.07, h, (x0, y0, z), seg=8)
            self.emprise(x0, y0, 0.15)
            self.corde((x0, y0, z + h), (x1, y1, z + h), "guirlande", 0.05)

    def square_luna(self, bx, by, bloc):
        """Carrousel, pêche aux canards et stands."""
        cx, cy, z = self._place(bx, by, bloc, "sable_foire")
        self.inst("Carrousel_Base", cx, cy + 1.0, z)
        self.inst("Carrousel_Tournant", cx, cy + 1.0, z, toile="v_rouge", b1="v_turquoise", b2="v_rose")
        self.animer(t="tourne", axe=[0, 0, 1], v=0.35)
        self.emprise(cx, cy + 1.0, 4.0)
        self.slot_derriere(cx, cy + 1.0, 4.0, 3.0, n=8)
        for i in range(4):
            self.stand(bx + 4.5 + i * 6.8, by + bloc - 4.0, z, -math.pi / 2)
        for i in range(3):
            self.stand(bx + 4.0, by + 6.0 + i * 5.6, z, 0.0)
        self.saynete("peche_canards", lambda a, b=0.0: (bx + bloc - 7.0 + a, by + 7.0 - b), 0.0, -math.pi / 2, z, None)
        self.saynete("barbe_a_papa", lambda a, b=0.0: (bx + 8.0 + a, by + 4.5 - b), 0.0, -math.pi / 2, z, None)
        self.mats(bx, by, bloc, z)
        self._animer_place(bx, by, bloc, cx, cy, z, 3, 95, rayon_libre=6.5)

    def place_roue(self, bx, by, bloc):
        """La grande roue : elle tourne, ses nacelles restent droites."""
        cx, cy, z = self._place(bx, by, bloc, "sable_foire")
        rx, ry, axe, r = cx - 1.0, cy + 2.0, z + 13.0, 11.0
        self.inst("Roue_Pied", rx, ry, z, SE)
        self.emprise(rx, ry, 3.6)
        self.inst("Roue_Tournante", rx, ry, axe, SE)
        c, s = math.cos(SE), math.sin(SE)
        self.animer(t="tourne", axe=[0, 1, 0], v=0.12)
        for i in range(12):
            a = 2 * math.pi * i / 12
            self.inst("Nacelle", rx + r * math.cos(a) * c, ry + r * math.cos(a) * s, axe + r * math.sin(a), SE,
                      caisse=self.s["couleurs"][i % len(self.s["couleurs"])])
            self.animer(t="orbite", centre=[round(rx, 3), round(ry, 3), round(axe, 3)], plan=round(SE, 4), r=r, phase=round(a, 4), v=-0.12)
        for i in range(3):
            self.stand(bx + 5.0 + i * 8.0, by + 4.0, z, -math.pi / 2)
        for nom, dx, dy in (("clowns", 8.0, -6.0), ("ballons", -9.0, -5.0)):
            self.saynete(nom, lambda a, b=0.0, dx=dx, dy=dy: (cx + dx + a, cy + dy - b), 0.0, -math.pi / 2, z, None)
        self.mats(bx, by, bloc, z)
        self._animer_place(bx, by, bloc, cx, cy, z, 3, 60, rayon_libre=5.0)

    def place_chapiteau(self, bx, by, bloc):
        cx, cy, z = self._place(bx, by, bloc, "sable_foire")
        self.inst("Chapiteau", cx - 1.5, cy + 2.5, z, FACE, toile="v_rouge")
        self.emprise(cx - 1.5, cy + 2.5, 7.4)
        self.slot_derriere(cx - 1.5, cy + 2.5, 7.4, 4.0, n=4)
        if self.poser("Elephant", (bx + bloc - 5.0, by + 6.0), z, FACE, r=1.6, toile="v_violet"):
            self._personne("Perso_Salue", bx + bloc - 5.1, by + 6.1, z + 2.62, FACE, coiffe="Coiffe_Clown", chapeau="v_rouge")
        self.saynete("canon", lambda a, b=0.0: (bx + 6.0 + a, by + 4.5 - b), 0.0, -math.pi / 2, z, None)
        self.mats(bx, by, bloc, z)
        self._animer_place(bx, by, bloc, cx, cy, z, 2, 60, rayon_libre=8.0)

    def place_autos(self, bx, by, bloc):
        """Autos tamponneuses sous leur toit d'ampoules, sans murs : on voit tout."""
        rng = self.rng
        cx, cy, z = self._place(bx, by, bloc, "sable_foire")
        px, py, lx, ly = cx + 1.0, cy + 2.5, 15.0, 11.0
        self.box("piste", (lx, ly, 0.3), (px, py, z + 0.15))
        for taille, dx, dy in (((lx + 0.5, 0.25, 0.4), 0, -ly / 2), ((lx + 0.5, 0.25, 0.4), 0, ly / 2),
                               ((0.25, ly + 0.5, 0.4), -lx / 2, 0), ((0.25, ly + 0.5, 0.4), lx / 2, 0)):
            self.box("v_rouge", taille, (px + dx, py + dy, z + 0.4))
        self.emprise(px, py, lx / 2 + 0.2, ly / 2 + 0.2)
        autos = []
        for _ in range(60):
            x, y = px + rng.uniform(-6.3, 6.3), py + rng.uniform(-4.3, 4.3)
            if len(autos) < 11 and all(math.dist((x, y), a) > 2.2 for a in autos):
                autos.append((x, y))
                rot = rng.uniform(0, 6.28)
                self.inst("Auto_Tampon", x, y, z + 0.3, rot, caisse="jaune" if len(autos) % 4 == 0 else self.choix("couleurs"))
                self._personne("Perso_Assis", x - 0.15 * math.cos(rot), y - 0.15 * math.sin(rot), z + 0.2, rot, rng.choice([0.72, 0.9]))
                for _ in range(2):
                    qx, qy = self._derriere(x, y, 0.7, 1.0)
                    if abs(qx - px) < 6.8 and abs(qy - py) < 4.8:
                        self.slot("sol", qx, qy, z + 0.3)
        for dx in (-lx / 2, 0.0, lx / 2):
            for dy in (-ly / 2, ly / 2):
                self.cyl("metal", 0.09, 4.4, (px + dx, py + dy, z), seg=8)
        for dy in (-ly / 2, ly / 2):
            self.corde((px - lx / 2, py + dy, z + 4.4), (px + lx / 2, py + dy, z + 4.4), "guirlande", 0.02)
        self.box("v_violet", (lx + 0.8, 0.3, 0.9), (px, py + ly / 2, z + 4.6))
        for i in range(4):
            self.stand(bx + 4.5 + i * 6.8, by + 3.8, z, -math.pi / 2)
        self._animer_place(bx, by, bloc, cx, cy, z, 2, 65, rayon_libre=6.0)

    def place_foire(self, bx, by, bloc):
        """Îlot ouvert : stands et buvettes, sous les montagnes russes s'il y en a."""
        cx, cy, z = self._place(bx, by, bloc, "sable_foire")
        for i in range(4):
            self.stand(bx + 4.5 + i * 6.8, by + 4.0, z, -math.pi / 2)
        self._terrasse(cx - 3.0, cy - 4.0, z)
        self.saynete("clowns", lambda a, b=0.0: (cx + 8.0 + a, cy - 3.0 - b), 0.0, -math.pi / 2, z, None)
        self.poser("Lapin_Geant", (bx + 6.0, cy - 1.0), z, FACE, r=1.3, toile="v_rose")
        self._animer_place(bx, by, bloc, cx, cy, z, 3, 60, rayon_libre=4.0)
        if self.s["montagnes"] and not getattr(self, "_rails", False):
            self._rails = True
            self.montagnes_russes(*self.s["montagnes"])

    def montagnes_russes(self, cx, cy, rx, ry):
        """Un circuit fermé au-dessus des îlots du fond, et son train."""
        n = 88
        lim = lambda v: max(-self.demi + 1.5, min(self.demi - 1.5, v))  # noqa: E731
        pts = []
        for i in range(n):
            u = 2 * math.pi * i / n
            r = 1 + 0.16 * math.sin(3 * u)
            pts.append((lim(cx + rx * r * math.cos(u)), lim(cy + ry * r * math.sin(u)),
                        10.5 + 4.6 * math.sin(2 * u + 0.9) + 2.2 * math.sin(5 * u)))
        for i, p in enumerate(pts):
            q = pts[(i + 1) % n]
            dx, dy = q[0] - p[0], q[1] - p[1]
            l = math.hypot(dx, dy)
            nx, ny = -dy / l * 0.5, dx / l * 0.5
            for s in (1, -1):
                self.barre("v_rouge", (p[0] + s * nx, p[1] + s * ny, p[2]), (q[0] + s * nx, q[1] + s * ny, q[2]), 0.13)
            self.barre("blanc", (p[0] - nx * 1.1, p[1] - ny * 1.1, p[2] - 0.08), (p[0] + nx * 1.1, p[1] + ny * 1.1, p[2] - 0.08), 0.12)
            if i % 4 == 0 and not self._dans(p[0], p[1], self.lots, 0.4):
                for s in (1, -1):
                    pied = (lim(p[0] + s * nx * 3.4), lim(p[1] + s * ny * 3.4), 0.1)
                    self.barre("blanc", pied, (p[0] + s * nx, p[1] + s * ny, p[2] - 0.1), 0.14)
                    self.emprise(pied[0], pied[1], 0.12)
                self.barre("blanc", (p[0] - nx * 2.2, p[1] - ny * 2.2, p[2] * 0.5), (p[0] + nx * 2.2, p[1] + ny * 2.2, p[2] * 0.5), 0.1)
        chemin = [[round(c, 2) for c in p] for p in pts]
        for i in range(5):
            phase = 0.30 - i * 0.0135
            x, y, z = pts[int(phase * n)]
            self.inst("Wagonnet", x, y, z + 0.1, 0.0, caisse="v_bleu" if i % 2 else "v_violet")
            self.animer(t="chemin", pts=chemin, duree=26, phase=round(phase, 4), allure="chute")
