"""Les briques des villes « voyage » (voyage.py), l'ambiance et les fichiers produits."""
import copy
import json
import os
import struct
import unittest

from ambiance import ambiance
from citygen.layout import KIT, KIT_BASE, ThemeInvalide, charger_theme, make_layout, valider_ambiance, villes
from citygen.placement import LEURRES
from citygen.voyage import KIT_VOYAGE

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ANCIENNES = {"paris", "new_york", "lille", "delhi"}
NOUVELLES = [v for v in villes() if v not in ANCIENNES]
PLANS = {v: make_layout(charger_theme(v)) for v in NOUVELLES}


def noeuds_glb(chemin):
    with open(chemin, "rb") as f:
        entete = f.read(20)
        return {n["name"] for n in json.loads(f.read(struct.unpack("<I", entete[12:16])[0]))["nodes"]}


class TestVoyage(unittest.TestCase):
    def test_sept_nouvelles_villes(self):
        self.assertEqual(set(NOUVELLES), {"tokyo", "venise", "strasbourg", "marrakech", "rio", "londres", "luna_park"})

    def test_les_deux_kits_sont_disjoints(self):
        self.assertFalse(KIT_BASE & set(KIT_VOYAGE))
        self.assertEqual(KIT, KIT_BASE | set(KIT_VOYAGE))

    def test_les_quatre_premieres_villes_n_utilisent_que_le_kit_commun(self):
        # sinon elles chargeraient un second kit, et leurs canards auraient bougé
        for v in ANCIENNES:
            t = charger_theme(v)
            self.assertEqual(t["mesure"], "exacte", v)
            self.assertFalse(t.get("leurres_plus"), v)
            self.assertFalse(t["style"]["aveugles"], v)

    def test_meme_graine_meme_plan(self):
        for v in ("tokyo", "luna_park"):
            self.assertEqual(make_layout(charger_theme(v)), PLANS[v])

    def test_animations_bien_formees(self):
        vues = set()
        for v, plan in PLANS.items():
            for a in (i["anim"] for i in plan["insts"] if i.get("anim")):
                vues.add(a["t"])
                if a["t"] == "tourne":
                    self.assertAlmostEqual(sum(x * x for x in a["axe"]), 1, places=5)
                elif a["t"] == "orbite":
                    self.assertGreater(a["centre"][2], a["r"], f"{v} : la nacelle touche le sol")
                else:
                    self.assertEqual(a["t"], "chemin", v)
                    self.assertGreaterEqual(len(a["pts"]), 3, v)
                    self.assertGreater(a["duree"], 5, v)
        self.assertEqual(vues, {"tourne", "orbite", "chemin"})

    def test_les_emplacements_dans_l_eau_flottent(self):
        for v in ("venise", "rio"):
            z = [s["pos"][2] for s in PLANS[v]["slots"] if s["lieu"] == "eau"]
            self.assertGreater(len(z), 100, v)
            self.assertLess(max(z), 0, v)
            self.assertGreater(min(z), -1.2, v)

    def test_les_leurres_propres_existent(self):
        for v in NOUVELLES:
            plus = charger_theme(v)["leurres_plus"]
            for types in plus.values():
                self.assertLessEqual(set(types), set(LEURRES), v)

    def test_murs_aveugles_sans_toucher_au_tirage(self):
        t = charger_theme("tokyo")
        t["style"]["aveugles"] = 0
        self.assertEqual(make_layout(t)["slots"], PLANS["tokyo"]["slots"])


class TestAmbiance(unittest.TestCase):
    def test_ambiance_a_jour_dans_les_fichiers(self):
        for v in villes():
            with open(os.path.join(ROOT, "assets", "scenes", v, "ambiance.json"), encoding="utf8") as f:
                self.assertEqual(json.load(f), ambiance(charger_theme(v)), f"{v} : relancer python blender/ambiance.py")

    def test_une_ambiance_fausse_donne_un_message_clair(self):
        t = copy.deepcopy(charger_theme("tokyo"))
        t["ambiance"].update(fenetres=["#FFD21E"], meteo="grele", nuit=3)
        with self.assertRaises(ThemeInvalide) as ctx:
            valider_ambiance(t)
        for mot in ("trop jaune", "grele", "nuit"):
            self.assertIn(mot, str(ctx.exception))


class TestFichiers(unittest.TestCase):
    def test_chaque_modele_place_existe_dans_un_kit(self):
        commun = noeuds_glb(os.path.join(ROOT, "assets", "kit.glb"))
        self.assertEqual(commun, set(KIT_BASE))
        props = noeuds_glb(os.path.join(ROOT, "assets", "props.glb"))
        for v in villes():
            dossier = os.path.join(ROOT, "assets", "scenes", v)
            with open(os.path.join(dossier, "decor.json"), encoding="utf8") as f:
                decor = json.load(f)
            propre = noeuds_glb(os.path.join(dossier, "kit.glb")) if decor.get("kit") else set()
            self.assertLessEqual({i["type"] for i in decor["instances"]}, commun | propre, v)
            with open(os.path.join(dossier, "placements.json"), encoding="utf8") as f:
                self.assertLessEqual({o["type"] for o in json.load(f)["objets"]}, props, v)


if __name__ == "__main__":
    unittest.main()
