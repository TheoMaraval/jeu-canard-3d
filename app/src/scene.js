// Rendu Three.js : charge une ville, instancie le kit, les canards et les leurres, applique la vue.
// Seul module (avec main.js) qui dépend de Three.js et du DOM.
//
// Style « dessin » : aplats de couleur en trois paliers (toon), ombres légères,
// et deux sortes de traits d'encre :
//   - les arêtes vives du bâti (EdgesGeometry) : contours des fenêtres, toits, trottoirs ;
//   - une coque noire retournée autour de tout : silhouettes des rondeurs (arbres,
//     passants, canards), dont l'épaisseur reste constante à l'écran.
//
// Tout ce qui est instancié (kit.glb, props.glb) passe par `instancier` : un seul maillage
// par modèle, dont les matériaux T_<rôle> prennent une teinte propre à chaque instance.
//
// L'ambiance de la ville (ambiance.json) règle le ciel, la lumière, la météo et la nuit ; elle
// s'applique de la même façon aux canards et aux leurres. Le décor vit (nuages, roue, tapis
// volants…) à 30 images/s tant que l'appareil suit : voir `animer`.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { EPAISSEUR_SOCLE, creerCiel } from './ciel.js';
import { creerHalos } from './lumieres.js';
import { GLSL_NUAGE, approche, appliquerMotif, appliquerVitre, creerUniformes, motifDe, numeroterFaces } from './matieres.js';
import { creerMeteo } from './meteo.js';
import { RYTHME_INITIAL, ajusterRythme, etat, preparerChemin } from './mouvements.js';
import { axesCamera, limitesCarte } from './vue.js';

const TYPE_CANARD = 'Canard';
const TYPE_CANARD_LOIN = 'Canard_Loin';
const MAT_JAUNE = 'MAT_Jaune';
const MAT_VERRE = 'verre';
const ENCRE = '#1c1b22';
const VERT_TROUVE = new THREE.Color('#35c759');
const HAUTEUR_CENTRE = 0.22; // centre d'un objet au-dessus de son point d'appui, à l'échelle 1 (m)
const DISTANCE_CAMERA = 300;
const ANGLE_ARETE = 50; // degrés : en dessous, pas de trait (flancs des cylindres, sphères)
const ROLES_MAX = 4;
const SEUIL_CONTOURS_PPM = 12; // en dessous, les coques des modèles ne sont pas dessinées
const SEUIL_DECOUPE = 80; // au-delà de ce nombre d'instances, un modèle est découpé par zones
const TAILLE_ZONE = 40; // mètres
const SANS_HALO = /^(Cadre_Ampoules|Carrousel|Roue_|Char_)/; // trop grands pour un seul halo
const HALO_MAX = 1.6; // m : au-delà, la partie lumineuse est une enseigne ou un manège, pas une lampe
const SOUPLES = /^(Arbre_|Palmier|Buisson|Pot_Plante|Massif_Fleurs|Fanion|Linge|Koinobori|Ballons|Cerf_Volant)/; // le vent
const FLOTTANTS = /^(Gondole|Barque|Vaporetto|Voilier)/; // la houle

/** Ambiance par défaut, si une ville n'a pas (encore) d'ambiance.json. */
const AMBIANCE = {
  ciel: ['#7ec4ec', '#bfe2f4', '#fff0da'], motif_ciel: 'nuages', soleil: { couleur: '#fff4e0', force: 1 },
  ambiante: { ciel: '#ffffff', sol: '#efe6d8', force: 2.1 }, nuit: 0, fenetres: ['#ffe3c2'], part_fenetres: 0.5,
  meteo: null, socle: ['#a9876a', '#7f6250'], matieres: {},
};

// Ombrage en trois paliers nets (cel-shading) au lieu d'un dégradé.
const PALIERS = new THREE.DataTexture(new Uint8Array([150, 215, 255]), 3, 1, THREE.RedFormat);
PALIERS.minFilter = THREE.NearestFilter;
PALIERS.magFilter = THREE.NearestFilter;
PALIERS.needsUpdate = true;

