// Classement de chaque ville : les meilleures parties jouées sur cet appareil, avec un nom, par
// temps ou par précision. Rien ne quitte l'appareil. Le stockage (de type localStorage) est passé
// en paramètre ; bloqué, le classement est vide et le jeu continue.
//
// Une partie : {nom, ecouleMs, taps, quand (ms, ou null si elle date d'avant le classement)}.
// Une ville : {id, version, canards}, comme dans scenes.json. Autre version = autres canards,
// donc autre classement, comme pour le record.
import { nettoyerPrenom } from './defi.js';
import { chargerCle, chargerRecord, cle } from './sauvegarde.js';

export const TAILLE = 10; // parties gardées dans chaque ordre
export const SANS_NOM = 'Joueur mystère';

export const cleClassement = (ville, version) => `${cle(ville, version)}:classement`;

const ORDRES = {
  temps: (a, b) => a.ecouleMs - b.ecouleMs || a.taps - b.taps,
  precision: (a, b) => a.taps - b.taps || a.ecouleMs - b.ecouleMs, // même nombre de canards : moins de taps = plus précis
};

/** @param ordre 'temps' ou 'precision' */
export const trier = (parties, ordre) => [...parties].sort(ORDRES[ordre]);

const estPartie = (p) => Boolean(p) && Number.isFinite(p.ecouleMs) && Number.isInteger(p.taps) && p.taps > 0;
// une partie finie puis rouverte garde exactement son temps : c'est ce qui la reconnaît
const memePartie = (a, b) => a.ecouleMs === b.ecouleMs && a.taps === b.taps;

function lireListe(stockage, ville) {
  try {
    const liste = JSON.parse(stockage.getItem(cleClassement(ville.id, ville.version)));
    if (!Array.isArray(liste)) return [];
    return liste.filter(estPartie).map(({ nom, ecouleMs, taps, quand }) => ({
      nom: nettoyerPrenom(nom), ecouleMs, taps, quand: Number.isFinite(quand) ? quand : null,
    }));
  } catch {
    return [];
  }
}

function ecrireListe(stockage, ville, parties) {
  try {
    stockage.setItem(cleClassement(ville.id, ville.version), JSON.stringify(parties));
  } catch {
    // stockage plein ou bloqué : le classement ne vaut que pour cette visite
  }
}

/** Les parties d'une ville, y compris le record et la partie finie d'avant le classement. */
export function lireClassement(stockage, ville) {
  const parties = lireListe(stockage, ville);
  const finie = chargerCle(stockage, cle(ville.id, ville.version));
  const anciennes = [
    chargerRecord(stockage, ville.id, ville.version),
    finie && finie.trouves.length >= (ville.canards ?? 30) ? finie : null,
  ];
  for (const a of anciennes) {
    if (estPartie(a) && !parties.some((p) => memePartie(p, a))) {
      parties.push({ nom: '', ecouleMs: a.ecouleMs, taps: a.taps, quand: null });
    }
  }
  return parties;
}

/**
 * Ajoute une partie terminée ; la même partie rouverte n'est pas comptée deux fois.
 * @returns {{partie, rangs: {temps, precision}, nombre}} rang à partir de 1, ou null au-delà de TAILLE
 */
export function ajouterPartie(stockage, ville, { nom, ecouleMs, taps, quand }) {
  const avant = lireClassement(stockage, ville);
  const connue = lireListe(stockage, ville).find((p) => memePartie(p, { ecouleMs, taps }));
  const partie = connue ?? { nom: nettoyerPrenom(nom), ecouleMs, taps, quand };
  const toutes = [...avant.filter((p) => !memePartie(p, partie)), partie];
  const tetes = {};
  const rangs = {};
  for (const ordre of Object.keys(ORDRES)) {
    tetes[ordre] = trier(toutes, ordre).slice(0, TAILLE);
    rangs[ordre] = tetes[ordre].indexOf(partie) + 1 || null;
  }
  const gardees = [...new Set([...tetes.temps, ...tetes.precision])];
  ecrireListe(stockage, ville, gardees);
  return { partie, rangs, nombre: toutes.length };
}

/** Change le nom d'une partie du classement. */
export function renommer(stockage, ville, partie, nom) {
  ecrireListe(stockage, ville, lireListe(stockage, ville)
    .map((p) => (memePartie(p, partie) ? { ...p, nom: nettoyerPrenom(nom) } : p)));
}

/** Le premier de chaque ville : [{ville, partie (ou null)}], dans l'ordre reçu. */
export const champions = (stockage, villes, ordre) => villes.map((ville) => ({
  ville, partie: trier(lireClassement(stockage, ville), ordre)[0] ?? null,
}));

export const ordinal = (n) => (n === 1 ? '1er' : `${n}e`);

/** Ligne de l'écran de fin : la place de la partie, ou null si elle n'est pas classée. */
export function texteRang({ temps, precision }, nombre, ville) {
  if (nombre === 1) return `Premier nom au classement de ${ville} !`;
  if (temps === 1) return `Meilleur temps à ${ville} !`;
  if (precision === 1) return `${temps ? `${ordinal(temps)} temps, meilleure` : 'Meilleure'} précision à ${ville} !`;
  if (temps) return `${ordinal(temps)} temps à ${ville}`;
  return precision ? `${ordinal(precision)} précision à ${ville}` : null;
}
