// Interface du duel : salon, compte à rebours, score en direct, moquerie, fin de manche.
// Aucune règle ici (voir duel.js et seance.js) : seulement l'affichage.
import { $, chrono, confettis, pourcent, relancer } from './hud.js';
import { OBJECTIF, enPhrase } from './duel.js';

/** N'écrit que ce qui change : ces fonctions sont appelées dix fois par seconde. */
const ecrire = (id, texte) => {
  const e = $(id);
  if (e.textContent !== texte) e.textContent = texte;
};
const montrer = (id, visible) => { if ($(id).hidden === visible) $(id).hidden = !visible; };

// ------------------------------------------------------------------------- salon

/**
 * Ouvre le salon.
 * @param o {hote, numero, prenom}
 * @param actions {pret, inviter, quitter, nommer(prénom)}
 */
export function ouvrirSalon({ hote, numero, prenom }, { pret, inviter, quitter, nommer }) {
  $('salon-titre').textContent = hote ? 'Ton numéro de jeu' : 'Partie à deux';
  changerNumero(numero);
  $('salon-inviter').hidden = !hote;
  $('salon-consigne').hidden = !hote;
  $('salon-prenom').value = prenom;
  $('salon-prenom').oninput = (e) => nommer(e.target.value);
  $('salon-form').onsubmit = (e) => {
    e.preventDefault();
    $('salon-prenom').blur(); // le clavier du téléphone cacherait le compte à rebours
    if (!$('salon-pret').disabled) pret();
  };
  $('salon-inviter').onclick = inviter;
  $('salon-quitter').onclick = quitter;
  $('salon').hidden = false;
}

export function changerNumero(numero) {
  $('salon-numero').replaceChildren(...[...numero].map((c) => {
    const i = document.createElement('i');
    i.textContent = c;
    return i;
  }));
  $('salon-numero').setAttribute('aria-label', `Numéro de jeu ${[...numero].join(' ')}`);
}

/** Ville du duel : vignette et nom, dès qu'on la connaît. */
export function montrerVilleSalon({ id, ville, quartier }) {
  $('salon-vue').src = `scenes/${id}/vignette.webp`;
  $('salon-ville').textContent = quartier ? `${ville} · ${quartier}` : ville;
  $('salon-lieu').hidden = false;
}

/** @param o {etat, attente: bool, rival: string|null, rivalPret, pret: 'non'|'possible'|'fait'} */
export function majSalon({ etat, attente, rival, rivalPret, pret }) {
  ecrire('salon-etat', etat);
  $('salon-etat').classList.toggle('attente', attente);
  $('salon-rival').classList.toggle('la', Boolean(rival));
  $('salon-rival').classList.toggle('pret', Boolean(rival) && rivalPret);
  ecrire('salon-rival-nom', rival ?? '?');
  $('salon-moi').classList.toggle('pret', pret === 'fait');
  $('salon-pret').disabled = pret !== 'possible';
  ecrire('salon-pret-texte', pret === 'fait' ? 'C’est noté !' : 'On y va !');
}

/** Rien à faire dans ce salon : on explique, et on propose de rentrer. */
export function erreurSalon(texte) {
  for (const id of ['salon-corps', 'salon-pret', 'salon-inviter', 'salon-consigne']) $(id).hidden = true;
  $('salon-titre').textContent = 'Duel impossible';
  $('salon-etat').textContent = texte;
  $('salon-etat').classList.remove('attente');
  $('salon-quitter').textContent = 'Retour à l’accueil';
  $('salon').hidden = false;
}

export const fermerSalon = () => { $('salon').hidden = true; };

// ------------------------------------------------------------- compte à rebours

export function ouvrirCompte({ moi, rival, ville }) {
  $('compte-moi').textContent = moi;
  $('compte-rival').textContent = rival;
  $('compte-ville').textContent = ville;
  $('compte-chiffre').textContent = '';
  $('compte').hidden = false;
}

/** @returns {boolean} true si le chiffre vient de changer */
export function majCompte(avantMs) {
  const n = Math.ceil(avantMs / 1000);
  const texte = n > 3 ? 'Prêts ?' : String(Math.max(1, n));
  if ($('compte-chiffre').textContent === texte) return false;
  $('compte-chiffre').textContent = texte;
  relancer('compte-chiffre', 'bat');
  return n <= 3;
}

