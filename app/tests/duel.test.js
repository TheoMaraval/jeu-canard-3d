import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { hasardDe } from '../src/alea.js';
import { chargerCachettes } from '../src/cachettes.js';
import {
  ANONYME, CANARDS_DUEL, OBJECTIF, compter, creerHorloge, deballer, emballer, lienDuel, lienHote, lireNumero, nouveauNumero,
  noterPrise, texteInvitationDuel, texteScoreDuel, tirerCanards, verdict,
} from '../src/duel.js';
import { ABSENT_MS, REMPLACE_MS, creerSeance } from '../src/seance.js';

const SCENES = join(import.meta.dirname, '../../assets/scenes');
const villes = readdirSync(SCENES);

describe('numéro de jeu', () => {
  it('5 chiffres, jamais de zéro devant', () => {
    expect(nouveauNumero(() => 0)).toBe('10000');
    expect(nouveauNumero(() => 0.999999)).toBe('99999');
    for (let i = 0; i < 50; i += 1) expect(nouveauNumero()).toMatch(/^[1-9]\d{4}$/);
  });
  it('accepte un numéro dicté, espacé, ou un lien entier', () => {
    expect(lireNumero('48213')).toBe('48213');
    expect(lireNumero(' 48 213 ')).toBe('48213');
    expect(lireNumero('https://x.fr/jeu/?duel=48213')).toBe('48213');
    for (const faux of ['4821', '482134', '01234', 'canard', '', null, 'https://x.fr/?duel=482134']) expect(lireNumero(faux)).toBeNull();
  });
  it('liens', () => {
    expect(lienDuel('https://x.fr/jeu/?ville=lille&debug#a', '48213')).toBe('https://x.fr/jeu/?duel=48213');
    const u = new URL(lienHote('https://x.fr/jeu/', 'tokyo'));
    expect([u.searchParams.get('ville'), u.searchParams.get('duel')]).toEqual(['tokyo', 'nouveau']);
  });
});

describe('tirage des canards', () => {
  const lire = async (v) => (await chargerCachettes(v, async () => ({
    ok: true, json: async () => JSON.parse(readFileSync(join(SCENES, v, 'cachettes.json'), 'utf8')),
  }))).cachettes;
  it.each(villes)('%s : 30 canards différents, espacés, partout dans la ville, pour 40 graines', async (v) => {
    const c = await lire(v);
    const premiere = tirerCanards(c, 7);
    expect(tirerCanards(c, 7)).toEqual(premiere);
    expect(tirerCanards(c, 8)).not.toEqual(premiere);
    for (let g = 0; g < 40; g += 1) {
      const t = tirerCanards(c, g * 7919);
      expect(new Set(t).size).toBe(CANARDS_DUEL);
      const p = t.map((n) => c[n].position);
      const pres = Math.min(...p.flatMap((a, i) => p.slice(i + 1).map((b) => Math.hypot(...a.map((x, k) => x - b[k])))));
      expect(pres).toBeGreaterThanOrEqual(6);
      const quarts = new Set(p.map(([x, , z]) => `${x > 0}${z > 0}`));
      expect(quarts.size).toBe(4);
      expect(new Set(t.map((n) => c[n].lieu)).size).toBeGreaterThan(1);
    }
  });
});

describe('prises', () => {
  it('la plus ancienne gagne, quel que soit l’ordre d’arrivée', () => {
    const a = new Map();
    const b = new Map();
    const p = [[3, { j: 0, t: 500 }], [3, { j: 1, t: 480 }], [4, { j: 1, t: 900 }], [3, { j: 0, t: 500 }]];
    for (const [c, x] of p) noterPrise(a, c, x);
    for (const [c, x] of [...p].reverse()) noterPrise(b, c, x);
    expect(a.get(3)).toEqual({ j: 1, t: 480 });
    expect([...a].sort()).toEqual([...b].sort());
  });
  it('même instant : l’hôte, des deux côtés', () => {
    const a = new Map();
    noterPrise(a, 0, { j: 1, t: 5 });
    expect(noterPrise(a, 0, { j: 0, t: 5 })).toBe(true);
    expect(noterPrise(a, 0, { j: 1, t: 5 })).toBe(false);
  });
  const prises = (liste) => new Map(liste.map((j, i) => [i, { j, t: 1000 + i }]));
  it('le premier à 16 gagne ; ce qui suit ne compte plus', () => {
    const c = compter(prises([...Array(OBJECTIF).fill(1), 0, 0]));
    expect(c).toMatchObject({ scores: [0, 16], finie: true, gagnant: 1, fin: 1015 });
  });
  it('15 partout : égalité', () => {
    const c = compter(prises(Array.from({ length: 30 }, (_, i) => i % 2)));
    expect(c).toMatchObject({ scores: [15, 15], finie: true, gagnant: null });
  });
  it('messages : aller-retour, et tout ce qui est faux est ignoré', () => {
    const p = prises([0, 1, 1]);
    expect(new Map(deballer(emballer(p)))).toEqual(p);
    expect(deballer([[99, 0, 5], [1, 7, 5], [1, 0, NaN], 'x', null, [2, 1, 9]])).toEqual([[2, { j: 1, t: 9 }]]);
    expect(deballer('rien')).toEqual([]);
  });
});

