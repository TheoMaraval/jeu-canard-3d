// Ciel dessiné, nuages et socle : la ville est une maquette posée sur un gros bloc de terre qui
// flotte. Tout est généré (aucune image) ; rien de jaune, rien ne passe devant la ville.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { hasardDe } from './alea.js';

const ENCRE = '#1c1b22';
export const EPAISSEUR_SOCLE = 11; // m sous le trottoir, prise en compte par les limites de la vue
const FOND = 450; // m derrière le centre de la carte : tout passe devant les nuages

/** Dégradé en aplats ondulés, plus des étoiles la nuit. Remplit l'écran, derrière tout. */
function creerFond(ambiance, uniformes) {
  const [haut, milieu, bas] = ambiance.ciel.map((c) => new THREE.Color(c));
  const materiau = new THREE.ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    uniforms: {
      uTemps: uniformes.uTemps,
      uHaut: { value: haut },
      uMilieu: { value: milieu },
      uBas: { value: bas },
      uEtoiles: { value: ambiance.motif_ciel === 'etoiles' ? 1 : 0 },
      uEcran: { value: new THREE.Vector2(1, 1) },
      uDecalage: { value: new THREE.Vector2() },
    },
    vertexShader: `varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }`,
    fragmentShader: `uniform float uTemps, uEtoiles;
uniform vec3 uHaut, uMilieu, uBas;
uniform vec2 uEcran, uDecalage;
varying vec2 vUv;
float h(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
void main() {
  vec2 px = vUv * uEcran + uDecalage;
  float t = vUv.y + 0.012 * sin(px.x * 0.012) + 0.008 * sin(px.x * 0.031 + 2.0);
  t = (floor(t * 9.0) + smoothstep(0.92, 1.0, fract(t * 9.0))) / 9.0;
  vec3 c = t < 0.45 ? mix(uBas, uMilieu, t / 0.45) : mix(uMilieu, uHaut, (t - 0.45) / 0.55);
  vec2 k = floor(px / 46.0), f = fract(px / 46.0) - 0.5;
  float a = h(k);
  vec2 q = (f - (vec2(h(k + 1.7), h(k + 9.1)) - 0.5) * 0.6) * 46.0;
  float taille = 1.4 + 3.2 * a * (0.7 + 0.3 * sin(uTemps * 1.6 + a * 50.0));
  // étoile à quatre branches
  float etoile = step(0.62, a) * (1.0 - smoothstep(taille - 0.8, taille, pow(sqrt(abs(q.x)) + sqrt(abs(q.y)), 2.0)));
  c = mix(c, vec3(1.0, 0.97, 0.96), etoile * uEtoiles * smoothstep(0.25, 0.7, vUv.y));
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`,
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), materiau);
  m.renderOrder = -10;
  m.frustumCulled = false;
  return m;
}

/** Un nuage de BD : disques d'encre, puis disques clairs, puis ventre ombré. Plan XY, base à y = 0. */
function geometrieNuage(graine, clair, ombre) {
  const h = hasardDe(graine);
  const n = 4 + Math.floor(h() * 2);
  const boules = Array.from({ length: n }, (_, i) => {
    const t = (i / (n - 1)) * 2 - 1;
    return { x: t * 5.4, r: 1.5 + (1 - t * t) * (1.5 + h()), dy: h() * 0.5 };
  });
  const parties = [];
  const disque = (x, y, r, z, couleur, aplati = 1) => {
    const g = new THREE.CircleGeometry(r, 28);
    g.scale(1, aplati, 1);
    g.translate(x, y, z);
    const c = new THREE.Color(couleur);
    const n1 = g.attributes.position.count;
    const tab = new Float32Array(n1 * 3);
    for (let i = 0; i < n1; i += 1) tab.set([c.r, c.g, c.b], i * 3);
    g.setAttribute('color', new THREE.BufferAttribute(tab, 3));
    g.deleteAttribute('uv');
    g.deleteAttribute('normal');
    parties.push(g);
  };
  for (const b of boules) disque(b.x, b.r * 0.55 + b.dy, b.r + 0.22, 0, ENCRE);
  for (const b of boules) disque(b.x, b.r * 0.55 + b.dy, b.r, 0.5, ombre);
  for (const b of boules) disque(b.x - 0.12, b.r * 0.55 + b.dy + 0.42, b.r * 0.9, 1, clair);
  return mergeGeometries(parties);
}

