import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { hasardDe } from '../src/alea.js';
import { forceHalos } from '../src/lumieres.js';
import { METEOS, nombrePour } from '../src/meteo.js';
import { MOTIFS, motifDe, numeroterFaces } from '../src/matieres.js';
import {
  RYTHME_INITIAL, RYTHMES, ajusterRythme, etat, orienter, preparerChemin, surChemin, surCourbe,
} from '../src/mouvements.js';
import { axesCamera, limitesCarte } from '../src/vue.js';

const SCENES = join(import.meta.dirname, '../../assets/scenes');
const villes = readdirSync(SCENES);
const lire = (ville, fichier) => JSON.parse(readFileSync(join(SCENES, ville, fichier), 'utf8'));

describe('tirages reproductibles', () => {
  it('même graine, même suite ; autre graine, autre suite', () => {
    const suite = (g) => { const h = hasardDe(g); return [h(), h(), h()]; };
    expect(suite(12345)).toEqual(suite(12345));
    expect(suite(12345)).not.toEqual(suite(12346));
    expect(suite(12345).every((x) => x >= 0 && x < 1)).toBe(true);
  });
  it('valeurs figées : deux versions du jeu doivent tirer pareil', () => {
    const h = hasardDe(1);
    expect(h()).toBeCloseTo(0.6270739405881613, 12);
  });
});

describe('mouvements du décor', () => {
  const carre = [[0, 0, 0], [10, 0, 0], [10, 0, 10], [0, 0, 10]];
  it('la courbe passe par ses points et se referme', () => {
    expect(surCourbe(carre, 0)).toEqual([0, 0, 0]);
    expect(surCourbe(carre, 0.25)).toEqual([10, 0, 0]);
    expect(surCourbe(carre, 1)).toEqual(surCourbe(carre, 0));
  });
  it('vitesse constante sur un circuit plat', () => {
    const c = preparerChemin({ pts: carre });
    const pas = Array.from({ length: 40 }, (_, i) => surChemin(c, i / 40).p);
    const d = pas.map((p, i) => Math.hypot(...p.map((x, k) => x - pas[(i + 1) % 40][k])));
    expect(Math.max(...d) / Math.min(...d)).toBeLessThan(1.15);
  });
  it('montagnes russes : plus vite en bas qu’en haut', () => {
    const c = preparerChemin({ pts: [[0, 0, 0], [10, 12, 0], [20, 0, 0], [10, 0, 10]], allure: 'chute' });
    const vitesse = (a) => Math.hypot(...surChemin(c, a + 0.004).p.map((x, k) => x - surChemin(c, a).p[k]));
    const points = Array.from({ length: 100 }, (_, i) => ({ y: surChemin(c, i / 100).p[1], v: vitesse(i / 100) }));
    const tri = points.sort((a, b) => a.y - b.y);
    const moyenne = (l) => l.reduce((s, x) => s + x.v, 0) / l.length;
    expect(moyenne(tri.slice(0, 20))).toBeGreaterThan(1.5 * moyenne(tri.slice(-20)));
  });
  it('un modèle qui regarde +x s’oriente vers sa direction', () => {
    expect(orienter([1, 0, 0]).lacet).toBeCloseTo(0);
    expect(orienter([0, 0, -1]).lacet).toBeCloseTo(Math.PI / 2);
    expect(orienter([0, 1, 0]).tangage).toBeCloseTo(Math.PI / 2);
  });
  it('une nacelle reste à r du moyeu et garde son orientation', () => {
    const inst = { p: [0, 0, 0], r: 0.7, anim: { t: 'orbite', centre: [5, 12, -3], plan: 0.4, r: 9, phase: 1, v: 0.2 } };
    for (const t of [0, 3, 50]) {
      const e = etat(inst, t);
      expect(Math.hypot(e.p[0] - 5, e.p[1] - 12, e.p[2] + 3)).toBeCloseTo(9);
      expect(e.lacet).toBe(0.7);
    }
  });
  it('toutes les animations des villes sont calculables et restent près de la carte', () => {
    let nombre = 0;
    for (const v of villes) {
      for (const inst of lire(v, 'decor.json').instances.filter((i) => i.anim)) {
        const chemin = inst.anim.t === 'chemin' ? preparerChemin(inst.anim) : null;
        for (const t of [0, 7.3, 1000]) {
          const e = etat(inst, t, chemin);
          expect([...e.p, e.lacet].every(Number.isFinite), `${v} ${inst.type}`).toBe(true);
          expect(Math.max(Math.abs(e.p[0]), Math.abs(e.p[2])), `${v} ${inst.type}`).toBeLessThan(110);
          expect(e.p[1]).toBeGreaterThan(-2);
        }
        nombre += 1;
      }
    }
    expect(nombre).toBeGreaterThan(20);
  });
});

