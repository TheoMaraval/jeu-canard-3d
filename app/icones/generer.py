"""Icônes de l'application (écran d'accueil du téléphone, onglet du navigateur).

Le canard est celui de `<symbol id="canard">` dans index.html, posé sur l'eau. Chrome (ou Edge)
le dessine en grand, Pillow le réduit. À relancer seulement si le dessin change :

    python app/icones/generer.py

Écrit dans assets/icones/ (Vite copie assets/ à la racine du site). Le manifeste
assets/icones/manifest.webmanifest est écrit à la main.
"""
import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

SORTIE = Path(__file__).resolve().parents[2] / 'assets' / 'icones'
NAVIGATEURS = [
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome', '/usr/bin/chromium',
]
COTE = 1024
ENCRE = '#1c1b22'
JAUNE = '#FFD21E'

# même tracé que la mascotte ; trait un peu plus épais et bec plus grand : l'icône est vue à 1 cm
CANARD = f'''
<g stroke="{ENCRE}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round">
  <path d="M18 58c-9-2-13-14-8-17 4 7 10 7 15 4" fill="{JAUNE}"/>
  <path d="M20 60c0-17 16-26 38-26 9 0 15 2 20 6 14 1 26 9 26 21 0 17-19 27-44 27-23 0-40-10-40-28z" fill="{JAUNE}"/>
  <path d="M38 62c8 8 22 9 32 3" fill="none" stroke-width="4.5"/>
  <circle cx="76" cy="30" r="20" fill="{JAUNE}"/>
  <path d="M92 28c9-3 21-1 23 5-3 7-15 9-24 5z" fill="#FF7A00"/>
</g>
<circle cx="82" cy="25" r="4.8" fill="{ENCRE}"/>
<circle cx="83.6" cy="23.4" r="1.6" fill="#fff"/>
<path d="M66 18c3-3 8-4 12-2" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" opacity=".8"/>
'''


def rayons():
    """Rayons de BD derrière le canard."""
    traces = []
    for i in range(0, 24, 2):
        a, b = (math.tau * k / 24 for k in (i, i + 1))
        traces.append(f'M512 500L{512 + 900 * math.cos(a):.0f} {500 + 900 * math.sin(a):.0f}'
                      f'L{512 + 900 * math.cos(b):.0f} {500 + 900 * math.sin(b):.0f}Z')
    return f'<path d="{"".join(traces)}" fill="#fff" opacity=".22"/>'


def vague(y, creux, pas, decalage):
    d = f'M{-200 + decalage} {y}'
    for _ in range(12):
        d += f'q{pas / 2} {creux} {pas} 0'
    return d + 'V1100H-200Z'


def icone(echelle):
    """@param echelle taille du canard ; 0,78 pour l'icône qu'Android découpe en rond."""
    k = 7.5 * echelle
    eau = 512 + 258 * echelle
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="{COTE}" height="{COTE}">
<rect width="1024" height="1024" fill="#6cc3ee"/>{rayons()}
<g transform="translate(512 {512 + 40 * echelle}) scale({k}) translate(-61 -50)">{CANARD}</g>
<path d="{vague(eau, 62 * echelle, 200 * echelle, 0)}" fill="#2f86d6" stroke="{ENCRE}" stroke-width="{34 * echelle}" stroke-linejoin="round"/>
<path d="{vague(eau + 112 * echelle, 50 * echelle, 200 * echelle, -100 * echelle)}" fill="#fff" opacity=".28"/>
</svg>'''


def dessiner(navigateur, svg, dossier):
    page, image = dossier / 'icone.html', dossier / 'icone.png'
    page.write_text(f'<!doctype html><meta charset="utf-8"><style>html,body{{margin:0}}svg{{display:block}}</style>{svg}', encoding='utf8')
    image.unlink(missing_ok=True)
    subprocess.run([navigateur, '--headless=new', '--no-first-run', f'--user-data-dir={dossier / "profil"}',
                    '--hide-scrollbars', '--force-device-scale-factor=1', f'--window-size={COTE},{COTE}',
                    f'--screenshot={image}', page.as_uri()], check=True, capture_output=True, timeout=60)
    with Image.open(image) as i:
        return i.convert('RGB')


def main():
    navigateur = next(n for n in NAVIGATEURS if Path(n).exists())
    SORTIE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        pleine = dessiner(navigateur, icone(1), Path(t))
        masque = dessiner(navigateur, icone(0.78), Path(t))
    for nom, image, cote in [('icone-180', pleine, 180), ('icone-192', pleine, 192), ('icone-512', pleine, 512),
                             ('icone-masque-192', masque, 192), ('icone-masque-512', masque, 512), ('icone-48', pleine, 48)]:
        image.resize((cote, cote), Image.LANCZOS).save(SORTIE / f'{nom}.png', optimize=True)
    (SORTIE / 'favicon.svg').write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -9 120 116">{CANARD}</svg>\n', encoding='utf8', newline='\n')
    for f in sorted(SORTIE.iterdir()):
        print(f'{f.name:24} {f.stat().st_size / 1024:.1f} ko')


if __name__ == '__main__':
    main()
