import { describe, expect, it } from 'vitest';
import {
  TAILLE, ajouterPartie, champions, cleClassement, lireClassement, ordinal, renommer, texteRang, trier,
} from '../src/classement.js';
import { cle, cleRecord } from '../src/sauvegarde.js';

const PARIS = { id: 'paris', version: 3, canards: 30 };
const faux = (depart = {}) => {
  const m = new Map(Object.entries(depart));
  return { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, v), removeItem: (k) => m.delete(k), m };
};
const bloque = { getItem() { throw new Error('bloqué'); }, setItem() { throw new Error('bloqué'); } };
const partie = (minutes, taps, nom = 'Lou') => ({ nom, ecouleMs: minutes * 60000, taps, quand: 1 });

describe('classement', () => {
  it('range par temps, puis par taps ; ou par précision, puis par temps', () => {
    const l = [partie(9, 40, 'a'), partie(8, 60, 'b'), partie(8, 50, 'c'), partie(12, 40, 'd')];
    expect(trier(l, 'temps').map((p) => p.nom)).toEqual(['c', 'b', 'a', 'd']);
    expect(trier(l, 'precision').map((p) => p.nom)).toEqual(['a', 'd', 'c', 'b']);
  });

  it('donne le rang de la partie ajoutée, dans les deux ordres', () => {
    const s = faux();
    ajouterPartie(s, PARIS, partie(9, 40));
    ajouterPartie(s, PARIS, partie(7, 70));
    const { rangs, nombre } = ajouterPartie(s, PARIS, partie(8, 35, 'Zoé'));
    expect(rangs).toEqual({ temps: 2, precision: 1 });
    expect(nombre).toBe(3);
    expect(lireClassement(s, PARIS)).toHaveLength(3);
  });

  it('ne compte pas deux fois une partie finie que l\'on rouvre', () => {
    const s = faux();
    ajouterPartie(s, PARIS, { ...partie(9, 40), ecouleMs: 540123.456 });
    const { rangs } = ajouterPartie(s, PARIS, { ...partie(9, 40, 'autre'), ecouleMs: 540123.456, quand: 99 });
    expect(rangs.temps).toBe(1);
    expect(lireClassement(s, PARIS)).toEqual([{ nom: 'Lou', ecouleMs: 540123.456, taps: 40, quand: 1 }]);
  });

  it('garde les 10 meilleurs temps et les 10 meilleures précisions, pas plus', () => {
    const s = faux();
    // plus c'est lent, plus c'est précis : les deux listes n'ont presque rien en commun
    for (let i = 0; i < 40; i += 1) ajouterPartie(s, PARIS, partie(5 + i, 100 - i, `j${i}`));
    const l = lireClassement(s, PARIS);
    expect(l).toHaveLength(2 * TAILLE);
    expect(trier(l, 'temps')[0].nom).toBe('j0');
    expect(trier(l, 'precision')[0].nom).toBe('j39');
    const { rangs } = ajouterPartie(s, PARIS, partie(25, 80, 'milieu'));
    expect(rangs).toEqual({ temps: null, precision: null });
    expect(lireClassement(s, PARIS).some((p) => p.nom === 'milieu')).toBe(false);
  });

  it('reprend le record et la partie finie d\'avant le classement', () => {
    const s = faux({
      [cleRecord('paris', 3)]: JSON.stringify({ ecouleMs: 400000, taps: 50 }),
      [cle('paris', 3)]: JSON.stringify({ trouves: Array.from({ length: 30 }, (_, i) => `c${i}`), taps: 45, ecouleMs: 500000 }),
    });
    expect(trier(lireClassement(s, PARIS), 'temps').map((p) => [p.ecouleMs, p.nom])).toEqual([[400000, ''], [500000, '']]);
    // une partie en cours n'y est pas
    s.setItem(cle('paris', 3), JSON.stringify({ trouves: ['c1'], taps: 45, ecouleMs: 500000 }));
    expect(lireClassement(s, PARIS)).toHaveLength(1);
    // et le record déjà classé sous un nom n'apparaît pas une seconde fois
    ajouterPartie(s, PARIS, { nom: 'Lou', ecouleMs: 400000, taps: 50, quand: 5 });
    expect(lireClassement(s, PARIS)).toHaveLength(1);
  });

  it('change le nom d\'une partie, nettoyé', () => {
    const s = faux();
    const { partie: p } = ajouterPartie(s, PARIS, partie(9, 40, ''));
    ajouterPartie(s, PARIS, partie(8, 40, 'Zoé'));
    renommer(s, PARIS, p, '  Lou\u202E  ');
    expect(trier(lireClassement(s, PARIS), 'temps').map((x) => x.nom)).toEqual(['Zoé', 'Lou']);
  });

  it('nomme aussi une partie d\'avant le classement', () => {
    const s = faux({ [cleRecord('paris', 3)]: JSON.stringify({ ecouleMs: 400000, taps: 50 }) });
    const { partie: p } = ajouterPartie(s, PARIS, { nom: '', ecouleMs: 400000, taps: 50, quand: 5 });
    renommer(s, PARIS, p, 'Lou');
    expect(lireClassement(s, PARIS)).toMatchObject([{ nom: 'Lou', ecouleMs: 400000 }]);
  });

  it('sépare les villes et les versions', () => {
    const s = faux();
    ajouterPartie(s, PARIS, partie(9, 40));
    expect(lireClassement(s, { ...PARIS, version: 4 })).toEqual([]);
    expect(lireClassement(s, { ...PARIS, id: 'rio' })).toEqual([]);
  });

  it('ignore un stockage bloqué ou abîmé', () => {
    expect(lireClassement(bloque, PARIS)).toEqual([]);
    expect(ajouterPartie(bloque, PARIS, partie(9, 40)).rangs).toEqual({ temps: 1, precision: 1 });
    for (const texte of ['{', '3', 'null', '[1, null, {"nom": "x"}, {"ecouleMs": "a", "taps": 1}, {"ecouleMs": 5, "taps": 0}]']) {
      expect(lireClassement(faux({ [cleClassement('paris', 3)]: texte }), PARIS)).toEqual([]);
    }
  });

  it('résume toutes les villes : le premier de chacune', () => {
    const s = faux();
    ajouterPartie(s, PARIS, partie(9, 40, 'Lou'));
    ajouterPartie(s, PARIS, partie(12, 31, 'Zoé'));
    const rio = { id: 'rio', version: 1, canards: 30 };
    expect(champions(s, [PARIS, rio], 'temps').map((c) => c.partie?.nom ?? null)).toEqual(['Lou', null]);
    expect(champions(s, [PARIS, rio], 'precision').map((c) => c.partie?.nom ?? null)).toEqual(['Zoé', null]);
  });

  it('écrit les rangs en français', () => {
    expect([1, 2, 10].map(ordinal)).toEqual(['1er', '2e', '10e']);
    expect(texteRang({ temps: 1, precision: 1 }, 1, 'Paris')).toBe('Premier nom au classement de Paris !');
    expect(texteRang({ temps: 1, precision: 3 }, 4, 'Paris')).toBe('Meilleur temps à Paris !');
    expect(texteRang({ temps: 3, precision: 1 }, 4, 'Paris')).toBe('3e temps, meilleure précision à Paris !');
    expect(texteRang({ temps: 3, precision: 4 }, 4, 'Paris')).toBe('3e temps à Paris');
    expect(texteRang({ temps: null, precision: 4 }, 14, 'Paris')).toBe('4e précision à Paris');
    expect(texteRang({ temps: null, precision: null }, 14, 'Paris')).toBeNull();
  });
});