const melange = (a, b, t) => `#${new THREE.Color(a).lerp(new THREE.Color(b), t).getHexString()}`;

/**
 * Nuages : derrière la ville (ils défilent lentement, plus lentement que la ville quand on
 * glisse) et quelques-uns devant le bas du socle, qui le font flotter.
 */
function creerNuages(ambiance, camera, axes, taille) {
  const nuit = ambiance.nuit ?? 0;
  const gris = ambiance.motif_ciel === 'nuages_gris' ? 0.3 : 0;
  const clair = melange(melange('#ffffff', '#8792a3', gris), ambiance.ciel[2], 0.1 + nuit * 0.55);
  const ombre = melange(clair, ambiance.ciel[0], 0.28);
  const materiau = new THREE.MeshBasicMaterial({ vertexColors: true });
  const groupe = new THREE.Group();
  groupe.quaternion.copy(camera.quaternion);
  const h = hasardDe(7);
  const d = taille / 2;
  const largeur = d * Math.SQRT2; // demi-diagonale : la carte vue de coin
  const geometries = [1, 2, 3].map((g) => geometrieNuage(g, clair, ombre));
  const loin = [];
  const nombre = nuit > 0.5 ? 8 : 15;
  for (let i = 0; i < nombre; i += 1) {
    const m = new THREE.Mesh(geometries[i % 3], materiau);
    m.userData = { u: (h() * 2 - 1) * largeur * 1.6, v: (h() * 2 - 1) * largeur * 0.95, vitesse: 0.25 + h() * 0.5 };
    const e = 0.9 + h() * 1.3;
    m.scale.set(h() < 0.5 ? e : -e, e, 1);
    if (m.scale.x < 0) m.scale.x = e; // une échelle négative retournerait les faces
    groupe.add(m);
    loin.push(m);
  }
  // le long des deux bords visibles, sous le niveau du sol : v du bord = -(largeur - |u|) / sqrt(3)
  const pres = [];
  for (let i = 0; i < 10; i += 1) {
    const u = ((i + 0.2 + 0.6 * h()) / 10 * 2 - 1) * largeur * 1.02;
    const bord = -Math.max(0, largeur - Math.abs(u)) / Math.sqrt(3);
    const m = new THREE.Mesh(geometries[(i * 2 + 1) % 3], materiau);
    const e = 0.7 + h() * 0.95;
    m.scale.set(e, e, 1);
    m.userData = { u, v: bord - EPAISSEUR_SOCLE * 0.72 - 3.2 * e - h() * 1.5, phase: h() * 6 };
    groupe.add(m);
    pres.push(m);
  }
  for (const m of [...loin, ...pres]) m.renderOrder = -5;
  return {
    objet: groupe,
    maj(temps, vue) {
      const glisse = 0.35; // part du déplacement de la vue que suivent les nuages lointains
      const tour = largeur * 3.4;
      for (const m of loin) {
        const { u, v, vitesse } = m.userData;
        const x = ((((u + temps * vitesse + tour / 2) % tour) + tour) % tour) - tour / 2;
        m.position.set(x + vue.u * glisse, v + vue.v * glisse, -FOND);
      }
      // devant : 200 m vers la caméra, mais toujours plus bas à l'écran que le bord de la carte
      for (const m of pres) m.position.set(m.userData.u + Math.sin(temps * 0.12 + m.userData.phase) * 0.9, m.userData.v, 200);
    },
  };
}

