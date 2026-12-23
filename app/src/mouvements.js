// Mouvements des instances animées (clé "anim" de decor.json, écrite par voyage.py). Fonctions
// pures : temps en secondes -> position et orientation, dans le repère glTF (y vers le haut).
//
//   { t: 'tourne', axe: [x, y, z], v }                      tourne sur place, v en radians par seconde
//   { t: 'orbite', centre, plan, r, phase, v }              nacelle de grande roue : tourne mais reste droite
//   { t: 'chemin', pts, duree, phase, fixe?, allure? }      circuit fermé ; `fixe` : garde son orientation,
//                                                           allure 'chute' : plus vite en bas (montagnes russes)

const ECHANTILLONS = 360; // par circuit : assez pour que la courbe paraisse lisse

/** Point d'une courbe de Catmull-Rom fermée, u dans [0, 1[. */
export function surCourbe(pts, u) {
  const n = pts.length;
  const x = (((u % 1) + 1) % 1) * n;
  const i = Math.floor(x) % n;
  const t = x - Math.floor(x);
  const [a, b, c, d] = [pts[(i - 1 + n) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]];
  return [0, 1, 2].map((k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * t
    + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
    + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t * t * t));
}

/**
 * Prépare un circuit : tableau des instants (0 -> 1) où passe chaque échantillon de la courbe.
 * Vitesse constante, ou « chute » : elle grandit avec la hauteur perdue depuis le sommet.
 */
export function preparerChemin({ pts, allure }) {
  const points = Array.from({ length: ECHANTILLONS + 1 }, (_, i) => surCourbe(pts, i / ECHANTILLONS));
  const sommet = Math.max(...points.map((p) => p[1]));
  const instants = [0];
  for (let i = 1; i <= ECHANTILLONS; i += 1) {
    const [p, q] = [points[i - 1], points[i]];
    const d = Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]);
    const vitesse = allure === 'chute' ? Math.sqrt(2.5 + sommet - (p[1] + q[1]) / 2) : 1;
    instants.push(instants[i - 1] + d / vitesse);
  }
  const total = instants[ECHANTILLONS] || 1;
  return { points, instants: instants.map((t) => t / total) };
}

/** Position et direction (unitaire) sur un circuit préparé, à l'avancement a (0 -> 1, cyclique). */
export function surChemin({ points, instants }, a) {
  const x = ((a % 1) + 1) % 1;
  let bas = 0;
  let haut = ECHANTILLONS;
  while (haut - bas > 1) {
    const m = (bas + haut) >> 1;
    if (instants[m] <= x) bas = m;
    else haut = m;
  }
  const duree = instants[haut] - instants[bas] || 1;
  const t = (x - instants[bas]) / duree;
  const [p, q] = [points[bas], points[haut]];
  const d = [q[0] - p[0], q[1] - p[1], q[2] - p[2]];
  const l = Math.hypot(...d) || 1;
  return { p: p.map((c, k) => c + d[k] * t), dir: d.map((c) => c / l) };
}

/** Lacet et tangage (radians) d'un modèle qui regarde vers +x pour suivre une direction. */
export const orienter = (dir) => ({ lacet: Math.atan2(-dir[2], dir[0]), tangage: Math.asin(Math.max(-1, Math.min(1, dir[1]))) });

/**
 * État d'une instance animée à l'instant `temps`.
 * @param inst {p, r, anim} ; `chemin` : résultat de preparerChemin pour un anim.t === 'chemin'
 * @returns {{p: number[], lacet: number, tangage?: number, axe?: number[], angle?: number}}
 */
export function etat(inst, temps, chemin = null) {
  const { anim } = inst;
  if (anim.t === 'tourne') return { p: inst.p, lacet: inst.r, axe: anim.axe, angle: anim.v * temps };
  if (anim.t === 'orbite') {
    const a = anim.phase + anim.v * temps;
    const h = anim.r * Math.cos(a);
    const [x, y, z] = anim.centre;
    // le plan de la roue contient la verticale et la direction `plan` (rotation autour de y)
    return { p: [x + h * Math.cos(anim.plan), y + anim.r * Math.sin(a), z - h * Math.sin(anim.plan)], lacet: inst.r };
  }
  const { p, dir } = surChemin(chemin, temps / anim.duree + anim.phase);
  if (anim.fixe) return { p, lacet: inst.r };
  const { lacet, tangage } = orienter(dir);
  // un tapis volant ou une mouette penche à peine ; un wagonnet suit ses rails
  return { p, lacet, tangage: anim.allure === 'chute' ? tangage : tangage * 0.5 };
}

/**
 * Rythme des animations de décor : 30 images/s, puis 15, puis plus rien si l'appareil peine.
 * @param rythme {intervalle: ms entre deux images, lentes: nombre d'images lentes d'affilée}
 * @param ecart ms réellement écoulées depuis l'image précédente
 */
export const RYTHME_INITIAL = { intervalle: 33, lentes: 0 };
export const RYTHMES = [33, 66, Infinity];
const LENTES_MAX = 25;

export function ajusterRythme({ intervalle, lentes }, ecart) {
  // au-delà d'une seconde : onglet revenu au premier plan, pas une lenteur
  const lente = ecart > intervalle * 1.9 && ecart < 1000;
  const suite = lente ? lentes + 1 : Math.max(0, lentes - 2);
  if (suite < LENTES_MAX) return { intervalle, lentes: suite };
  return { intervalle: RYTHMES[RYTHMES.indexOf(intervalle) + 1] ?? Infinity, lentes: 0 };
}