describe('horloge commune', () => {
  it('garde la mesure au plus court aller-retour', () => {
    const h = creerHorloge();
    expect(h.connue()).toBe(false);
    h.mesurer(0, 5400, 800);
    h.mesurer(1000, 6020, 1040);
    h.mesurer(2000, 9000, 99999); // aberrant
    expect(h.ecart()).toBe(5000);
  });
  it('au réveil, l’ancien écart sert en attendant', () => {
    const h = creerHorloge();
    h.mesurer(0, 5010, 20);
    h.oublier();
    expect([h.nombre(), h.ecart()]).toEqual([0, 5000]);
    expect(creerHorloge(-300).ecart()).toBe(-300);
  });
});

describe('textes', () => {
  const base = { scores: [16, 9], nomAutre: 'Anna' };
  it('chacun lit son propre résultat', () => {
    expect(verdict({ ...base, gagnant: 0, moi: 0 })).toMatchObject({ issue: 'gagne', phrase: 'Tu bats Anna 16 à 9.' });
    expect(verdict({ ...base, gagnant: 0, moi: 1 })).toMatchObject({ issue: 'perdu', phrase: 'C’est la victoire d’Anna, 16 à 9.' });
    expect(verdict({ gagnant: null, scores: [15, 15], moi: 1, nomAutre: 'Léo' }).issue).toBe('egal');
    expect(verdict({ gagnant: 1, scores: [3, 2], moi: 1, nomAutre: 'Léo', abandon: true }).phrase).toContain('Léo a quitté');
  });
  it('sans prénom, les phrases restent correctes', () => {
    const o = { scores: [16, 9], nomAutre: ANONYME };
    expect(verdict({ ...o, gagnant: 0, moi: 0 }).phrase).toBe('Tu bats ton adversaire 16 à 9.');
    expect(verdict({ ...o, gagnant: 0, moi: 1 }).phrase).toBe('C’est la victoire de ton adversaire, 16 à 9.');
    expect(texteScoreDuel({ ...o, gagnant: 0, moi: 0, ville: 'Rio' })).toContain('j’ai battu mon adversaire');
  });
  it('invitation et score', () => {
    expect(texteInvitationDuel({ numero: '48213', ville: 'Tokyo' })).toContain('48213');
    expect(texteScoreDuel({ ...base, gagnant: 0, moi: 0, ville: 'Rio' })).toContain('16 à 9');
  });
});

// --- Deux téléphones et un réseau capricieux, en temps simulé ---------------------------------

function monde({ perte = 0, doublon = 0, retard = [20, 60], decalage = 123456, graine = 1 } = {}) {
  const h = hasardDe(graine);
  let t = 0;
  const courrier = []; // {quand, vers, m}
  const joueurs = {};
  const reseau = { coupe: false };
  const brancher = (nom, role, horlogeDe, options = {}) => {
    const evenements = [];
    const j = { evenements, horlogeDe };
    j.s = creerSeance({
      role,
      moi: { id: nom, nom: `Joueur ${nom}` },
      salon: role === 'hote' ? { ville: 'tokyo', version: 1, empreinte: 'abcd' } : null,
      maintenant: () => horlogeDe(t),
      graineDe: () => Math.floor(h() * 1e9),
      surEvenement: (e, d) => evenements.push([e, d, t]),
      envoyer: (o) => {
        const texte = JSON.stringify(o);
        for (const autre of Object.keys(joueurs)) {
          if (autre === nom) continue;
          const copies = h() < doublon ? 2 : 1;
          for (let i = 0; i < copies; i += 1) {
            if (reseau.coupe || h() < perte) continue;
            courrier.push({ quand: t + retard[0] + h() * (retard[1] - retard[0]), vers: autre, m: JSON.parse(texte) });
          }
        }
      },
      ...options,
    });
    joueurs[nom] = j;
    return j;
  };
  const avancer = (ms, action = () => {}) => {
    for (const fin = t + ms; t < fin;) {
      t += 10;
      for (let i = courrier.length - 1; i >= 0; i -= 1) {
        if (courrier[i].quand > t) continue;
        const [{ vers, m }] = courrier.splice(i, 1);
        joueurs[vers]?.s.recevoir(m);
      }
      if (t % 100 === 0) for (const j of Object.values(joueurs)) j.s.tic();
      action(t);
    }
  };
  return {
    h, avancer, brancher, joueurs, reseau, temps: () => t,
    hote: (o) => brancher('A', 'hote', (x) => x + 1000, o),
    invite: (o) => brancher('B', 'invite', (x) => x + decalage, o),
  };
}
const noms = (j) => j.evenements.map(([e]) => e);
const demarrer = (m) => {
  const a = m.hote();
  a.s.pret();
  m.avancer(500);
  const b = m.invite();
  m.avancer(1500);
  b.s.pret();
  m.avancer(9000);
  return [a, b];
};

