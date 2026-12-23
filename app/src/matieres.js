// Matières dessinées : joints de briques, tuiles, pavés, vaguelettes… calculés dans le shader
// d'après la position dans le monde. Aucune image à charger, traits nets à tous les zooms.
//
// Chaque matériau du bâti porte un nom de couleur du thème Blender ; `motifDe` en déduit le
// motif. `ambiance.json` (clé "matieres") a le dernier mot : à Strasbourg l'asphalte est enneigé.
//
// Règle du jeu : un motif assombrit ou éclaircit un peu la couleur du décor, il ne dessine
// jamais rien de jaune. Les canards et les leurres n'ont pas de motif.

const REGLES = [ // premier motif qui correspond au nom du matériau
  [/^interieur$/, 'fenetres'],
  [/^fenetre_lum$/, 'lumiere'],
  [/^brique|^gres$/, 'brique'],
  [/^tuile/, 'tuiles'],
  [/^(ardoise|zinc|plomb)/, 'ardoises'],
  [/^(trottoir|paves?|dalles|quai|pont)$/, 'dalles'],
  [/^asphalte$/, 'asphalte'],
  [/^(herbe|feuillage2)$/, 'herbe'],
  [/^(eau|glace)/, 'eau'],
  [/^(neige|givre)/, 'neige'],
  [/^(bois|poutre|porte|tronc)/, 'bois'],
  [/^mosaique$/, 'vagues'],
  [/^zellige$/, 'zellige'],
  [/^(terre_battue|gravier|sable|sable_foire|toiture|piste)$/, 'terre'],
  [/^metal$/, 'lames'],
];

export const MOTIFS = ['uni', 'enduit', 'fenetres', 'brique', 'tuiles', 'ardoises', 'dalles', 'asphalte', 'herbe', 'eau',
  'neige', 'bois', 'vagues', 'zellige', 'terre', 'lames', 'lumiere'];

/** Motif d'un matériau du bâti ; `propres` : exceptions de la ville ({matériau: motif}). */
export function motifDe(nom, propres = {}) {
  const voulu = propres[nom];
  if (voulu) return MOTIFS.includes(voulu) ? voulu : 'uni';
  return REGLES.find(([regle]) => regle.test(nom))?.[1] ?? 'uni';
}

const COMMUN = /* glsl */`
uniform float uTemps;
uniform float uPpm;
uniform float uNuages;
varying vec3 vMonde;
float hasard(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}
float bruit(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hasard(i), hasard(i + vec2(1.0, 0.0)), f.x),
             mix(hasard(i + vec2(0.0, 1.0)), hasard(i + vec2(1.0, 1.0)), f.x), f.y);
}
// ombre des nuages qui passent : la même sur le décor, les canards et les leurres
float nuage(vec2 p) {
  float n = bruit(p * 0.028 + uTemps * vec2(0.012, 0.007)) * 0.7 + bruit(p * 0.07 - uTemps * 0.01) * 0.3;
  return 1.0 - 0.13 * uNuages * smoothstep(0.5, 0.62, n);
}
`;

const OUTILS = /* glsl */`
varying vec3 vNormaleM;
uniform float uNuit;
uniform float uPartFenetres;
uniform vec3 uFenetres[3];
// 1 sur un trait de demi-largeur e (mètres), adouci sur un pixel
float trait(float d, float e) { return 1.0 - smoothstep(e, e + 1.0 / uPpm, abs(d)); }
// un détail de p mètres disparaît en douceur quand il ne fait plus que quelques pixels
float net(float p) { return smoothstep(3.5, 9.0, p * uPpm); }
bool plat(vec3 n) { return abs(n.y) > 0.86; }
// coordonnées en mètres sur la surface : horizontale et verticale (ou longueur de pente)
vec2 surface(vec3 m, vec3 n) {
  if (plat(n)) return m.xz;
  float pente = sqrt(max(0.06, 1.0 - n.y * n.y));
  return vec2(abs(n.x) > abs(n.z) ? m.z : m.x, m.y / pente);
}
// joints d'un appareillage de pierres l x h, rangées décalées ; renvoie (joint, hasard de la pierre)
vec2 appareil(vec2 uv, vec2 t, float e) {
  vec2 b = uv / t;
  b.x += 0.5 * mod(floor(b.y), 2.0);
  vec2 c = floor(b), f = fract(b);
  float d = min(min(f.x, 1.0 - f.x) * t.x, min(f.y, 1.0 - f.y) * t.y);
  return vec2(trait(d, e), hasard(c));
}
vec3 pied(vec3 c, vec3 m, vec3 n) {  // les murs s'assombrissent vers le trottoir
  return plat(n) ? c : c * mix(0.80, 1.0, smoothstep(0.0, 2.6, m.y));
}
`;