export const fermerCompte = () => { $('compte').hidden = true; };

// ------------------------------------------------------------------ score en direct

export function ouvrirHudDuel({ quitter, son, coin }) {
  $('duel-quitter').onclick = quitter;
  $('duel-son').onclick = son;
  $('duel-coin').onclick = coin;
  $('hud-duel').hidden = false;
}

/** @param o {scores: [moi, rival], rival: nom, ecouleMs} */
export function majScores({ scores: [moi, rival], nomRival, ecouleMs }) {
  ecrire('duel-moi-score', String(moi));
  ecrire('duel-rival-score', String(rival));
  ecrire('duel-rival-nom', nomRival);
  ecrire('duel-temps', chrono(ecouleMs));
  $('duel-moi-barre').style.width = `${(50 * moi) / OBJECTIF}%`;
  $('duel-rival-barre').style.width = `${(50 * rival) / OBJECTIF}%`;
  $('plaque-duel').classList.toggle('balle', Math.max(moi, rival) === OBJECTIF - 1);
}

/** Un canard de plus pour l'un des deux : son score saute et un « +1 » jaillit de son côté. */
export function feterPrise(mien) {
  relancer(mien ? 'duel-moi' : 'duel-rival', 'saute');
  relancer(mien ? 'bravo-moi' : 'bravo-rival', 'actif');
  navigator.vibrate?.(mien ? 30 : [12, 40, 12]);
}

/** Bandeau tant que la liaison est coupée ; vide = tout va bien. */
export function afficherLiaison(texte) {
  ecrire('duel-liaison', texte);
  montrer('duel-liaison', Boolean(texte));
}

let minuterieMoquerie = null;
/** L'adversaire fait « coin coin » : son canard surgit en bas de l'écran. */
export function afficherMoquerie(nom) {
  $('moquerie-nom').textContent = nom;
  relancer('moquerie', 'actif');
  clearTimeout(minuterieMoquerie);
  minuterieMoquerie = setTimeout(() => $('moquerie').classList.remove('actif'), 2000);
}

// ----------------------------------------------------------------- fin de manche

/**
 * @param o {titre, phrase, issue, scores: [moi, rival], nomRival, ecouleMs, taps, precision, manches: [moi, rival]}
 * @param actions {revanche, partager, quitter}
 */
export function ouvrirFinDuel(o, { revanche, partager, quitter }) {
  const fin = $('fin-duel');
  fin.dataset.issue = o.issue;
  $('fd-titre').textContent = o.titre;
  $('fd-phrase').textContent = o.phrase;
  $('fd-moi').textContent = String(o.scores[0]);
  $('fd-rival').textContent = String(o.scores[1]);
  $('fd-rival-nom').textContent = o.nomRival;
  $('fd-temps').textContent = chrono(o.ecouleMs);
  $('fd-taps').textContent = String(o.taps);
  $('fd-precision').textContent = pourcent(o.precision, o.taps);
  const [a, b] = o.manches;
  $('fd-manches').textContent = `Manches gagnées : toi ${a}, ${o.nomRival} ${b}`;
  $('fd-manches').hidden = a + b < 2;
  $('fd-revanche').onclick = revanche;
  $('fd-partager').onclick = partager;
  $('fd-quitter').onclick = quitter;
  $('aide').hidden = true;
  if (fin.hidden && o.issue === 'gagne') confettis('fd-confettis');
  fin.hidden = false;
}

/** @param o {parti, jeVeux, ilVeut, nomRival} */
export function majRevanche({ parti, jeVeux, ilVeut, nomRival }) {
  const b = $('fd-revanche');
  b.disabled = parti || jeVeux;
  b.classList.toggle('appel', ilVeut && !jeVeux && !parti);
  let texte = 'Revanche !';
  if (parti) texte = `${nomRival} a quitté`;
  else if (jeVeux) texte = `On attend ${enPhrase(nomRival)}…`;
  else if (ilVeut) texte = `${nomRival} veut sa revanche !`;
  ecrire('fd-revanche-texte', texte);
}

export function fermerFinDuel() {
  $('fin-duel').hidden = true;
  $('fd-confettis').replaceChildren();
}