describe('séance de duel', () => {
  it('rencontre, ville transmise, départ au même instant malgré des horloges différentes', () => {
    const [a, b] = demarrer(monde());
    expect(noms(b)).toContain('salon');
    expect(b.evenements.find(([e]) => e === 'salon')[1]).toMatchObject({ ville: 'tokyo', empreinte: 'abcd' });
    const [da, db] = [a, b].map((j) => j.evenements.find(([e]) => e === 'depart')[2]);
    expect(Math.abs(da - db)).toBeLessThanOrEqual(200);
    expect(a.s.lire().graine).toBe(b.s.lire().graine);
    expect([a, b].map((j) => j.s.lire().phase)).toEqual(['jeu', 'jeu']);
  });
  it('personne ne part tant que les deux villes ne sont pas chargées', () => {
    const m = monde();
    const a = m.hote();
    a.s.pret();
    const b = m.invite();
    m.avancer(20000);
    expect(noms(a)).not.toContain('compte');
    b.s.pret();
    m.avancer(8000);
    expect(noms(a)).toContain('depart');
  });
  it('deux doigts sur le même canard : le premier le prend, sur les deux écrans', () => {
    const m = monde({ retard: [200, 300] });
    const [a, b] = demarrer(m);
    expect(b.s.prendre(5)).toBe(true);
    m.avancer(50);
    expect(a.s.prendre(5)).toBe(true); // A ne le sait pas encore
    m.avancer(3000);
    expect([a, b].map((j) => j.s.lire().scores)).toEqual([[0, 1], [0, 1]]);
    expect(a.evenements.find(([e]) => e === 'prise')[1].vole).toBeGreaterThan(0);
  });
  it.each([1, 2, 3, 4, 5, 6])('réseau exécrable (graine %i) : même vainqueur et même score', (graine) => {
    const m = monde({ perte: 0.4, doublon: 0.3, retard: [20, 1500], graine });
    const [a, b] = demarrer(m);
    m.avancer(15000);
    m.avancer(60000, (t) => {
      if (t % 700 === 0) a.s.prendre(Math.floor(m.h() * 30));
      if (t % 730 === 0) b.s.prendre(Math.floor(m.h() * 30));
    });
    m.avancer(20000);
    const [la, lb] = [a.s.lire(), b.s.lire()];
    expect(la.phase).toBe('fin');
    expect(lb.phase).toBe('fin');
    expect(la.scores).toEqual(lb.scores);
    expect(la.gagnant).toBe(lb.gagnant);
    const [fa, fb] = [a, b].map((j) => j.evenements.filter(([e]) => e === 'fin').at(-1)[1].gagnant);
    expect(fa).toBe(fb);
  });
  it('coupure en pleine partie : prévenu, puis tout se remet d’accord', () => {
    const m = monde();
    const [a, b] = demarrer(m);
    m.reseau.coupe = true;
    a.s.prendre(1);
    b.s.prendre(2);
    m.avancer(ABSENT_MS + 1000);
    expect(noms(a)).toContain('absent');
    m.reseau.coupe = false;
    m.avancer(3000);
    expect(noms(a)).toContain('retour');
    expect([a, b].map((j) => j.s.lire().scores)).toEqual([[1, 1], [1, 1]]);
  });
  it('page rechargée en pleine manche : la partie reprend avec ses prises', () => {
    const m = monde();
    const [a, b] = demarrer(m);
    b.s.prendre(2);
    a.s.prendre(3);
    m.avancer(1500);
    const memoire = JSON.parse(JSON.stringify(b.s.sauver()));
    const b2 = m.invite({ memoire });
    b2.s.pret();
    m.avancer(3000);
    expect(b2.s.lire()).toMatchObject({ phase: 'jeu', scores: [1, 1], manche: 1 });
    b2.s.prendre(9);
    m.avancer(1500);
    expect(a.s.lire().scores).toEqual([1, 2]);
  });
  it('revanche : il faut les deux, puis nouvelle graine et score à zéro', () => {
    const m = monde();
    const [a, b] = demarrer(m);
    for (let i = 0; i < OBJECTIF; i += 1) a.s.prendre(i);
    expect(a.s.prendre(20)).toBe(false);
    m.avancer(4000);
    expect([a, b].map((j) => j.s.lire().gagnant)).toEqual([0, 0]);
    const avant = a.s.lire().graine;
    b.s.revanche();
    m.avancer(3000);
    expect(noms(a)).toContain('revanche');
    expect(a.s.lire().phase).toBe('fin');
    a.s.revanche();
    m.avancer(8000);
    for (const j of [a, b]) expect(j.s.lire()).toMatchObject({ phase: 'jeu', manche: 2, scores: [0, 0] });
    expect(a.s.lire().graine).not.toBe(avant);
    expect(b.s.lire().graine).toBe(a.s.lire().graine);
  });
  it('l’adversaire quitte : victoire par abandon', () => {
    const m = monde();
    const [a, b] = demarrer(m);
    a.s.prendre(0);
    b.s.adieu();
    delete m.joueurs.B;
    m.avancer(1000);
    const [nom, issue] = a.evenements.at(-1);
    expect(nom).toBe('fin');
    expect(issue).toMatchObject({ gagnant: 0, abandon: true });
  });
  it.each([1, 2, 3, 4, 5])('un état en retard sur l’au revoir ne fait pas croire à un retour (graine %i)', (graine) => {
    const m = monde({ retard: [20, 1500], graine });
    const [a, b] = demarrer(m);
    m.avancer(4000);
    b.s.adieu();
    m.avancer(6000); // la page de B vit encore un instant et continue de battre
    expect(a.s.lire()).toMatchObject({ phase: 'fin', parti: true, present: false });
    expect(noms(a)).not.toContain('retour');
  });
  it('au revoir dans le salon : pas de fantôme non plus', () => {
    const m = monde({ retard: [20, 1200], graine: 3 });
    const a = m.hote();
    const b = m.invite();
    m.avancer(4000);
    b.s.adieu();
    m.avancer(3000);
    expect(a.s.lire()).toMatchObject({ phase: 'attente', autre: null });
    expect(noms(a).filter((e) => e === 'arrivee')).toHaveLength(1);
  });
  it('un troisième joueur est refusé sans gêner les deux autres', () => {
    const m = monde();
    const [a, b] = demarrer(m);
    const c = m.brancher('C', 'invite', (x) => x + 77);
    c.s.pret();
    m.avancer(4000);
    expect(noms(c)).toContain('complet');
    expect(noms(c)).not.toContain('compte');
    b.s.prendre(4);
    m.avancer(1500);
    expect(a.s.lire().scores).toEqual([0, 1]);
  });
  it('deux hôtes sur le même numéro : seul le dernier arrivé s’efface', () => {
    const m = monde();
    const a = m.hote();
    m.avancer(3000);
    const z = m.brancher('Z', 'hote', (x) => x);
    m.avancer(2000);
    expect(noms(z)).toContain('collision');
    expect(noms(a)).not.toContain('collision');
  });
  it('onglet fermé puis lien rouvert : le joueur reprend sa place dans la manche', () => {
    const m = monde();
    const [a, b] = demarrer(m);
    b.s.prendre(2);
    m.avancer(1000);
    delete m.joueurs.B;
    m.avancer(REMPLACE_MS + 2000);
    const c = m.brancher('C', 'invite', (x) => x + 5);
    m.avancer(1500);
    c.s.pret();
    m.avancer(3000);
    expect(c.s.lire()).toMatchObject({ phase: 'jeu', scores: [0, 1] });
    c.s.prendre(3);
    m.avancer(1500);
    expect(a.s.lire()).toMatchObject({ scores: [0, 2], autre: { nom: 'Joueur C' } });
  });
  it('l’invité s’en va avant le départ : la place se libère tout de suite', () => {
    const m = monde();
    const a = m.hote();
    const b = m.invite();
    m.avancer(1500);
    b.s.adieu();
    delete m.joueurs.B;
    m.avancer(300);
    expect(noms(a)).toContain('adieu');
    const c = m.brancher('C', 'invite', (x) => x);
    m.avancer(1500);
    expect(a.s.lire().autre.nom).toBe('Joueur C');
    expect(noms(c)).not.toContain('complet');
  });
  it('prénom changé dans le salon : l’autre le voit', () => {
    const m = monde();
    const a = m.hote();
    const b = m.invite();
    m.avancer(1500);
    b.s.nommer('Anna');
    m.avancer(1500);
    expect(a.s.lire().autre.nom).toBe('Anna');
  });
  it('« coin coin » moqueur : reçu, et pas en rafale', () => {
    const m = monde();
    const [a, b] = demarrer(m);
    expect([a.s.coin(), a.s.coin()]).toEqual([true, false]);
    m.avancer(500);
    expect(noms(b).filter((e) => e === 'coin')).toHaveLength(1);
  });
});
