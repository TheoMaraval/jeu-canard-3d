// Règles du duel : numéro de jeu, tirage des canards, prises, score. Fonctions pures.
//
// Une prise est {j: joueur (0 hôte, 1 invité), t: instant sur l'horloge commune, en ms}. Chaque
// téléphone garde, pour chaque canard, la prise la PLUS ANCIENNE. L'ordre d'arrivée des messages,
// les doublons et les coupures n'ont donc aucun effet : les deux écrans finissent d'accord.
import { hasardDe } from './alea.js';

export const CANARDS_DUEL = 30;
export const OBJECTIF = 16; // plus de la moitié : l'autre ne peut plus revenir
export const COMPTE_MS = 4200; // « 3, 2, 1 » et le temps que le départ arrive
export const DELAI_FIN_MS = 1200; // on attend les prises encore en route avant d'annoncer le vainqueur
const ECART_CANARDS = 6; // m entre deux canards du duel
const COLONNES = 6;
const RANGEES = 5;

/** Numéro de jeu à 5 chiffres, sans zéro au début : facile à dicter. */
export const nouveauNumero = (h = () => crypto.getRandomValues(new Uint32Array(1))[0] / 2 ** 32) => String(10000 + Math.floor(h() * 90000));

/** Numéro tapé ou collé (« 48 213 », lien entier) → « 48213 », ou null. */
export function lireNumero(texte) {
  const t = String(texte ?? '');
  const lien = /[?&]duel=(\d{5})(?!\d)/.exec(t);
  if (lien) return lien[1];
  const chiffres = t.replace(/[\s.\-–]/g, '');
  return /^[1-9]\d{4}$/.test(chiffres) ? chiffres : null;
}

export const nouvelleGraine = () => crypto.getRandomValues(new Uint32Array(1))[0];

const ecart = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

/**
 * Tire les canards d'une manche parmi les cachettes de la ville : la même graine donne les mêmes
 * canards sur les deux téléphones. Un par case d'une grille 6 × 5, comme dans le jeu, de
 * préférence à moitié cachés, et variés (sol, toits, vitres, eau).
 * @returns {number[]} numéros de cachettes, dans l'ordre des cases mélangées
 */
export function tirerCanards(cachettes, graine, { nombre = CANARDS_DUEL, taille = 120 } = {}) {
  const h = hasardDe(graine);
  const melanger = (liste) => {
    for (let i = liste.length - 1; i > 0; i -= 1) {
      const j = Math.floor(h() * (i + 1));
      [liste[i], liste[j]] = [liste[j], liste[i]];
    }
    return liste;
  };
  const cases = Array.from({ length: COLONNES * RANGEES }, () => new Map()); // case -> lieu -> numéros
  const borne = (x, n) => Math.min(n - 1, Math.max(0, Math.floor((x / taille + 0.5) * n)));
  for (const c of cachettes) {
    if (c.visibilite < 0.3 || c.visibilite > 0.85) continue; // ni introuvable, ni en plein milieu
    const k = cases[borne(c.position[2], RANGEES) * COLONNES + borne(c.position[0], COLONNES)];
    if (!k.has(c.lieu)) k.set(c.lieu, []);
    k.get(c.lieu).push(c.numero);
  }
  const tirage = [];
  const libre = (n) => tirage.every((m) => ecart(cachettes[n].position, cachettes[m].position) >= ECART_CANARDS);
  const choisirDans = (lieux) => {
    for (const lieu of melanger([...lieux.keys()].sort())) {
      const candidats = lieux.get(lieu);
      for (let essai = 0; essai < 25; essai += 1) {
        const n = candidats[Math.floor(h() * candidats.length)];
        if (libre(n)) return n;
      }
    }
    return null;
  };
  const ordre = melanger(cases.map((_, i) => i));
  // un canard par case, puis des tours de plus si une case était vide
  for (let tour = 0; tour < 4 && tirage.length < nombre; tour += 1) {
    for (const i of ordre) {
      if (tirage.length >= nombre) break;
      const n = choisirDans(cases[i]);
      if (n !== null) tirage.push(n);
    }
  }
  if (tirage.length < nombre) throw new Error('pas assez de cachettes pour un duel');
  return tirage;
}

/** Ajoute une prise ; renvoie true si elle change quelque chose. Égalité parfaite : l'hôte. */
export function noterPrise(prises, canard, { j, t }) {
  const avant = prises.get(canard);
  if (avant && (avant.t < t || (avant.t === t && avant.j <= j))) return false;
  prises.set(canard, { j, t });
  return true;
}

/**
 * Où en est la manche ? Les prises postérieures à la victoire ne comptent pas.
 * @returns {{scores: [number, number], finie: boolean, gagnant: 0|1|null, fin: number|null}}
 */