async function json(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url} introuvable (${r.status})`);
  return r.json().catch(() => {
    throw new Error(`${url} est absent ou illisible : relancer blender/tout_generer.sh`);
  });
}

/** Matériau « dessin » du bâti à partir d'un matériau glTF. */
function dessin(source, ambiance, uniformes) {
  if (source.name === MAT_VERRE) {
    return appliquerVitre(new THREE.MeshBasicMaterial({
      name: MAT_VERRE, color: '#6fc3ee', transparent: true, opacity: 0.42, depthWrite: false,
    }), uniformes);
  }
  return appliquerMotif(new THREE.MeshToonMaterial({
    gradientMap: PALIERS,
    name: source.name,
    color: source.color,
    polygonOffset: true, // recule les faces d'un cheveu : les traits d'arête passent devant
    polygonOffsetFactor: 1,
    polygonOffsetUnits: 1,
  }), motifDe(source.name, ambiance.matieres), uniformes);
}

/**
 * Mouvement des sommets d'un modèle instancié : le vent penche les feuillages, l'eau berce les
 * barques. Attribut `vie` = (vent, houle), en mètres. Partagé par le modèle et sa coque.
 */
const GLSL_VIE = `
  vec3 origine = (instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  float souffle = sin(uTemps * 1.3 + origine.x * 0.13 + origine.z * 0.09) + 0.5 * sin(uTemps * 3.1 + origine.x * 0.7);
  transformed.xz += vie.x * souffle * vec2(0.8, 0.5);
  transformed.y += vie.y * sin(uTemps * 1.1 + origine.x * 0.4 + origine.z * 0.6);`;

/** Matériau des modèles instanciés : couleur par sommet, ou teinte d'instance selon le rôle. */
function materiauInstances(uniformes) {
  const m = new THREE.MeshToonMaterial({ gradientMap: PALIERS, vertexColors: true });
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniformes);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
${GLSL_NUAGE}
varying float vLueur;
attribute float role;
attribute float lueur;
attribute vec2 vie;
attribute vec3 tint1;
attribute vec3 tint2;
attribute vec3 tint3;
attribute vec3 tint4;`)
      .replace('#include <color_vertex>', `#include <color_vertex>
  if (role > 3.5) vColor.rgb = tint4;
  else if (role > 2.5) vColor.rgb = tint3;
  else if (role > 1.5) vColor.rgb = tint2;
  else if (role > 0.5) vColor.rgb = tint1;
  vec3 pied = (instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  vLueur = lueur;
  // les ampoules scintillent un peu, chacune à son rythme ; le reste passe sous l'ombre des nuages
  vColor.rgb *= lueur > 0.5 ? 0.93 + 0.07 * sin(uTemps * 2.3 + pied.x * 5.0 + pied.z * 3.0) : nuage(pied.xz);`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>${GLSL_VIE}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vLueur;')
      .replace('#include <opaque_fragment>', `outgoingLight = mix(outgoingLight, diffuseColor.rgb, step(0.5, vLueur));
#include <opaque_fragment>`);
  };
  return m;
}

/** Matériau de coque : faces arrière noires, gonflées de `epaisseur` mètres le long des normales. */
function materiauCoque(epaisseur, uniformes) {
  const m = new THREE.MeshBasicMaterial({ color: ENCRE, side: THREE.BackSide });
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uEpaisseur = epaisseur;
    shader.uniforms.uTemps = uniformes.uTemps;
    shader.vertexShader = `uniform float uEpaisseur;\nuniform float uTemps;\nattribute vec2 vie;\n${shader.vertexShader}`.replace(
      '#include <begin_vertex>',
      `#include <begin_vertex>\n  // même trait sur un pigeon géant que sur un pigeon : on compense l'agrandissement
  transformed += normalize(normal) * uEpaisseur / max(1.0, length(instanceMatrix[0].xyz));${GLSL_VIE}`,
    );
  };
  return m;
}

/** Rôle de teinte d'un matériau : T_haut -> "haut", MAT_Jaune -> "jaune", sinon null (couleur fixe). */
function roleDe(materiau) {
  if (materiau.name.startsWith('T_')) return materiau.name.slice(2);
  return materiau.name === MAT_JAUNE ? 'jaune' : null;
}

/** Matériau qui éclaire : néons et ampoules toujours, lampadaires et phares quand il fait sombre. */
const estLumineux = (nom, nuit) => /^(N_|T_lum)/.test(nom) || (nuit > 0.25 && /^K_(Lampe|Phare)$/.test(nom));

/**
 * Fusionne les primitives d'un modèle glTF en une géométrie : attribut `color` (couleur
 * fixe du matériau) et attribut `role` (0 = fixe, 1..4 = teinte d'instance). `lampe` : boîte
 * de la partie lumineuse, pour son halo.
 */
