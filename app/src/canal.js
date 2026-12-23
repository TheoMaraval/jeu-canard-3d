// Le fil entre deux téléphones : un sujet partagé sur des relais publics gratuits (MQTT sur
// WebSocket). Aucun serveur à nous, aucun compte.
//
// - Tout passe par tous les relais à la fois : si l'un tombe, l'autre suffit. Les doublons sont retirés.
// - Les messages sont chiffrés (AES-GCM) avec une clé tirée du numéro de jeu, et le nom du sujet
//   aussi : un curieux branché sur le relais ne lit rien. Ce n'est pas un coffre-fort (il n'y a
//   que 90 000 numéros) : n'y faire passer que des prénoms et des canards.
import {
  SILENCE_S, abonnement, battement, connexion, creerLecteur, depart, publication,
} from './mqtt.js';

export const RELAIS = ['wss://broker.emqx.io:8084/mqtt', 'wss://broker.hivemq.com:8884/mqtt'];
const SEL = 'ou-sont-les-canards/duel/1'; // changer le dernier chiffre si le format des messages change
const ATTENTES_MS = [800, 1500, 3000, 6000, 10000]; // avant de retenter un relais
const DOUBLONS_MAX = 400;

const enc = new TextEncoder();
const dec = new TextDecoder();
const hexa = (o) => [...o].map((x) => x.toString(16).padStart(2, '0')).join('');

/** Sujet et clé de chiffrement d'un numéro de jeu. */
export async function deriver(numero, subtle = globalThis.crypto?.subtle) {
  if (!subtle) throw new Error('chiffrement-indisponible'); // page ouverte sans https
  const base = await subtle.importKey('raw', enc.encode(String(numero)), 'PBKDF2', false, ['deriveBits']);
  const bits = new Uint8Array(await subtle.deriveBits(
    { name: 'PBKDF2', hash: 'SHA-256', salt: enc.encode(SEL), iterations: 60000 }, base, 384,
  ));
  const cle = await subtle.importKey('raw', bits.slice(0, 32), 'AES-GCM', false, ['encrypt', 'decrypt']);
  return { sujet: `canards/${hexa(bits.slice(32))}`, cle };
}

export async function chiffrer(cle, objet, crypto = globalThis.crypto) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const c = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, cle, enc.encode(JSON.stringify(objet))));
  const tout = new Uint8Array(12 + c.length);
  tout.set(iv);
  tout.set(c, 12);
  return tout;
}

/** L'objet envoyé, ou null si le message n'est pas pour nous (autre clé, message abîmé). */
export async function dechiffrer(cle, octets, crypto = globalThis.crypto) {
  try {
    const clair = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: octets.slice(0, 12) }, cle, octets.slice(12));
    return JSON.parse(dec.decode(clair));
  } catch {
    return null;
  }
}

/**
 * @param o.numero numéro de jeu
 * @param o.recevoir (objet) => void, une seule fois par message
 * @param o.surEtat (nombre de relais branchés) => void
 * @returns {Promise<{envoyer(objet), reveiller(), fermer(), branches(): number}>}
 */
export async function creerCanal({ numero, recevoir, surEtat = () => {}, relais = RELAIS, Socket = globalThis.WebSocket }) {
  const { sujet, cle } = await deriver(numero);
  const moi = hexa(crypto.getRandomValues(new Uint8Array(6)));
  let compteur = 0;
  let ferme = false;
  const vus = new Set(); // messages déjà reçus par l'autre relais
  const lignes = relais.map((url) => ({ url, ws: null, pret: false, essais: 0, minuteur: null, muet: 0 }));
  const branches = () => lignes.filter((l) => l.pret).length;

  async function lire(contenu) {
    const m = await dechiffrer(cle, contenu);
    if (ferme || !m || typeof m.id !== 'string' || m.id.startsWith(moi) || vus.has(m.id)) return;
    vus.add(m.id);
    if (vus.size > DOUBLONS_MAX) vus.delete(vus.values().next().value);
    recevoir(m.o);
  }

  function perdre(l, ws) {
    if (l.ws !== ws) return; // déjà remplacée
    l.ws = null;
    const etait = l.pret;
    l.pret = false;
    try { ws.close(); } catch { /* déjà fermée */ }
    if (etait) surEtat(branches());
    if (ferme) return;
    l.minuteur = setTimeout(() => brancher(l), ATTENTES_MS[Math.min(l.essais, ATTENTES_MS.length - 1)]);
    l.essais += 1;
  }

  function brancher(l) {
    clearTimeout(l.minuteur);
    if (ferme) return;
    let ws;
    try {
      ws = new Socket(l.url, 'mqtt');
    } catch {
      l.minuteur = setTimeout(() => brancher(l), ATTENTES_MS.at(-1));
      return;
    }
    l.ws = ws;
    l.muet = 0;
    ws.binaryType = 'arraybuffer';
    const lecteur = creerLecteur();
    ws.onopen = () => ws.send(connexion(`canard-${moi}`));
    ws.onclose = () => perdre(l, ws);
    ws.onerror = () => perdre(l, ws);
    ws.onmessage = (e) => {
      l.muet = 0;
      for (const p of lecteur(new Uint8Array(e.data))) {
        if (p.type === 'connecte') {
          if (p.code === 0) ws.send(abonnement(sujet));
          else perdre(l, ws);
        } else if (p.type === 'abonne') {
          if (p.code > 2) { perdre(l, ws); continue; }
          l.pret = true;
          l.essais = 0;
          surEtat(branches());
        } else if (p.type === 'message' && p.sujet === sujet) lire(p.contenu);
      }
    };
  }

  // battement : garde la ligne ouverte et repère un relais muet (réseau changé sans prévenir)
  const pouls = setInterval(() => {
    for (const l of lignes) {
      if (!l.ws) continue;
      l.muet += 1;
      if (l.muet > 3) perdre(l, l.ws);
      else if (l.pret) l.ws.send(battement());
    }
  }, SILENCE_S * 300);

  for (const l of lignes) brancher(l);

  return {
    branches,
    async envoyer(objet) {
      compteur += 1;
      const contenu = publication(sujet, await chiffrer(cle, { id: `${moi}${compteur}`, o: objet }));
      for (const l of lignes) if (l.pret && l.ws?.readyState === 1) l.ws.send(contenu);
    },
    /** Retour au premier plan ou réseau revenu : on retente tout de suite les relais perdus. */
    reveiller() {
      for (const l of lignes) {
        if (l.ws && l.ws.readyState > 1) perdre(l, l.ws);
        if (!l.ws) { l.essais = 0; brancher(l); }
      }
    },
    fermer() {
      ferme = true;
      clearInterval(pouls);
      for (const l of lignes) {
        clearTimeout(l.minuteur);
        const ws = l.ws;
        l.ws = null;
        l.pret = false;
        if (!ws) continue;
        try { if (ws.readyState === 1) ws.send(depart()); ws.close(); } catch { /* déjà fermée */ }
      }
    },
  };
}
