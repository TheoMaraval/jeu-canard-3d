// Halos des lampes, enseignes et guirlandes : deux disques nets, comme un reflet dessiné à
// l'encre claire, ajoutés à l'image. Et, sous les lampadaires, une flaque de lumière au sol.
import * as THREE from 'three';
import { approche } from './matieres.js';

/**
 * Force des halos selon le zoom (px par mètre). De loin, des centaines se superposent : on les
 * adoucit. De près, un halo couvrirait tout l'écran et délaverait un canard derrière une vitre :
 * il s'efface aux trois quarts avant le zoom où l'on touche les canards (80 px/m).
 */
export function forceHalos(ppm) {
  return Math.min(1, 0.35 + ppm / 38) * (1 - 0.78 * approche(ppm));
}

/** Une lumière du décor : {centre: [x, y, z], rayon (m), couleur: THREE.Color, sol: y du sol ou null}. */
export function creerHalos(lumieres, force, camera) {
  if (!lumieres.length || force <= 0) return null;
  const groupe = new THREE.Group();
  const materiaux = [];
  const materiau = (opacite, bords) => {
    const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { uForce: { value: opacite * force } },
    vertexShader: `varying vec2 vP;
varying vec3 vTeinte;
void main() {
  vP = position.xy;
  vTeinte = instanceColor;
  gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0);
}`,
    fragmentShader: `uniform float uForce;
varying vec2 vP;
varying vec3 vTeinte;
void main() {
  float d = length(vP), f = fwidth(d);
  float a = (1.0 - smoothstep(1.0 - f, 1.0, d)) * ${bords[0]} + (1.0 - smoothstep(0.62 - f, 0.62, d)) * ${bords[1]};
  gl_FragColor = vec4(vTeinte * a * uForce, 1.0);
  #include <colorspace_fragment>
}`,
    });
    materiaux.push({ mat, opacite });
    return mat;
  };
  const poser = (liste, mat, transformer) => {
    if (!liste.length) return;
    const m = new THREE.InstancedMesh(new THREE.CircleGeometry(1, 24), mat, liste.length);
    const matrice = new THREE.Matrix4();
    liste.forEach((l, i) => {
      m.setMatrixAt(i, transformer(l, matrice));
      m.setColorAt(i, l.couleur);
    });
    m.renderOrder = 5;
    groupe.add(m);
  };
  const p = new THREE.Vector3();
  const e = new THREE.Vector3();
  const versCamera = new THREE.Vector3(0, 0, 1).applyQuaternion(camera.quaternion);
  poser(lumieres, materiau(0.115, ['0.5', '0.7']), (l, m) => {
    // 1,45 rayon vers la caméra : ainsi le disque ne coupe ni le mur ni le sol
    p.set(...l.centre).addScaledVector(versCamera, l.rayon * 1.45);
    return m.compose(p, camera.quaternion, e.setScalar(l.rayon));
  });
  const aPlat = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2);
  poser(lumieres.filter((l) => l.sol !== null), materiau(0.13, ['0.6', '0.6']), (l, m) => {
    p.set(l.centre[0], l.sol + 0.07, l.centre[2]);
    return m.compose(p, aPlat, e.setScalar(3.1));
  });
  return {
    objet: groupe,
    maj(ppm) {
      const a = forceHalos(ppm);
      for (const { mat, opacite } of materiaux) mat.uniforms.uForce.value = opacite * force * a;
    },
  };
}