function fusionnerModele(racine, nom, nuit) {
  const noeud = racine.getObjectByName(nom);
  if (!noeud) throw new Error(`modèle « ${nom} » absent du fichier glb`);
  const parties = noeud.isMesh ? [noeud] : noeud.children.filter((c) => c.isMesh);
  const roles = [];
  const defauts = [];
  const boite = new THREE.Box3();
  for (const m of parties) boite.expandByObject(m);
  const hauteur = Math.max(0.1, boite.max.y);
  const lampe = { boite: new THREE.Box3(), role: -1, couleur: null };
  const geometrie = mergeGeometries(parties.map((m) => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', m.geometry.getAttribute('position').clone());
    g.setAttribute('normal', m.geometry.getAttribute('normal').clone());
    g.setIndex(m.geometry.getIndex().clone());
    const n = g.getAttribute('position').count;
    const role = roleDe(m.material);
    let index = 0;
    if (role) {
      if (!roles.includes(role)) {
        roles.push(role);
        defauts.push(m.material.color.clone());
      }
      index = roles.indexOf(role) + 1;
    }
    const c = m.material.color;
    const couleurs = new Float32Array(n * 3);
    for (let i = 0; i < n; i += 1) couleurs.set([c.r, c.g, c.b], i * 3);
    g.setAttribute('color', new THREE.BufferAttribute(couleurs, 3));
    g.setAttribute('role', new THREE.BufferAttribute(new Float32Array(n).fill(index), 1));
    const lueur = estLumineux(m.material.name, nuit);
    g.setAttribute('lueur', new THREE.BufferAttribute(new Float32Array(n).fill(lueur ? 1 : 0), 1));
    if (lueur && m.material.name !== 'K_Phare') {
      m.geometry.computeBoundingBox();
      lampe.boite.union(m.geometry.boundingBox);
      if (!lampe.couleur || index) { // la teinte de l'instance l'emporte sur une couleur fixe
        lampe.role = index - 1;
        lampe.couleur = m.material.color;
      }
    }
    const vie = new Float32Array(n * 2);
    const y = g.getAttribute('position');
    const pendu = boite.max.y < 0.3; // linge et fanions pendent sous leur point d'attache
    for (let i = 0; i < n; i += 1) {
      const t = pendu ? y.getY(i) / Math.min(-0.1, boite.min.y) : y.getY(i) / hauteur;
      if (SOUPLES.test(nom)) vie[i * 2] = 0.022 * hauteur * Math.max(0, t) ** 2 + (pendu ? 0.05 * Math.max(0, t) : 0);
      if (FLOTTANTS.test(nom)) vie[i * 2 + 1] = 0.03;
    }
    g.setAttribute('vie', new THREE.BufferAttribute(vie, 2));
    return g;
  }));
  if (roles.length > ROLES_MAX) throw new Error(`${nom} : ${roles.length} teintes, ${ROLES_MAX} au plus`);
  return { geometrie, roles, defauts, lampe: lampe.couleur ? lampe : null };
}

/**
 * @param options.canards canards à afficher à la place de ceux de placements.json
 *        ([{id, position, rotation, lieu}], comme les objets de placements.json)
 * @param options.capacite emplacements de canards à prévoir (mode « Cacher » : 30)
 */