const FONCTIONS = {
  uni: 'return c;',
  lumiere: 'allumee = max(0.6, uNuit); return c;', // verrières et cadrans, éclairés de l'intérieur
  // crépi : hachures éparses, et la brique qui affleure par endroits
  enduit: /* glsl */`
    vec2 uv = surface(m, n);
    if (plat(n)) return c;
    float usure = bruit(uv * 0.55 + 3.0);
    vec2 a = appareil(uv, vec2(0.62, 0.26), 0.014);
    float zone = smoothstep(0.70, 0.76, usure);
    c = mix(c, c * 0.80, a.x * zone * net(0.26));
    c = mix(c, c * (0.93 + 0.05 * a.y), zone * net(0.26));
    vec2 q = uv / vec2(1.5, 1.1);
    vec2 k = floor(q), f = fract(q) - 0.5;
    float h = hasard(k + 0.5);
    float hachure = step(0.80, h) * step(abs(f.x + f.y * 0.4), 0.16) * trait((f.y + 0.25 * f.x - 0.2 * (h - 0.9) * 10.0) * 1.1, 0.012);
    c = mix(c, c * 0.82, hachure * net(0.30));
    c *= 1.0 - 0.05 * bruit(uv * vec2(1.4, 0.25));
    return pied(c, m, n);`,
  brique: /* glsl */`
    vec2 uv = surface(m, n);
    if (plat(n)) return c;
    vec2 a = appareil(uv, vec2(0.52, 0.22), 0.013);
    c *= mix(1.0, 0.90 + 0.16 * a.y, net(0.22));
    c = mix(c, mix(c, vec3(1.0, 0.92, 0.84), 0.33), a.x * net(0.22));
    return pied(c, m, n);`,
  // écailles : chaque rangée recouvre la suivante, bord arrondi
  tuiles: /* glsl */`
    vec2 uv = surface(m, n);
    if (plat(n)) return c;
    vec2 b = uv / vec2(0.42, 0.36);
    b.x += 0.5 * mod(floor(b.y), 2.0);
    vec2 k = floor(b), f = fract(b);
    float bord = f.y - 0.34 * pow(abs(f.x - 0.5) * 2.0, 2.0);
    float ligne = 1.0 - smoothstep(0.07, 0.07 + 1.0 / (uPpm * 0.36), abs(bord));
    c *= mix(1.0, 0.88 + 0.20 * hasard(k), net(0.36));
    return mix(c, c * 0.62, ligne * net(0.36));`,
  ardoises: /* glsl */`
    vec2 uv = surface(m, n);
    vec2 a = appareil(uv, vec2(0.5, 0.34), 0.013);
    if (plat(n)) return c;
    c *= mix(1.0, 0.92 + 0.14 * a.y, net(0.34));
    return mix(c, c * 0.72, a.x * net(0.34));`,
  dalles: /* glsl */`
    vec2 uv = surface(m, n);
    vec2 a = appareil(uv, plat(n) ? vec2(1.25, 0.84) : vec2(0.9, 0.36), 0.013);
    c *= mix(1.0, 0.95 + 0.09 * a.y, net(0.6));
    c = mix(c, c * 0.80, a.x * net(0.6) * step(0.18, a.y));
    return pied(c, m + vec3(0.0, 1.6, 0.0), n);`,
  asphalte: /* glsl */`
    vec2 k = floor(m.xz * 2.2), f = fract(m.xz * 2.2) - 0.5;
    float h = hasard(k);
    vec2 o = (vec2(hasard(k + 3.1), hasard(k + 7.7)) - 0.5) * 0.6;
    float grain = step(0.62, h) * (1.0 - smoothstep(0.06, 0.06 + 2.2 / uPpm, length(f - o)));
    c *= 0.97 + 0.07 * bruit(m.xz * 0.35);
    float fissure = trait((bruit(m.xz * 0.42 + 9.0) - 0.5) * 2.0, 0.012) * step(0.66, bruit(m.xz * 0.11 + 4.0));
    return mix(c, c * 0.80, max(grain * net(0.25), fissure * net(0.5)));`,
  herbe: /* glsl */`
    c *= 0.94 + 0.12 * step(0.52, bruit(m.xz * 0.32));
    if (!plat(n)) return c * 0.94;
    vec2 k = floor(m.xz / 0.9), f = fract(m.xz / 0.9) - 0.5;
    float h = hasard(k);
    // touffes debout à l'écran : axes de la caméra isométrique
    vec2 q = (f - (vec2(hasard(k + 1.3), hasard(k + 5.9)) - 0.5) * 0.55) * 0.9;
    vec2 e = vec2((q.x - q.y) * 0.7071, -(q.x + q.y) * 0.7071);
    float brin = min(abs(e.x), abs(abs(e.x) - e.y * 0.7));
    float touffe = step(0.42, h) * step(0.0, e.y) * step(e.y, 0.17) * trait(brin, 0.012);
    return mix(c, c * 0.68, touffe * net(0.2));`,
  // deux tons et des vaguelettes blanches qui glissent
  eau: /* glsl */`
    if (!plat(n)) return c * 0.85;
    vec2 p = m.xz;
    float houle = bruit(p * 0.33 + vec2(uTemps * 0.10, -uTemps * 0.06));
    c *= 0.93 + 0.13 * smoothstep(0.42, 0.58, houle);
    vec2 r = vec2((p.x - p.y) * 0.7071, (p.x + p.y) * 0.7071);   // horizontale de l'écran
    vec2 g = vec2(1.9, 0.62);
    float rang = floor(r.y / g.y);
    r.x += rang * 0.83 + 0.25 * sin(uTemps * 0.5 + rang * 1.7);
    vec2 k = vec2(floor(r.x / g.x), rang), f = vec2(fract(r.x / g.x) - 0.5, fract(r.y / g.y) - 0.5) * g;
    float h = hasard(k), vie = sin(uTemps * 0.9 + h * 40.0);
    float vague = step(0.50, h) * step(abs(f.x), 0.20 + 0.30 * h * max(0.0, vie)) * trait(f.y - 0.07 * cos(f.x * 7.0), 0.018);
    return mix(c, vec3(1.0), 0.75 * vague * smoothstep(-0.2, 0.4, vie) * net(0.45));`,
  neige: /* glsl */`
    c = mix(c, c * vec3(0.86, 0.91, 1.0), smoothstep(0.45, 0.62, bruit(m.xz * 0.6 + m.y * 0.4)) * 0.75);
    vec2 k = floor(m.xz * 1.7), f = fract(m.xz * 1.7) - 0.5;
    float h = hasard(k);
    float eclat = step(0.80, h) * (1.0 - smoothstep(0.045, 0.045 + 1.7 / uPpm, length(f - (h - 0.9) * 3.0)));
    return mix(c, c * vec3(0.70, 0.80, 0.98), eclat * net(0.3));`,
  bois: /* glsl */`
    vec2 uv = plat(n) ? m.zx : surface(m, n).yx;
    float l = uv.y / 0.24;
    float d = min(fract(l), 1.0 - fract(l)) * 0.24;
    c *= mix(1.0, 0.92 + 0.14 * hasard(vec2(floor(l), 3.0)), net(0.24));
    c = mix(c, c * 0.70, trait(d, 0.009) * net(0.24));
    float veine = trait(fract(uv.x * 0.6 + hasard(vec2(floor(l), 1.0))) - 0.5, 0.01) * trait(fract(l) - 0.5, 0.2);
    return mix(c, c * 0.80, veine * net(0.24));`,
  // la promenade de Copacabana
  vagues: /* glsl */`
    if (!plat(n)) return c;
    float o = sin(m.x * 1.25 + 1.35 * sin(m.z * 1.9));
    float bord = smoothstep(-1.4 / uPpm, 1.4 / uPpm, o * 0.6);
    c = mix(c * vec3(0.40, 0.42, 0.48), c, mix(0.78, bord, net(1.2)));
    vec2 a = appareil(m.xz, vec2(0.16, 0.16), 0.008);
    return mix(c, c * 0.90, a.x * net(0.16));`,
  zellige: /* glsl */`
    vec2 uv = surface(m, n) / 0.42;
    vec2 q = vec2(uv.x + uv.y, uv.x - uv.y);
    vec2 k = floor(q), f = fract(q);
    float d = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y)) * 0.30;
    float pair = mod(k.x + k.y, 2.0);
    c = mix(c, mix(vec3(0.96, 0.93, 0.87), c * 0.62, step(0.6, hasard(k))), pair * 0.85 * net(0.42));
    return mix(c, c * 0.60, trait(d, 0.012) * net(0.42));`,
  terre: /* glsl */`
    if (!plat(n)) return pied(c, m, n);
    c *= 0.95 + 0.09 * smoothstep(0.40, 0.60, bruit(m.xz * 0.28));
    vec2 k = floor(m.xz * 1.5), f = fract(m.xz * 1.5) - 0.5;
    float h = hasard(k);
    vec2 o = (vec2(hasard(k + 3.1), hasard(k + 7.7)) - 0.5) * 0.7;
    float point = step(0.45, h) * (1.0 - smoothstep(0.05, 0.05 + 1.5 / uPpm, length((f - o) * vec2(1.0, 1.4))));
    return mix(c, c * 0.80, point * net(0.3));`,
  lames: /* glsl */`
    if (plat(n)) return c;
    float d = min(fract(m.y / 0.17), 1.0 - fract(m.y / 0.17)) * 0.17;
    return mix(c, c * 0.72, trait(d, 0.012) * net(0.17));`,
  // fond des niches derrière les vitres : la nuit, des pièces s'allument
  fenetres: /* glsl */`
    vec2 uv = vec2(abs(n.x) > abs(n.z) ? m.z : m.x, m.y - 4.15);
    vec2 k = vec2(floor(uv.x / 2.4), floor(uv.y / 3.0));
    float h = hasard(k + floor(m.xz / 30.0));
    allumee = uNuit * step(h, uPartFenetres);
    vec3 lampe = h < uPartFenetres * 0.45 ? uFenetres[0] : h < uPartFenetres * 0.75 ? uFenetres[1] : uFenetres[2];
    float rideau = 0.90 + 0.10 * step(0.5, fract(uv.x * 2.2));
    return mix(c, lampe * rideau * (0.86 + 0.14 * smoothstep(0.0, 1.6, fract(uv.y / 3.0) * 3.0)), allumee);`,
};

