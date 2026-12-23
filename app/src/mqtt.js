// Le strict nécessaire du protocole MQTT 3.1.1, en octets : se connecter, s'abonner, publier,
// recevoir. Fonctions pures. Les messages partent en qualité 0 : le duel renvoie de toute façon
// son état complet chaque seconde, un message perdu se répare tout seul.

const enc = new TextEncoder();
const dec = new TextDecoder();

const chaine = (s) => {
  const o = enc.encode(s);
  return [o.length >> 8, o.length & 255, ...o];
};

/** Octets d'un paquet : type, longueur (codée sur 1 à 4 octets), corps. */
function paquet(type, corps) {
  const entete = [type];
  let reste = corps.length;
  do {
    const o = reste % 128;
    reste = Math.floor(reste / 128);
    entete.push(reste ? o | 128 : o);
  } while (reste);
  const p = new Uint8Array(entete.length + corps.length);
  p.set(entete);
  p.set(corps, entete.length);
  return p;
}

export const SILENCE_S = 30; // le relais coupe après 1,5 fois ce silence

export const connexion = (client) => paquet(0x10, [...chaine('MQTT'), 4, 2, 0, SILENCE_S, ...chaine(client)]);
export const abonnement = (sujet, numero = 1) => paquet(0x82, [numero >> 8, numero & 255, ...chaine(sujet), 0]);
export const battement = () => paquet(0xc0, []);
export const depart = () => paquet(0xe0, []);

export function publication(sujet, contenu) {
  const s = chaine(sujet);
  const corps = new Uint8Array(s.length + contenu.length);
  corps.set(s);
  corps.set(contenu, s.length);
  return paquet(0x30, corps);
}

export const TYPES = { 2: 'connecte', 3: 'message', 9: 'abonne', 13: 'battement' };

/**
 * Lecteur de flux : un message WebSocket peut contenir plusieurs paquets, ou un bout de paquet.
 * @returns {(octets: Uint8Array) => {type, sujet?, contenu?, code?}[]}
 */
export function creerLecteur() {
  let tampon = new Uint8Array(0);
  return (octets) => {
    const t = new Uint8Array(tampon.length + octets.length);
    t.set(tampon);
    t.set(octets, tampon.length);
    tampon = t;
    const recus = [];
    for (;;) {
      let longueur = 0;
      let i = 1;
      let fin = false;
      for (; i <= 4 && i < tampon.length && !fin; i += 1) {
        longueur += (tampon[i] & 127) * 128 ** (i - 1);
        fin = !(tampon[i] & 128);
      }
      if (!fin || tampon.length < i + longueur) return recus;
      const corps = tampon.slice(i, i + longueur);
      const type = TYPES[tampon[0] >> 4] ?? 'autre';
      if (type === 'message') {
        const n = (corps[0] << 8) | corps[1];
        const qualite = (tampon[0] >> 1) & 3;
        recus.push({ type, sujet: dec.decode(corps.slice(2, 2 + n)), contenu: corps.slice(2 + n + (qualite ? 2 : 0)) });
      } else recus.push({ type, code: type === 'connecte' ? corps[1] : type === 'abonne' ? corps[2] : 0 });
      tampon = tampon.slice(i + longueur);
    }
  };
}