export async function chargerScene(canvas, info, { canards: fournis = null, capacite = 0 } = {}) {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  } catch {
    throw new Error('WebGL est indisponible sur cet appareil ou ce navigateur.');
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false; // scène statique : l'ombre est calculée une seule fois

  const dossier = `scenes/${info.id}`;
  const loader = new GLTFLoader();
  const [placements, decor, propre, quartier, props, kit] = await Promise.all([
    json(`${dossier}/placements.json`),
    json(`${dossier}/decor.json`),
    json(`${dossier}/ambiance.json`).catch(() => ({})),
    loader.loadAsync(`${dossier}/quartier.glb`),
    loader.loadAsync('props.glb'),
    loader.loadAsync('kit.glb'),
  ]);
  // modèles propres à la ville (gondole, torii…) : seulement si elle en a
  const kitVille = decor.kit ? await loader.loadAsync(`${dossier}/kit.glb`) : null;
  const ambiance = { ...AMBIANCE, ...propre };
  const k = placements.echelle ?? 1;
  const gabarit = placements.gabarit ?? 0.5;

  const scene = new THREE.Scene();
  const uniformes = creerUniformes(THREE, ambiance);
  const epaisseur = { value: 0.02 };
  const coque = materiauCoque(epaisseur, uniformes);
  const teinte = materiauInstances(uniformes);
  const lumieres = []; // lampes à entourer d'un halo
  const mobiles = []; // instances animées : {im, i, inst, chemin}

  // --- bâti -------------------------------------------------------------------
  quartier.scene.updateMatrixWorld(true);
  const opaques = [];
  quartier.scene.traverse((o) => {
    if (!o.isMesh) return;
    const verre = o.material.name === MAT_VERRE;
    o.material = dessin(o.material, ambiance, uniformes);
    o.castShadow = !verre;
    o.receiveShadow = !verre;
    if (verre) {
      o.renderOrder = 2; // après tout ce qui est opaque, canards compris
      const { index, attributes } = o.geometry;
      o.geometry.setAttribute('numero', new THREE.BufferAttribute(numeroterFaces(index.array, attributes.position), 1));
    }
    if (!verre) opaques.push(o);
  });
  scene.add(quartier.scene);

  const fusion = mergeGeometries(opaques.map((o) => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', o.geometry.getAttribute('position').clone());
    g.setAttribute('normal', o.geometry.getAttribute('normal').clone());
    g.setIndex(o.geometry.getIndex().clone());
    return g.applyMatrix4(o.matrixWorld);
  }));
  const traits = new THREE.LineSegments(
    new THREE.EdgesGeometry(fusion, ANGLE_ARETE),
    new THREE.LineBasicMaterial({ color: ENCRE, transparent: true, opacity: 0.6 }),
  );
  scene.add(traits); // le bâti n'a pas de coque : ses arêtes suffisent
  const contours = []; // coques des modèles instanciés, masquées en vue d'ensemble

  // sol clair : murs en aplat
  scene.add(new THREE.HemisphereLight(ambiance.ambiante.ciel, ambiance.ambiante.sol, ambiance.ambiante.force));
  const soleil = new THREE.DirectionalLight(ambiance.soleil.couleur, ambiance.soleil.force);
  soleil.position.set(-70, 130, 90); // sud-ouest : ombres portées vers la droite de l'écran
  soleil.castShadow = true;
  soleil.shadow.mapSize.set(2048, 2048);
  Object.assign(soleil.shadow.camera, { left: -95, right: 95, top: 95, bottom: -95, near: 1, far: 400 });
  soleil.shadow.bias = -0.0004;
  soleil.shadow.normalBias = 0.04;
  soleil.shadow.intensity = 0.4; // ombre de dessin, pas de photo
  scene.add(soleil);

  // --- modèles instanciés -------------------------------------------------------
  const matrice = ({ p, r, s }, facteur = 1) => new THREE.Matrix4().compose(
    new THREE.Vector3(p[0], p[1], p[2]),
    new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), r),
    new THREE.Vector3(s * facteur, s * facteur, s * facteur),
  );

  /**
   * Un InstancedMesh (plus sa coque) pour toutes les instances d'un modèle.
   * @param instances [{p, r, s, c: {rôle: '#hex'}}]
   */
  function instancier(racine, nom, instances) {
    const modele = fusionnerModele(racine, nom, ambiance.nuit);
    noterLumieres(nom, modele, instances);
    if (instances.length <= SEUIL_DECOUPE) return creer(modele, modele.geometrie, instances);
    // Modèle très répété (passants, arbres) : un maillage par zone de la carte. De près,
    // seules les zones à l'écran sont dessinées (élimination par le champ de la caméra).
    const zones = new Map();
    for (const inst of instances) {
      const cle = `${Math.floor(inst.p[0] / TAILLE_ZONE)}:${Math.floor(inst.p[2] / TAILLE_ZONE)}`;
      if (!zones.has(cle)) zones.set(cle, []);
      zones.get(cle).push(inst);
    }
    for (const groupe of zones.values()) creer(modele, modele.geometrie.clone(), groupe);
    return null;
  }

  /** Retient les lampes d'un modèle : une par instance, à sa couleur. */
  function noterLumieres(nom, { lampe, roles }, instances) {
    if (!lampe || SANS_HALO.test(nom)) return;
    const rayon = lampe.boite.getSize(new THREE.Vector3()).length() / 2;
    if (rayon > HALO_MAX) return;
    const milieu = lampe.boite.getCenter(new THREE.Vector3());
    for (const inst of instances) {
      if (inst.anim) continue; // le halo ne suivrait pas
      const hex = lampe.role >= 0 ? inst.c?.[roles[lampe.role]] : null;
      const c = milieu.clone().applyMatrix4(matrice(inst));
      lumieres.push({
        centre: c.toArray(),
        rayon: (nom === 'Ampoule' ? 0.34 : 0.4 + rayon * 1.1) * inst.s,
        couleur: hex ? new THREE.Color(hex) : lampe.couleur.clone(),
        sol: nom.startsWith('Lampadaire') ? inst.p[1] : null,
      });
    }
  }

  function creer({ roles, defauts }, geometrie, instances) {
    const n = instances.length;
    const tints = [];
    for (let j = 0; j < ROLES_MAX; j += 1) {
      const a = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3);
      geometrie.setAttribute(`tint${j + 1}`, a);
      tints.push(a);
    }
    const im = new THREE.InstancedMesh(geometrie, teinte, n);
    const couleur = new THREE.Color();
    instances.forEach((inst, i) => {
      im.setMatrixAt(i, matrice(inst));
      roles.forEach((role, j) => {
        const hex = inst.c?.[role];
        if (hex) couleur.set(hex);
        else couleur.copy(defauts[j]);
        tints[j].setXYZ(i, couleur.r, couleur.g, couleur.b);
      });
    });
    const anime = instances.some((inst) => inst.anim);
    if (anime) {
      instances.forEach((inst, i) => mobiles.push({
        im, i, inst, chemin: inst.anim.t === 'chemin' ? preparerChemin(inst.anim) : null,
      }));
      im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    }
    im.castShadow = !anime; // l'ombre est calculée une seule fois : elle ne suivrait pas
    im.receiveShadow = true;
    const contour = new THREE.InstancedMesh(geometrie, coque, n);
    contour.instanceMatrix = im.instanceMatrix; // mêmes positions, mêmes animations
    im.add(contour); // enfant : suit la visibilité du maillage
    contours.push(contour);
    for (const m of [im, contour]) m.frustumCulled = !anime;
    scene.add(im);
    /** Change la teinte d'un rôle pour une instance. */
    im.userData.teindre = (i, role, c) => {
      const j = roles.indexOf(role);
      if (j < 0) return;
      tints[j].setXYZ(i, c.r, c.g, c.b);
      tints[j].needsUpdate = true;
    };
    /** Rend à un rôle sa teinte par défaut (celle du matériau) pour une instance. */
    im.userData.reteindre = (i, role) => {
      const j = roles.indexOf(role);
      if (j >= 0) im.userData.teindre(i, role, defauts[j]);
    };
    return im;
  }

  const parType = (liste) => {
    const m = new Map();
    for (const o of liste) {
      if (!m.has(o.type)) m.set(o.type, []);
      m.get(o.type).push(o);
    }
    return m;
  };
  for (const [type, instances] of parType(decor.instances)) {
    const racine = kitVille?.scene.getObjectByName(type) ? kitVille.scene : kit.scene;
    const [fixes, animees] = [instances.filter((i) => !i.anim), instances.filter((i) => i.anim)];
    if (fixes.length) instancier(racine, type, fixes);
    if (animees.length) instancier(racine, type, animees);
  }

  const enInstance = (o) => ({ p: o.position, r: o.rotation, s: k });
  const VIDE = { p: [0, -1000, 0], r: 0, s: 0 }; // emplacement libre : hors de vue, taille nulle
  let canards = fournis ?? placements.objets.filter((o) => o.type === TYPE_CANARD);
  const places = Math.max(capacite, canards.length);
  if (places > SEUIL_DECOUPE) throw new Error(`${places} canards : ${SEUIL_DECOUPE} au plus`);
  const emplacements = Array.from({ length: places }, (_, i) => (canards[i] ? enInstance(canards[i]) : VIDE));
  const pres = instancier(props.scene, TYPE_CANARD, emplacements);
  const loin = instancier(props.scene, TYPE_CANARD_LOIN, emplacements);
  // les canards bougent en mode « Cacher » : leur sphère englobante calculée au départ serait fausse
  for (const m of [pres, loin]) {
    m.frustumCulled = false;
    for (const c of m.children) c.frustumCulled = false;
  }
  for (const [type, objets] of parType(placements.objets.filter((o) => o.type !== TYPE_CANARD))) {
    instancier(props.scene, type, objets.map(enInstance));
  }

  // --- caméra orthographique à angle fixe -----------------------------------
  const versCamera = placements.camera.vers_camera;
  const axes = axesCamera(versCamera);
  const boiteVille = new THREE.Box3().setFromObject(quartier.scene);
  const limites = limitesCarte(placements.taille, boiteVille.max.y, axes, gabarit, EPAISSEUR_SOCLE * 0.8);
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 900);
  const base = new THREE.Vector3(...versCamera).multiplyScalar(DISTANCE_CAMERA);
  camera.position.copy(base);
  camera.lookAt(0, 0, 0); // l'orientation ne change plus : la vue ne fait que translater
  const vDroite = new THREE.Vector3(...axes.droite);
  const vHaut = new THREE.Vector3(...axes.haut);

  // --- ce qui vit : ciel, météo, halos, instances animées ----------------------
  const ciel = creerCiel({ ambiance, camera, axes, taille: placements.taille, niveau: boiteVille.min.y, uniformes });
  scene.add(...ciel.objets);
  const meteo = creerMeteo(ambiance.meteo, uniformes);
  if (meteo) scene.add(meteo.objet);
  const halos = creerHalos(lumieres, ambiance.nuit, camera);
  if (halos) scene.add(halos.objet);

  const mPose = new THREE.Matrix4();
  const mPos = new THREE.Vector3();
  const mEch = new THREE.Vector3();
  const mQ = new THREE.Quaternion();
  const mQ2 = new THREE.Quaternion();
  const mAxe = new THREE.Vector3();
  const HAUT = new THREE.Vector3(0, 1, 0);
  const AVANT = new THREE.Vector3(0, 0, 1);
  function poserMobiles(temps) {
    for (const { im, i, inst, chemin } of mobiles) {
      const e = etat(inst, temps, chemin);
      mQ.setFromAxisAngle(HAUT, e.lacet);
      if (e.axe) mQ.multiply(mQ2.setFromAxisAngle(mAxe.set(...e.axe), e.angle));
      if (e.tangage) mQ.multiply(mQ2.setFromAxisAngle(AVANT, e.tangage));
      im.setMatrixAt(i, mPose.compose(mPos.set(...e.p), mQ, mEch.setScalar(inst.s)));
      im.instanceMatrix.needsUpdate = true;
    }
  }

  let derniere = { vue: { u: 0, v: 0, ppm: 10 }, ecran: { w: 1, h: 1 } };
  let temps = 0; // s, temps du décor : n'avance que lorsqu'il est animé
  function preparerImage() {
    uniformes.uTemps.value = temps;
    ciel.maj(temps, derniere.vue, derniere.ecran);
    meteo?.maj(derniere.vue, derniere.ecran);
    halos?.maj(derniere.vue.ppm);
    poserMobiles(temps);
  }

  let enAttente = false;
  function demanderRendu() {
    if (enAttente) return;
    enAttente = true;
    requestAnimationFrame(() => {
      enAttente = false;
      preparerImage();
      renderer.render(scene, camera);
    });
  }

  // Le décor bouge à 30 images/s ; un appareil qui ne suit pas passe à 15, puis le décor se fige
  // et le jeu ne dessine plus que lorsque la vue change, comme avant.
  let rythme = matchMedia('(prefers-reduced-motion: reduce)').matches
    ? { intervalle: Infinity, lentes: 0 } : RYTHME_INITIAL;
  let precedente = 0;
  function animer(t) {
    if (rythme.intervalle === Infinity) return;
    requestAnimationFrame(animer);
    const ecart = t - precedente;
    if (ecart < rythme.intervalle - 4) return; // -4 ms : un écran à 60 Hz ne tombe jamais juste
    precedente = t;
    if (ecart > 1000) return; // onglet revenu au premier plan
    temps += ecart / 1000;
    rythme = ajusterRythme(rythme, ecart);
    demanderRendu();
  }
  requestAnimationFrame((t) => {
    precedente = t;
    animer(t);
  });

  let taille = '';
  function appliquerVue(vue, ecran, revele) {
    // redimensionner efface l'image et réalloue les tampons : seulement si l'écran a changé
    if (taille !== `${ecran.w}x${ecran.h}`) {
      renderer.setSize(ecran.w, ecran.h, false);
      taille = `${ecran.w}x${ecran.h}`;
    }
    derniere = { vue, ecran };
    uniformes.uPpm.value = vue.ppm * renderer.getPixelRatio();
    uniformes.uApproche.value = approche(vue.ppm);
    const dw = ecran.w / (2 * vue.ppm);
    const dh = ecran.h / (2 * vue.ppm);
    Object.assign(camera, { left: -dw, right: dw, top: dh, bottom: -dh });
    camera.updateProjectionMatrix();
    camera.position.copy(base).addScaledVector(vDroite, vue.u).addScaledVector(vHaut, vue.v);
    // traits : fins et discrets en vue d'ensemble, francs de près
    const px = Math.min(1.5, Math.max(0.45, vue.ppm / 45));
    epaisseur.value = px / vue.ppm;
    traits.material.opacity = Math.min(0.85, Math.max(0.22, 0.15 + vue.ppm / 70));
    // en vue d'ensemble un contour ferait moins d'un pixel : on économise la moitié des triangles
    const avecContours = vue.ppm >= SEUIL_CONTOURS_PPM;
    for (const c of contours) c.visible = avecContours;
    pres.visible = revele;
    loin.visible = !revele;
    demanderRendu();
  }

  /** Courte animation d'un canard (trouvé, ou posé en mode « Cacher »). */
  function rebondir(index) {
    const cible = canards[index];
    const debut = performance.now();
    const pas = (t) => {
      if (canards[index] !== cible) return; // retiré ou remplacé entre-temps
      const a = Math.min(1, (t - debut) / 380);
      const mat = matrice(enInstance(cible), 1 + 0.7 * Math.sin(Math.PI * a));
      for (const m of [pres, loin]) {
        m.setMatrixAt(index, mat);
        m.instanceMatrix.needsUpdate = true;
      }
      demanderRendu();
      if (a < 1) requestAnimationFrame(pas);
    };
    requestAnimationFrame(pas);
  }

  /** Passe un canard en vert (ou dans la couleur de l'adversaire) ; `rebond` joue une courte animation. */
  function marquerTrouve(id, rebond = false, couleur = null) {
    const index = canards.findIndex((c) => c.id === id);
    if (index < 0) return;
    for (const m of [pres, loin]) m.userData.teindre(index, 'jaune', couleur ? new THREE.Color(couleur) : VERT_TROUVE);
    if (rebond) rebondir(index);
    else demanderRendu();
  }

  /** Mode « Cacher » : remplace les canards affichés ; les emplacements en trop sont vidés. */
  function placerCanards(liste) {
    if (liste.length > places) throw new Error(`${liste.length} canards pour ${places} emplacements`);
    canards = liste;
    for (let i = 0; i < places; i += 1) {
      for (const m of [pres, loin]) m.userData.reteindre(i, 'jaune'); // un emplacement réutilisé n'est plus vert
      const mat = matrice(canards[i] ? enInstance(canards[i]) : VIDE);
      for (const m of [pres, loin]) m.setMatrixAt(i, mat);
    }
    for (const m of [pres, loin]) m.instanceMatrix.needsUpdate = true;
    renderer.shadowMap.needsUpdate = true; // les ombres suivent les canards
    demanderRendu();
  }

  // --- repères des cachettes libres (mode « Cacher » seulement, créés à la demande) ---
  // Jusqu'à ~4 800 repères par ville : géométrie indexée et légère (36 triangles), et seules
  // les cachettes libres sont dessinées (instances compactées en tête, `count` ajusté).
  let reperes = null;
  let reperesCentres = [];
  const NB_ROND = 12; // segments : assez rond pour un repère de ~11 px
  const RAYON_REPERE = 0.14; // m : ~11 px au zoom de révélation
  const DECALAGE_REPERE = 0.15; // m vers la caméra : évite le z-fighting avec la surface

  /** Géométrie d'un repère : disque blanc cerclé d'encre, dans le plan XY (face à la caméra). */
  function geometrieRepere() {
    const disque = new THREE.CircleGeometry(RAYON_REPERE * 0.72, NB_ROND);
    const anneau = new THREE.RingGeometry(RAYON_REPERE * 0.72, RAYON_REPERE, NB_ROND);
    // les deux sont indexées : mergeGeometries les fusionne telles quelles (sommets partagés)
    const teinte = (g, couleur) => {
      const c = new THREE.Color(couleur);
      const n = g.attributes.position.count;
      const couleurs = new Float32Array(n * 3);
      for (let i = 0; i < n; i += 1) couleurs.set([c.r, c.g, c.b], i * 3);
      g.setAttribute('color', new THREE.BufferAttribute(couleurs, 3));
      return g;
    };
    const g = mergeGeometries([teinte(disque, '#ffffff'), teinte(anneau, ENCRE)]);
    disque.dispose();
    anneau.dispose();
    return g;
  }

  /** Crée un repère par centre (un seul maillage instancié) ; cachés tant que `majReperes` n'est pas appelé. */
  function creerReperes(centres) {
    if (reperes) {
      scene.remove(reperes);
      reperes.dispose(); // ne libère que les matrices d'instance
      reperes.geometry.dispose();
      reperes.material.dispose();
    }
    reperesCentres = centres;
    // depthWrite : le rond cache les traits d'encre dessinés après lui (transparents) ;
    // le décalage vers la caméra suffit contre le z-fighting
    const materiau = new THREE.MeshBasicMaterial({ vertexColors: true });
    reperes = new THREE.InstancedMesh(geometrieRepere(), materiau, Math.max(1, centres.length));
    reperes.frustumCulled = false; // les instances changent : la sphère englobante calculée au départ serait fausse
    reperes.renderOrder = 10; // en dernier parmi les opaques, avant le verre et les traits
    reperes.visible = false;
    scene.add(reperes);
    majReperes([]);
  }

  /**
   * Affiche uniquement les repères des cachettes `libres` (numéros). Les instances sont
   * compactées : l'instance i porte le repère de `libres[i]` (pas du numéro i) ; les repères
   * ne servent pas au picking (l'aimant travaille sur les cachettes elles-mêmes).
   */
  function majReperes(libres) {
    if (!reperes) return;
    const q = camera.quaternion; // orientation fixe : les ronds font face à la caméra
    const m = new THREE.Matrix4();
    const decalage = new THREE.Vector3(...versCamera).normalize().multiplyScalar(DECALAGE_REPERE);
    const p = new THREE.Vector3();
    const un = new THREE.Vector3(1, 1, 1);
    let n = 0;
    for (const numero of libres) {
      const centre = reperesCentres[numero];
      if (!centre) continue;
      m.compose(p.set(...centre).add(decalage), q, un);
      reperes.setMatrixAt(n, m);
      n += 1;
    }
    reperes.count = n; // seules les n premières instances sont dessinées
    reperes.instanceMatrix.needsUpdate = true;
    demanderRendu();
  }

  /** Montre ou cache l'ensemble des repères (selon le zoom de révélation). */
  function afficherReperes(visible) {
    if (!reperes || reperes.visible === visible) return;
    reperes.visible = visible;
    demanderRendu();
  }

  renderer.shadowMap.needsUpdate = true;

  return {
    info,
    axes,
    limites,
    gabarit,
    appliquerVue,
    marquerTrouve,
    placerCanards,
    creerReperes,
    majReperes,
    afficherReperes,
    rebondir,
    demanderRendu,
    /** Centres des canards dans le repère du monde, pour le picking. */
    get canards() {
      return canards.map((c) => ({
        id: c.id, lieu: c.lieu, centre: [c.position[0], c.position[1] + HAUTEUR_CENTRE * k, c.position[2]],
      }));
    },
    stats: () => ({
      ...renderer.info.render, objets: placements.objets.length, decor: decor.instances.length, rythme: rythme.intervalle,
    }),
    /**
     * Photo de la ville avec une vue donnée, sans l'interface (vignettes de l'accueil, voir docs/05).
     * @returns {string} image en data URL
     */
    photo(vue, l, h, type = 'image/webp', qualite = 0.82) {
      const { vue: v0, ecran: e0 } = derniere;
      appliquerVue(vue, { w: l, h }, false);
      preparerImage();
      renderer.render(scene, camera);
      const image = canvas.toDataURL(type, qualite);
      appliquerVue(v0, e0, false);
      return image;
    },
    contexte: renderer.getContext(), // pour la mesure de fluidité (nom de la puce graphique)
    /**
     * Mesure de fluidité : dessine `n` images d'affilée avec la vue actuelle et renvoie la
     * durée de chacune (ms), carte graphique comprise (la lecture d'un pixel attend la fin).
     */
    chronometrerRendu(n = 15) {
      const gl = renderer.getContext();
      const pixel = new Uint8Array(4);
      const durees = [];
      for (let i = 0; i < n; i += 1) {
        const t = performance.now();
        preparerImage();
        renderer.render(scene, camera);
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
        durees.push(performance.now() - t);
      }
      return durees;
    },
  };
}