/** Uniformes partagés par tous les matériaux : une seule mise à jour par image. */
/**
 * 0 de loin, 1 au zoom où l'on touche les canards (80 px par mètre). Les effets de lumière
 * (vitres allumées, halos) s'effacent avec : de près, un bec derrière une vitre doit se voir.
 */
export const approche = (ppm) => Math.min(1, Math.max(0, (ppm - 35) / 45));

export function creerUniformes(THREE, ambiance) {
  const f = ambiance.fenetres?.length ? ambiance.fenetres : ['#ffe3c2'];
  return {
    uTemps: { value: 0 },
    uPpm: { value: 10 },
    uApproche: { value: 0 }, // voir approche()
    uNuages: { value: ambiance.motif_ciel === 'etoiles' ? 0 : 1 },
    uNuit: { value: ambiance.nuit ?? 0 },
    uPartFenetres: { value: ambiance.part_fenetres ?? 0.5 },
    uFenetres: { value: [0, 1, 2].map((i) => new THREE.Color(f[i % f.length])) },
  };
}

/** Ajoute un motif à un MeshToonMaterial du bâti. */
export function appliquerMotif(materiau, motif, uniformes) {
  materiau.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniformes);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vMonde;\nvarying vec3 vNormaleM;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
  vMonde = (modelMatrix * vec4(position, 1.0)).xyz;
  vNormaleM = normalize(mat3(modelMatrix) * normal);`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
${COMMUN}${OUTILS}
float allumee = 0.0;
vec3 motif(vec3 c, vec3 m, vec3 n) {${FONCTIONS[motif]}
}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
  diffuseColor.rgb = motif(diffuseColor.rgb, vMonde, normalize(vNormaleM)) * nuage(vMonde.xz);`)
      // une fenêtre allumée ne reçoit pas d'ombre : elle éclaire
      .replace('#include <opaque_fragment>', `outgoingLight = mix(outgoingLight, diffuseColor.rgb, allumee);
#include <opaque_fragment>`);
  };
  materiau.customProgramCacheKey = () => `motif-${motif}`;
  return materiau;
}

