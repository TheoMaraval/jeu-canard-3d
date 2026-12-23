"""Écrit assets/scenes/<ville>/ambiance.json : ciel, lumière, météo, nuit, socle.

    python blender/ambiance.py            # toutes les villes (instantané, sans Blender)
    python blender/ambiance.py tokyo      # une ville

Rien ici ne touche au plan : on peut changer theme["ambiance"] autant qu'on veut sans déplacer
un canard ni augmenter la `version`. Clés : voir docs/02-ajouter-une-ville.md.

L'ambiance s'applique de la même façon aux canards et aux leurres : c'est une règle du jeu.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender"))

from citygen.layout import charger_theme, valider_ambiance, villes  # noqa: E402


def ambiance(theme):
    """Ambiance d'une ville, plus ce que l'app doit savoir de l'eau pour dessiner le socle."""
    valider_ambiance(theme)
    a = dict(theme["ambiance"])
    if theme["style"]["chaussee"] == "canal":
        a["eau"] = "canal"
    elif theme.get("mer"):
        a["eau"] = theme["mer"]["largeur"]
    # motifs dessinés par l'app (app/src/matieres.js) : enduit sur les façades, sauf la brique
    a["matieres"] = {m: "enduit" for m in theme["style"]["murs"] if not m.startswith("brique")}
    a["matieres"].update(theme["ambiance"].get("matieres", {}))
    return a


def ecrire(ville):
    dossier = os.path.join(ROOT, "assets", "scenes", ville)
    os.makedirs(dossier, exist_ok=True)
    with open(os.path.join(dossier, "ambiance.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(ambiance(charger_theme(ville)), f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    for v in sys.argv[1:] or villes():
        ecrire(v)
        print("ambiance", v)
