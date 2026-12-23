// Météo dessinée : flocons, pluie, pétales, confettis, poussière. Un seul appel de dessin, calculé
// dans le shader en pixels d'écran ; suit les déplacements de la vue pour paraître « dans » la ville.
//
// Peu de particules, petites, jamais jaunes : elles passent devant les canards comme devant les
// leurres et ne doivent gêner ni l'un ni l'autre.
import * as THREE from 'three';
import { hasardDe } from './alea.js';

// nombre pour un écran de téléphone (390 x 844) ; forme : 0 rond, 1 trait, 2 pétale, 3 rectangle
const GENRES = {
  neige: { nombre: 100, forme: 0, taille: [1.7, 4], vitesse: [-14, 48], couleurs: ['#ffffff', '#f1f5ff'], opacite: 0.92 },
  pluie: { nombre: 95, forme: 1, taille: [9, 19], vitesse: [-130, 560], couleurs: ['#dfeaf6', '#ffffff'], opacite: 0.5 },
  petales: { nombre: 40, forme: 2, taille: [3.4, 6], vitesse: [-34, 34], couleurs: ['#ffc4dc', '#ffe3ee', '#f99fc4'], opacite: 0.95 },
  confettis: { nombre: 42, forme: 3, taille: [2.6, 4.6], vitesse: [-8, 40], couleurs: ['#ef4b6c', '#2fb8b0', '#4a7be0', '#ffffff', '#a65fd0'], opacite: 0.95 },
  confettis_rares: { nombre: 16, forme: 3, taille: [2.6, 4.4], vitesse: [-10, 30], couleurs: ['#ef4b6c', '#2fb8b0', '#ffffff', '#a65fd0'], opacite: 0.95 },
  poussiere: { nombre: 34, forme: 0, taille: [1.2, 2.6], vitesse: [-20, 5], couleurs: ['#fff3e4', '#ffe2c8'], opacite: 0.5 },
};

export const METEOS = Object.keys(GENRES);

/** Nombre de particules selon la surface de l'écran (px CSS), plafonné. */
export const nombrePour = (genre, ecran) => Math.round(
  GENRES[genre].nombre * Math.min(3, Math.max(0.6, (ecran.w * ecran.h) / (390 * 844))),
);

export function creerMeteo(genre, uniformes) {
  const g = GENRES[genre];
  if (!g) return null;
  const maximum = g.nombre * 3;
  const h = hasardDe(11);
  const geo = new THREE.InstancedBufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
  geo.setIndex([0, 1, 2, 0, 2, 3]);
  const graines = new Float32Array(maximum * 4);
  const couleurs = new Float32Array(maximum * 3);
  for (let i = 0; i < maximum; i += 1) {
    graines.set([h(), h(), h(), h()], i * 4);
    const c = new THREE.Color(g.couleurs[Math.floor(h() * g.couleurs.length)]);
    couleurs.set([c.r, c.g, c.b], i * 3);
  }
  geo.setAttribute('graine', new THREE.InstancedBufferAttribute(graines, 4));
  geo.setAttribute('teinte', new THREE.InstancedBufferAttribute(couleurs, 3));
  const materiau = new THREE.ShaderMaterial({
    transparent: true,
    depthTest: false,
    depthWrite: false,
    uniforms: {
      uTemps: uniformes.uTemps,
      uEcran: { value: new THREE.Vector2(1, 1) },
      uDecalage: { value: new THREE.Vector2() },
      uTaille: { value: new THREE.Vector2(...g.taille) },
      uVitesse: { value: new THREE.Vector2(...g.vitesse) },
      uEchelle: { value: 1 },
      uOpacite: { value: g.opacite },
    },
    vertexShader: `uniform float uTemps, uEchelle;
uniform vec2 uEcran, uDecalage, uTaille, uVitesse;
attribute vec4 graine;
attribute vec3 teinte;
varying vec2 vP;
varying vec3 vTeinte;
void main() {
  vTeinte = teinte;
  vP = position.xy;
  float taille = mix(uTaille.x, uTaille.y, graine.z) * uEchelle;
  vec2 boite = uEcran + 60.0;
  float profondeur = 0.6 + 0.6 * graine.z;  // les grosses, plus proches, vont plus vite
  vec2 p = graine.xy * boite + vec2(uVitesse.x, -uVitesse.y) * uTemps * profondeur - uDecalage * profondeur;
  ${g.forme === 1 ? '' : 'p.x += 14.0 * sin(uTemps * (0.5 + graine.w) + graine.w * 40.0);'}
  p = mod(p, boite) - 30.0;
  vec2 coin = position.xy;
  ${g.forme === 1 ? `coin = vec2(coin.x * 0.85, coin.y * taille);
  vec2 axe = normalize(vec2(uVitesse.x, -uVitesse.y));
  coin = coin.x * vec2(axe.y, -axe.x) + coin.y * axe;` : `float a = uTemps * (graine.w - 0.5) * 5.0 + graine.w * 30.0;
  ${g.forme === 0 ? '' : 'coin.y *= 0.35 + 0.65 * abs(cos(uTemps * (1.0 + graine.x * 2.0) + graine.y * 9.0));'}
  coin = mat2(cos(a), sin(a), -sin(a), cos(a)) * coin * taille;`}
  gl_Position = vec4((p + coin) / uEcran * 2.0 - 1.0, 0.0, 1.0);
}`,
    fragmentShader: `uniform float uOpacite;
varying vec2 vP;
varying vec3 vTeinte;
void main() {
  float d = ${g.forme === 0 ? 'length(vP)' : g.forme === 2 ? 'length(vP * vec2(1.0, 1.0 + 0.8 * abs(vP.x)))' : '0.0'};
  if (d > 1.0) discard;
  gl_FragColor = vec4(vTeinte, uOpacite);
  #include <colorspace_fragment>
}`,
  });
  const objet = new THREE.Mesh(geo, materiau);
  objet.frustumCulled = false;
  objet.renderOrder = 50;
  return {
    objet,
    maj(vue, ecran) {
      geo.instanceCount = Math.min(maximum, nombrePour(genre, ecran));
      const u = materiau.uniforms;
      u.uEcran.value.set(ecran.w, ecran.h);
      // en vue d'ensemble les particules suivent la carte de loin ; de près, plus vite qu'elle
      u.uDecalage.value.set(vue.u, vue.v).multiplyScalar(Math.min(vue.ppm, 30) * 0.8);
      u.uEchelle.value = Math.min(1.5, 0.75 + vue.ppm / 70);
    },
  };
}