describe('rythme du décor', () => {
  const jouer = (ecart, n, depart = RYTHME_INITIAL) => {
    let r = depart;
    for (let i = 0; i < n; i += 1) r = ajusterRythme(r, ecart);
    return r;
  };
  it('reste à 30 images/s si l’appareil suit', () => expect(jouer(34, 500).intervalle).toBe(RYTHMES[0]));
  it('ralentit puis se fige si l’appareil peine', () => {
    expect(jouer(90, 30).intervalle).toBe(RYTHMES[1]);
    expect(jouer(300, 200).intervalle).toBe(Infinity);
  });
  it('quelques images lentes, ou un retour au premier plan, ne comptent pas', () => {
    expect(jouer(120, 10).intervalle).toBe(RYTHMES[0]);
    expect(jouer(5000, 100).intervalle).toBe(RYTHMES[0]);
  });
});

describe('matières', () => {
  it('le nom du matériau donne le motif ; la ville a le dernier mot', () => {
    expect(motifDe('brique_londres')).toBe('brique');
    expect(motifDe('tuile_neige')).toBe('tuiles');
    expect(motifDe('eau_canal')).toBe('eau');
    expect(motifDe('v_rouge')).toBe('uni');
    expect(motifDe('mur1', { mur1: 'enduit' })).toBe('enduit');
    expect(motifDe('mur1', { mur1: 'inconnu' })).toBe('uni');
  });
  it('le jaune du décor n’a jamais de motif', () => expect(motifDe('jaune')).toBe('uni'));
  it('chaque vitre a son numéro, le même sur toute la vitre', () => {
    const n = numeroterFaces([0, 1, 2, 2, 1, 3, 4, 5, 6], { count: 7 });
    expect(new Set(n.slice(0, 4)).size).toBe(1);
    expect(new Set(n.slice(4)).size).toBe(1);
    expect(n[0]).not.toBe(n[4]);
  });
});

describe('ambiance des villes', () => {
  it.each(villes)('%s : ambiance complète, météo et motifs connus', (v) => {
    const a = lire(v, 'ambiance.json');
    expect(a.ciel).toHaveLength(3);
    expect(a.socle).toHaveLength(2);
    if (a.meteo) expect(METEOS).toContain(a.meteo);
    for (const m of Object.values(a.matieres)) expect(MOTIFS).toContain(m);
  });
  it('plus de particules sur un grand écran, mais pas trop', () => {
    const petit = nombrePour('neige', { w: 390, h: 844 });
    const grand = nombrePour('neige', { w: 3840, h: 2160 });
    expect(grand).toBeGreaterThan(petit);
    expect(grand).toBeLessThanOrEqual(3 * petit);
  });
});

describe('halos', () => {
  it('discrets de loin, francs à zoom moyen, presque éteints quand on cherche un bec', () => {
    expect(forceHalos(3)).toBeLessThan(0.5);
    expect(forceHalos(30)).toBe(1);
    expect(forceHalos(80)).toBeLessThan(0.25);
    expect(forceHalos(200)).toBeCloseTo(forceHalos(80));
  });
});

describe('socle', () => {
  it('la vue descend assez pour le montrer', () => {
    const axes = axesCamera([0.577, 0.577, 0.577]);
    const sans = limitesCarte(120, 30, axes, 0.35);
    const avec = limitesCarte(120, 30, axes, 0.35, 9);
    expect(avec.vMin).toBeLessThan(sans.vMin - 6);
    expect(avec.vMax).toBeCloseTo(sans.vMax);
  });
});