export function compter(prises, { objectif = OBJECTIF, total = CANARDS_DUEL } = {}) {
  const scores = [0, 0];
  const ordre = [...prises.values()].sort((a, b) => a.t - b.t || a.j - b.j);
  for (const { j, t } of ordre) {
    scores[j] += 1;
    if (scores[j] >= objectif) return { scores, finie: true, gagnant: j, fin: t };
  }
  const finie = ordre.length >= total; // 15 partout
  return { scores, finie, gagnant: null, fin: finie ? ordre.at(-1).t : null };
}

/** Prises sous forme compacte, pour le message d'état. */
export const emballer = (prises) => [...prises].map(([canard, { j, t }]) => [canard, j, Math.round(t)]);

/** Prises reçues : tout ce qui n'a pas la bonne forme est ignoré. */
export const deballer = (liste, total = CANARDS_DUEL) => (Array.isArray(liste) ? liste : [])
  .filter((p) => Array.isArray(p) && Number.isInteger(p[0]) && p[0] >= 0 && p[0] < total
    && (p[1] === 0 || p[1] === 1) && Number.isFinite(p[2]))
  .slice(0, total)
  .map(([canard, j, t]) => [canard, { j, t }]);

/**
 * Estimation de l'horloge de l'hôte : on garde la mesure au plus court aller-retour.
 * @param depart écart connu avant un rechargement de page, ou null
 */
export function creerHorloge(depart = null, garder = 24) {
  let mesures = [];
  let secours = depart; // sert tant qu'aucune mesure récente n'est là
  const meilleur = () => (mesures.length ? mesures.reduce((a, b) => (b.duree < a.duree ? b : a)).ecart : secours);
  return {
    /** `parti`, `revenu` : horloge locale ; `la` : horloge de l'hôte au passage. */
    mesurer(parti, la, revenu) {
      const duree = revenu - parti;
      if (!(duree >= 0) || duree > 8000 || !Number.isFinite(la)) return;
      mesures = [...mesures, { duree, ecart: la - (parti + revenu) / 2 }].slice(-garder);
    },
    /** L'horloge locale a pu sauter (veille) : nouvelles mesures, l'ancien écart en attendant. */
    oublier() {
      secours = meilleur();
      mesures = [];
    },
    nombre: () => mesures.length,
    connue: () => meilleur() !== null,
    ecart: () => meilleur() ?? 0,
  };
}

export const lienDuel = (href, numero) => {
  const u = new URL(href);
  u.search = '';
  u.hash = '';
  u.searchParams.set('duel', numero);
  return u.href;
};

/** Page de l'hôte : la ville, et `duel=nouveau` tant qu'aucun numéro n'est tiré. */
export const lienHote = (href, ville, numero = 'nouveau') => {
  const u = new URL(lienDuel(href, numero));
  u.searchParams.set('ville', ville);
  return u.href;
};

/** Nom d'un joueur qui n'a pas donné son prénom, en tête de phrase ; `enPhrase` pour le milieu. */
export const ANONYME = 'Ton adversaire';
export const enPhrase = (nom) => (nom === ANONYME ? 'ton adversaire' : nom);

const de = (nom) => (/^[aeiouyàâäéèêëîïôöùûüh]/i.test(nom) ? `d’${nom}` : `de ${nom}`);
export const texteInvitationDuel = ({ numero, ville }) => `🦆⚔️ Duel de canards : ${ville} ! Le premier à ${OBJECTIF} canards gagne. Numéro de jeu : ${numero}`;

/** Titre et phrase de l'écran de fin. */
export function verdict({ gagnant, moi, scores, nomAutre, abandon = false }) {
  const [a, b] = moi === 0 ? scores : [scores[1], scores[0]];
  const score = `${a} à ${b}`;
  if (abandon) return { titre: 'Victoire par abandon', phrase: `${nomAutre} a quitté la partie (${score}).`, issue: 'gagne' };
  if (gagnant === null) return { titre: 'Égalité !', phrase: `${score} : il faut une revanche.`, issue: 'egal' };
  if (gagnant === moi) {
    return { titre: a - b >= 8 ? 'Victoire écrasante !' : 'Gagné !', phrase: `Tu bats ${enPhrase(nomAutre)} ${score}.`, issue: 'gagne' };
  }
  return { titre: b - a <= 3 ? 'Perdu de justesse' : 'Perdu…', phrase: `C’est la victoire ${de(enPhrase(nomAutre))}, ${b} à ${a}.`, issue: 'perdu' };
}

export function texteScoreDuel({ gagnant, moi, scores, nomAutre, ville }) {
  const [a, b] = moi === 0 ? scores : [scores[1], scores[0]];
  const lui = nomAutre === ANONYME ? 'mon adversaire' : nomAutre;
  if (gagnant === null) return `🦆⚔️ ${ville} : égalité ${a} partout contre ${lui} au duel de canards. À qui le tour ?`;
  return gagnant === moi
    ? `🦆🏆 ${ville} : j’ai battu ${lui} ${a} à ${b} au duel de canards. À qui le tour ?`
    : `🦆⚔️ ${ville} : ${lui} m’a battu ${b} à ${a} au duel de canards. Qui me venge ?`;
}