/**
 * Numérote les vitres : tous les sommets d'une même face reçoivent le même nombre dans [0, 1[.
 * Les faces d'un glTF aux arêtes vives ne partagent pas de sommet : on suit les triangles.
 */
export function numeroterFaces(index, position) {
  const parent = Array.from({ length: position.count }, (_, i) => i);
  const racine = (i) => {
    let r = i;
    while (parent[r] !== r) {
      parent[r] = parent[parent[r]];
      r = parent[r];
    }
    return r;
  };
  for (let i = 0; i < index.length; i += 3) {
    const r = racine(index[i]);
    parent[racine(index[i + 1])] = r;
    parent[racine(index[i + 2])] = r;
  }
  const numeros = new Float32Array(position.count);
  for (let i = 0; i < position.count; i += 1) numeros[i] = (racine(i) * 0.61803398875) % 1;
  return numeros;
}

/** Vitres : la nuit, certaines pièces sont allumées, chacune d'une couleur chaude ou d'écran de télé. */
export function appliquerVitre(materiau, uniformes) {
  materiau.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniformes);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float numero;\nvarying float vNumero;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n  vNumero = numero;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uNuit, uPartFenetres, uTemps, uApproche;
uniform vec3 uFenetres[3];
varying float vNumero;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
  float part = vNumero / max(uPartFenetres, 0.01);
  vec3 lampe = part < 0.5 ? uFenetres[0] : part < 0.8 ? uFenetres[1] : uFenetres[2];
  // une pièce sur cent, à peu près, s'éteint et se rallume
  float vie = step(0.12, fract(vNumero * 91.0 + uTemps * 0.006));
  // de près, la vitre s'éclaircit : le canard caché derrière garde son jaune, son bec et son œil
  vec4 eteinte = vec4(0.10, 0.12, 0.30, mix(0.35, 0.16, uApproche));
  vec4 soir = part < 1.0 ? mix(eteinte, vec4(lampe, mix(0.60, 0.14, uApproche)), vie) : eteinte;
  diffuseColor = mix(diffuseColor, soir, uNuit);`);
  };
  return materiau;
}

/** GLSL commun aux modèles instanciés (ombre des nuages) ; voir materiauInstances dans scene.js. */
export const GLSL_NUAGE = COMMUN;