/** Flanc du socle : bande verticale le long d'un bord, au bas déchiqueté. */
function bande(longueur, h) {
  const pas = 48;
  const position = [];
  const index = [];
  let bas = -EPAISSEUR_SOCLE * 0.8;
  for (let i = 0; i <= pas; i += 1) {
    const t = i / pas;
    if (i > 0 && i < pas) bas = -EPAISSEUR_SOCLE * (0.62 + 0.26 * Math.sin(t * Math.PI) + 0.12 * h());
    else bas = -EPAISSEUR_SOCLE * 0.72; // même hauteur aux coins : les deux flancs se rejoignent
    position.push(t * longueur, 0, 0, t * longueur, bas, 0);
    if (i < pas) index.push(2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 2, 2 * i + 1, 2 * i + 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  g.setIndex(index);
  return g;
}

/**
 * Socle : terre, strates, cailloux et quelques trésors enterrés (des os, un trésor, un fossile de
 * canard…). `eau` : 'canal', ou largeur en mètres de la mer côté sud.
 */
function creerSocle(ambiance, taille, niveau, uniformes) {
  const [dessus, dessous] = ambiance.socle.map((c) => new THREE.Color(c));
  const mer = typeof ambiance.eau === 'number' ? ambiance.eau : 0;
  const materiau = (est) => new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: {
      uTemps: uniformes.uTemps,
      uPpm: uniformes.uPpm,
      uDessus: { value: dessus },
      uDessous: { value: dessous },
      uEncre: { value: new THREE.Color(ENCRE) },
      uEau: { value: new THREE.Color(ambiance.eau === 'canal' ? '#3fa79c' : '#38a9cf') },
      // la mer : tout le flanc sud, et les derniers mètres du flanc est (qui commence au sud)
      uMer: { value: ambiance.eau === 'canal' ? taille + 1 : est ? mer : mer ? taille + 1 : 0 },
      uLumiere: { value: (est ? 0.82 : 1) * (1 - 0.35 * (ambiance.nuit ?? 0)) },
    },
    vertexShader: `varying vec2 vP;
void main() { vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `uniform float uTemps, uPpm, uMer, uLumiere;
uniform vec3 uDessus, uDessous, uEncre, uEau;
varying vec2 vP;
float h(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float trait(float d, float e) { return 1.0 - smoothstep(e, e + 1.0 / uPpm, abs(d)); }
float seg(vec2 p, vec2 a, vec2 b) { vec2 q = p - a, d = b - a; return length(q - d * clamp(dot(q, d) / dot(d, d), 0.0, 1.0)); }
// fossile de canard : tête ronde, bec, colonne, côtes
float fossile(vec2 p) {
  float d = abs(length(p - vec2(1.25, 0.75)) - 0.34);
  d = min(d, length(p - vec2(1.33, 0.82)) - 0.02);
  d = min(d, min(seg(p, vec2(1.56, 0.84), vec2(2.05, 0.70)), seg(p, vec2(1.56, 0.62), vec2(2.05, 0.70))));
  d = min(d, min(seg(p, vec2(1.05, 0.48), vec2(0.55, 0.0)), seg(p, vec2(0.55, 0.0), vec2(-1.0, 0.18))));
  for (int i = 0; i < 5; i++) {
    float x = -0.75 + float(i) * 0.28;
    d = min(d, seg(p, vec2(x, 0.14 - float(i) * 0.03), vec2(x + 0.10, -0.52 + abs(float(i) - 2.0) * 0.10)));
  }
  d = min(d, seg(p, vec2(-1.0, 0.18), vec2(-1.35, 0.55)));
  return d;
}
void main() {
  float x = vP.x, y = -vP.y;
  float onde = 0.35 * sin(x * 0.23) + 0.18 * sin(x * 0.71 + 1.0);
  float couche = y + onde;
  vec3 c = mix(uDessus, uDessous, step(3.2, couche) * 0.55 + step(6.0, couche) * 0.45);
  float lignes = trait(couche - 3.2, 0.05) + trait(couche - 6.0, 0.05);
  // racines et petits traits de terre
  vec2 k = floor(vec2(x / 1.7, couche / 0.8)), f = (fract(vec2(x / 1.7, couche / 0.8)) - 0.5) * vec2(1.7, 0.8);
  float a = h(k);
  c = mix(c, c * 0.8, step(0.55, a) * step(abs(f.x), 0.35 * a) * trait(f.y, 0.035));
  // cailloux
  k = floor(vP / 3.1); f = (fract(vP / 3.1) - 0.5) * 3.1; a = h(k + 3.3);
  vec2 q = f - (vec2(h(k + 1.1), h(k + 2.2)) - 0.5) * 1.4;
  float r = 0.25 + 0.5 * a, d = length(q * vec2(0.8, 1.15) + 0.06 * sin(q.yx * 7.0)) - r;
  if (a > 0.66 && y > 1.4) {
    c = mix(c, mix(uDessus, vec3(0.86, 0.83, 0.82), 0.3) * (q.y > 0.1 * r ? 1.06 : 0.88), 1.0 - smoothstep(0.0, 1.0 / uPpm, d));
    lignes += trait(d, 0.045);
  }
  // un seul fossile, bien enterré
  vec2 p = (vP - vec2(31.0, -5.0)) / 1.5;
  if (abs(p.x) < 2.4 && abs(p.y) < 1.4) {
    float e = fossile(p) * 1.5;
    c = mix(c, vec3(0.95, 0.90, 0.84), 1.0 - smoothstep(0.10, 0.10 + 1.0 / uPpm, e));
    lignes += trait(e - 0.12, 0.03);
  }
  // l'eau, en coupe : une bande claire qui ondule
  if (x < uMer) {
    float fond = 2.6 + 0.3 * sin(x * 0.4);
    if (y < fond) {
      c = mix(uEau, uEau * 0.72, step(1.2 + 0.12 * sin(x * 0.9 + uTemps * 0.7), y));
      vec2 b = vec2(x / 2.3, (y - uTemps * -0.25) / 1.1);
      vec2 g = (fract(b) - 0.5) * vec2(2.3, 1.1);
      float z = h(floor(b) + 5.0);
      c = mix(c, vec3(1.0), 0.5 * step(0.7, z) * trait(length(g) - 0.10, 0.025));
    }
    lignes = max(lignes * step(fond, y), trait(y - fond, 0.05));
  }
  c = mix(c * uLumiere, uEncre, clamp(lignes, 0.0, 1.0) * 0.75 * smoothstep(2.0, 6.0, uPpm));
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`,
  });
  const d = taille / 2;
  const groupe = new THREE.Group();
  const h = hasardDe(3);
  const sud = new THREE.Mesh(bande(taille, h), materiau(false));
  sud.position.set(-d, niveau, d);
  const est = new THREE.Mesh(bande(taille, h), materiau(true));
  est.position.set(d, niveau, d);
  est.rotation.y = Math.PI / 2; // x du flanc -> -z : part du coin sud-est vers le nord
  groupe.add(sud, est);
  // silhouette à l'encre
  const encre = new THREE.LineBasicMaterial({ color: ENCRE });
  for (const m of [sud, est]) {
    const p = m.geometry.attributes.position;
    const points = [];
    for (let i = 1; i < p.count; i += 2) points.push(new THREE.Vector3().fromBufferAttribute(p, i));
    points.unshift(new THREE.Vector3().fromBufferAttribute(p, 0));
    points.push(new THREE.Vector3().fromBufferAttribute(p, p.count - 2));
    m.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), encre));
  }
  return groupe;
}

/**
 * @param niveau hauteur (m) du dessous de la ville, d'où part le socle
 * @returns {{objets, maj(temps, vue, ecran)}} `maj` à appeler avant chaque image
 */
export function creerCiel({ ambiance, camera, axes, taille, niveau, uniformes }) {
  const fond = creerFond(ambiance, uniformes);
  const nuages = creerNuages(ambiance, camera, axes, taille);
  const socle = creerSocle(ambiance, taille, niveau, uniformes);
  return {
    objets: [fond, nuages.objet, socle],
    maj(temps, vue, ecran) {
      fond.material.uniforms.uEcran.value.set(ecran.w, ecran.h);
      fond.material.uniforms.uDecalage.value.set(vue.u, vue.v).multiplyScalar(3);
      nuages.maj(temps, vue);
    },
  };
}
