// Affichage du classement : panneau (toutes les villes, ou une seule) et encart de l'écran de fin.
// La logique (ordre, rangs, stockage) est dans classement.js.
import { SANS_NOM, ordinal, texteRang } from './classement.js';
import { $, chrono, element, pourcent } from './hud.js';

const TOUTES = '';
let tri = 'temps'; // gardé d'une ouverture à l'autre

const jour = (ms) => {
  const d = new Date(ms);
  return `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}`;
};

/** Le chiffre qui classe en grand, les autres en petit. */
function chiffres(partie, total) {
  const temps = chrono(partie.ecouleMs);
  const precision = pourcent(total / partie.taps, partie.taps);
  const taps = `${partie.taps} taps`;
  return tri === 'temps' ? { grand: temps, petit: `${taps} · ${precision}` } : { grand: precision, petit: `${taps} · ${temps}` };
}

function pastille(rang) {
  const p = element('span', `rang${rang <= 3 ? ` rang-${rang}` : ''}`, String(rang));
  p.setAttribute('aria-label', ordinal(rang));
  return p;
}

function ligne({ tete, nom, detail, grand, classe = '' }) {
  const texte = element('span', 'texte');
  texte.append(element('span', 'nom', nom), element('span', 'detail', detail));
  return [tete, texte, element('b', `chiffre-classement ${classe}`.trim(), grand)];
}

/**
 * Ouvre le panneau.
 * @param o.villes [{id, nom, embleme, total}]
 * @param o.lire (id, tri) => parties triées de la ville
 * @param o.premiers (tri) => [{ville: {id}, partie|null}] : le premier de chaque ville
 * @param o.ville ville affichée d'abord ('' : toutes)
 * @param o.estLaMienne (partie) => true pour la partie à mettre en valeur
 * @param o.jouer (id) => aller jouer dans cette ville, ou null pour cacher le bouton
 */
export function ouvrirClassement({ villes, lire, premiers, ville = TOUTES, estLaMienne = () => false, jouer = null }) {
  const parId = new Map(villes.map((v) => [v.id, v]));
  // au retour, jamais dans le champ du nom : le clavier du téléphone se rouvrirait
  const actif = document.activeElement;
  const avant = actif?.matches('input') ? $('fin-voir-classement') : actif;
  let choisie = ville;

  const lignesVille = (v) => lire(v.id, tri).slice(0, 10).map((p, i) => {
    const li = element('li', `ligne-partie${estLaMienne(p) ? ' la-mienne' : ''}`);
    const { grand, petit } = chiffres(p, v.total);
    li.append(...ligne({ tete: pastille(i + 1), nom: p.nom || SANS_NOM, detail: p.quand ? `${petit} · ${jour(p.quand)}` : petit, grand }));
    return li;
  });

  const lignesToutes = () => premiers(tri).map(({ ville: { id }, partie }) => {
    const v = parId.get(id);
    const li = element('li', partie ? '' : 'libre');
    const b = element('button', 'ligne-ville');
    b.type = 'button';
    const c = partie && chiffres(partie, v.total);
    b.append(...ligne({
      tete: element('span', 'embleme', v.embleme), nom: v.nom, detail: partie ? partie.nom || SANS_NOM : 'À conquérir', grand: c ? c.grand : '—',
    }));
    b.onclick = () => choisir(id);
    li.append(b);
    return li;
  });

  function afficher() {
    const v = parId.get(choisie);
    for (const ordre of ['temps', 'precision']) $(`tri-${ordre}`).setAttribute('aria-pressed', String(tri === ordre));
    for (const p of $('classement-villes').children) p.setAttribute('aria-pressed', String(p.dataset.ville === choisie));
    const lignes = v ? lignesVille(v) : lignesToutes();
    $('classement-liste').replaceChildren(...lignes);
    $('classement-liste').hidden = !lignes.length;
    $('classement-vide').hidden = lignes.length > 0;
    $('classement-vide').textContent = v ? `Personne n’a encore trouvé les ${v.total} canards de ${v.nom}. La première place est à prendre !` : '';
    $('classement-jouer').hidden = !v || !jouer;
    $('classement-jouer').textContent = v ? `Jouer à ${v.nom}` : '';
    $('classement-jouer').onclick = () => jouer(choisie);
  }

  function choisir(id) {
    choisie = id;
    afficher();
    const puce = [...$('classement-villes').children].find((p) => p.dataset.ville === id);
    const bande = $('classement-villes');
    bande.scrollLeft = puce.offsetLeft - (bande.clientWidth - puce.offsetWidth) / 2;
  }

  const puce = (id, embleme, nom) => {
    const b = element('button', 'puce');
    b.type = 'button';
    b.dataset.ville = id;
    b.append(element('span', 'embleme', embleme), element('span', '', nom));
    b.onclick = () => choisir(id);
    return b;
  };
  $('classement-villes').replaceChildren(puce(TOUTES, '🌍', 'Toutes'), ...villes.map((v) => puce(v.id, v.embleme, v.nom)));
  for (const ordre of ['temps', 'precision']) {
    $(`tri-${ordre}`).onclick = () => {
      tri = ordre;
      afficher();
    };
  }

  const panneau = $('classement');
  const fermer = () => {
    panneau.hidden = true;
    panneau.onkeydown = null;
    panneau.onclick = null;
    avant?.focus?.();
  };
  $('classement-fermer').onclick = fermer;
  panneau.onclick = (e) => { if (e.target === panneau) fermer(); }; // un tap à côté de la carte
  panneau.onkeydown = (e) => { if (e.key === 'Escape') fermer(); };
  panneau.hidden = false;
  panneau.scrollTop = 0;
  choisir(parId.has(ville) ? ville : TOUTES);
  $('classement-fermer').focus({ preventScroll: true });
}

/**
 * Encart de l'écran de fin : la place de la partie, et le nom sous lequel elle est classée.
 * @param o {rangs, nombre, ville, nom, renommer(nom), voir()}
 */
export function afficherRangFin({ rangs, nombre, ville, nom, renommer, voir }) {
  const texte = texteRang(rangs, nombre, ville);
  const rang = Math.min(rangs.temps ?? Infinity, rangs.precision ?? Infinity);
  $('fin-rang').hidden = !texte;
  $('fin-rang').className = `rang rang-${rang}`;
  $('fin-rang').textContent = texte ? String(rang) : '';
  $('fin-rang-texte').textContent = texte ?? 'Pas dans les 10 premiers cette fois.';
  const champ = $('fin-nom');
  champ.value = nom;
  champ.disabled = !texte;
  // le nom est retenu à chaque frappe : quitter la page sans valider ne le perd pas
  champ.oninput = () => renommer(champ.value);
  champ.onkeydown = (e) => { if (e.key === 'Enter') champ.blur(); };
  $('fin-voir-classement').onclick = voir;
  $('fin-classement').hidden = false;
}
