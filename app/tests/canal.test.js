import { describe, expect, it } from 'vitest';
import { chiffrer, creerCanal, dechiffrer, deriver } from '../src/canal.js';
import { abonnement, connexion, creerLecteur, publication } from '../src/mqtt.js';

const octets = (t) => new TextEncoder().encode(t);

describe('paquets MQTT', () => {
  it('connexion et abonnement, octet par octet', () => {
    expect([...connexion('ab')]).toEqual([0x10, 14, 0, 4, 77, 81, 84, 84, 4, 2, 0, 30, 0, 2, 97, 98]);
    expect([...abonnement('s', 1)]).toEqual([0x82, 6, 0, 1, 0, 1, 115, 0]);
  });
  it('relit ses publications, même longues, collées ou coupées n’importe où', () => {
    const court = publication('canards/x', octets('coin'));
    const long = publication('canards/x', new Uint8Array(20000).fill(7));
    const flux = new Uint8Array([...court, ...long, 0xd0, 0, ...court]);
    for (const pas of [1, 3, 1000, flux.length]) {
      const lire = creerLecteur();
      const recus = [];
      for (let i = 0; i < flux.length; i += pas) recus.push(...lire(flux.slice(i, i + pas)));
      expect(recus.map((r) => r.type)).toEqual(['message', 'message', 'battement', 'message']);
      expect(recus[1].contenu).toHaveLength(20000);
      expect(new TextDecoder().decode(recus[3].contenu)).toBe('coin');
      if (pas === 1) break; // le pas de 1 est lent : une fois suffit
    }
  }, 20000);
});

describe('chiffrement', () => {
  it('même numéro, même sujet ; un autre numéro ne lit rien', async () => {
    const [a, b, c] = await Promise.all(['48213', '48213', '48214'].map((n) => deriver(n)));
    expect(a.sujet).toBe(b.sujet);
    expect(a.sujet).not.toBe(c.sujet);
    expect(a.sujet).not.toContain('48213');
    const m = await chiffrer(a.cle, { nom: 'Léo' });
    expect(new TextDecoder().decode(m)).not.toContain('Léo');
    expect(await dechiffrer(b.cle, m)).toEqual({ nom: 'Léo' });
    expect(await dechiffrer(c.cle, m)).toBeNull();
    expect(await dechiffrer(a.cle, octets('n’importe quoi'))).toBeNull();
  });
});

// Faux relais : le minimum d'un serveur MQTT, en mémoire.
function fauxRelais() {
  const prises = {};
  class Socket {
    constructor(url) {
      this.url = url;
      this.readyState = 0;
      this.lire = creerLecteur();
      (prises[url] ??= new Set()).add(this);
      setTimeout(() => {
        if (Socket.panne.has(url)) { this.readyState = 3; this.onerror?.(); return; }
        this.readyState = 1;
        this.onopen?.();
      }, 1);
    }
    rendre(o) { setTimeout(() => { if (this.readyState === 1) this.onmessage?.({ data: new Uint8Array(o).buffer }); }, 1); }
    send(o) {
      const type = o[0] >> 4;
      if (type === 1) this.rendre([0x20, 2, 0, 0]);
      else if (type === 8) { this.abonne = true; this.rendre([0x90, 3, 0, 1, 0]); }
      else if (type === 3) for (const s of prises[this.url]) if (s.abonne) s.rendre([...o]);
    }
    close() { this.readyState = 3; prises[this.url].delete(this); }
    static couper(url) { for (const s of [...prises[url]]) { s.close(); s.onclose?.(); } }
  }
  Socket.panne = new Set();
  return Socket;
}
const attendre = async (test, ms = 3000) => {
  const fin = Date.now() + ms;
  while (!test()) {
    if (Date.now() > fin) throw new Error('trop long');
    await new Promise((r) => { setTimeout(r, 5); });
  }
};
const RELAIS = ['wss://un', 'wss://deux'];

describe('canal', () => {
  const ouvrir = async (Socket, numero, boite) => creerCanal({ numero, relais: RELAIS, Socket, recevoir: (o) => boite.push(o) });

  it('deux relais, un seul exemplaire de chaque message, et pas les siens', async () => {
    const Socket = fauxRelais();
    const [ba, bb, bc] = [[], [], []];
    const [a, b, c] = await Promise.all([ouvrir(Socket, '11111', ba), ouvrir(Socket, '11111', bb), ouvrir(Socket, '22222', bc)]);
    await attendre(() => a.branches() === 2 && b.branches() === 2 && c.branches() === 2);
    await a.envoyer({ n: 1 });
    await a.envoyer({ n: 2 });
    await attendre(() => bb.length >= 2);
    await new Promise((r) => { setTimeout(r, 30); });
    expect(bb.map((m) => m.n).sort()).toEqual([1, 2]);
    expect(ba).toEqual([]);
    expect(bc).toEqual([]);
    for (const x of [a, b, c]) x.fermer();
  });

  it('un relais en panne : l’autre suffit ; une coupure se répare', async () => {
    const Socket = fauxRelais();
    Socket.panne.add('wss://un');
    const boite = [];
    const [a, b] = await Promise.all([ouvrir(Socket, '11111', []), ouvrir(Socket, '11111', boite)]);
    await attendre(() => a.branches() === 1 && b.branches() === 1);
    await a.envoyer('coucou');
    await attendre(() => boite.length === 1);
    Socket.couper('wss://deux');
    expect(a.branches()).toBe(0);
    a.reveiller();
    b.reveiller();
    await attendre(() => a.branches() === 1 && b.branches() === 1);
    await a.envoyer('encore');
    await attendre(() => boite.length === 2);
    a.fermer();
    b.fermer();
    expect(a.branches()).toBe(0);
  });
});
