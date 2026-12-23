// Une séance de duel : qui est là, quand on part, qui a pris quoi. Ni DOM ni réseau : on lui donne
// une fonction `envoyer` et une horloge, on lui passe les messages reçus, elle prévient par
// `surEvenement`. Testée avec un faux réseau qui perd, double et retarde les messages.
//
// Chaque joueur envoie régulièrement son ÉTAT COMPLET (`etat`) : un message perdu est rattrapé par
// le suivant, et un joueur qui recharge sa page retrouve la partie. L'hôte décide de la ville, de
// la graine et du départ ; l'invité cale son horloge sur la sienne.
import {
  ANONYME, CANARDS_DUEL, COMPTE_MS, DELAI_FIN_MS, compter, creerHorloge, deballer, emballer, noterPrise, nouvelleGraine,
} from './duel.js';

export const ABSENT_MS = 7000; // sans nouvelles : « liaison perdue »
export const REMPLACE_MS = 20000; // en pleine manche, délai avant qu'un nouveau venu prenne la place
const RYTHME_MS = 1000;
const RYTHME_REGLAGE_MS = 300; // tant que l'horloge de l'invité n'est pas réglée
const MESURES_MINI = 4;
const COIN_MS = 1500;

const nomPropre = (n) => (typeof n === 'string' && n.trim() ? n.trim().slice(0, 20) : ANONYME);

/**
 * @param o.role 'hote' | 'invite'
 * @param o.moi {id, nom}
 * @param o.salon hôte seulement : {ville, version, empreinte}
 * @param o.envoyer (objet) => void
 * @param o.maintenant () => ms, horloge locale : Date.now, qui continue pendant la veille du téléphone
 *   et après un rechargement (performance.now s'arrête ou repart de zéro)
 * @param o.surEvenement (nom, données) => void
 * @param o.memoire état rendu par `sauver()` avant un rechargement de page
 *
 * Événements : 'arrivee', 'salon', 'complet', 'collision', 'compte', 'depart', 'prise',
 * 'fin', 'absent', 'retour', 'adieu', 'coin', 'revanche', 'change'.
 */
export function creerSeance({ role, moi, salon = null, envoyer, maintenant, surEvenement, memoire = null, graineDe = nouvelleGraine }) {
  const hote = role === 'hote';
  const monRang = hote ? 0 : 1;
  const horloge = creerHorloge(memoire?.ecart ?? null);
  let autre = memoire?.autre ?? null; // {id, nom}
  const naissance = memoire?.naissance ?? maintenant();
  let vu = memoire?.autre ? maintenant() : -Infinity; // dernière nouvelle de l'autre
  let present = false;
  let parti = false; // l'autre a dit adieu
  let autrePret = false;
  let jePret = false;
  let lieu = salon ?? memoire?.salon ?? null;
  let manche = memoire?.manche ?? 0; // 0 : pas encore de manche
  let graine = memoire?.graine ?? 0;
  let depart = memoire?.depart ?? 0; // horloge commune
  let prises = new Map(deballer(memoire?.prises));
  let revancheDe = [0, 0]; // manche que chacun voudrait commencer
  let refuse = false;
  let jePars = false; // j'ai dit au revoir : plus un mot
  const adieux = new Map(); // joueur -> heure (chez lui) de son au revoir : ce qui est plus vieux est en retard
  let phase = 'attente'; // attente | compte | jeu | fin
  let annonce = 0; // manche dont le départ a été annoncé
  let fini = null;
  let dernierEnvoi = -Infinity;
  let dernierCoin = -Infinity;

  const commun = () => maintenant() + (hote ? 0 : horloge.ecart());
  const dire = (nom, donnees) => surEvenement(nom, donnees);
  const enManche = () => phase === 'jeu' || phase === 'compte';
  /** La place d'en face est-elle à prendre ? (personne, ou quelqu'un parti sans prévenir) */
  const placeLibre = () => !autre || maintenant() - vu > (enManche() ? REMPLACE_MS : ABSENT_MS);

  function parler() {
    dernierEnvoi = maintenant();
    envoyer({
      k: 'etat', de: moi.id, nom: moi.nom, r: monRang, m: manche, pret: jePret, rv: revancheDe[monRang], p: emballer(prises), h: maintenant(),
      ...(hote ? { ...lieu, age: maintenant() - naissance, inv: placeLibre() ? null : autre.id, g: graine, d: depart } : { cale: horloge.nombre() >= MESURES_MINI }),
    });
  }

  function commencerManche(m, g, d) {
    manche = m;
    graine = g;
    depart = d;
    prises = new Map();
    revancheDe = [0, 0];
    fini = null;
    parti = false;
    phase = 'compte';
    annonce = 0;
    dire('compte', { manche, graine, depart });
  }

  /** Fusionne des prises reçues ; prévient pour chaque changement. */
  function fusionner(liste) {
    let change = false;
    for (const [canard, prise] of deballer(liste)) {
      const avant = prises.get(canard);
      if (!noterPrise(prises, canard, prise)) continue;
      change = true;
      dire('prise', { canard, j: prise.j, vole: avant && avant.j !== prise.j ? avant.t - prise.t : 0 });
    }
    return change;
  }

  function verifierFin() {
    const c = compter(prises);
    if (phase === 'jeu' && c.finie && commun() >= c.fin + DELAI_FIN_MS) {
      phase = 'fin';
      fini = c;
      dire('fin', { ...c, abandon: false });
    } else if (phase === 'fin' && c.finie && fini && !fini.abandon && c.gagnant !== fini.gagnant) {
      fini = c; // une prise plus ancienne est arrivée très tard : le verdict change des deux côtés
      dire('fin', { ...c, abandon: false });
    }
  }

  function recevoir(m) {
    if (jePars || !m || typeof m !== 'object' || m.de === moi.id || typeof m.de !== 'string') return;
    if (refuse) return;
    if (m.k === 'complet') {
      if (m.a === moi.id && !hote) { refuse = true; dire('complet'); }
      return;
    }
    if (m.r === monRang) {
      // deux hôtes sur le même numéro : le plus récent s'efface (deux invités : l'hôte tranche)
      if (hote && !autre && m.age > maintenant() - naissance) dire('collision');
      return;
    }
    if (autre && m.de !== autre.id) {
      if (!placeLibre()) {
        if (hote && m.k === 'etat') envoyer({ k: 'complet', de: moi.id, r: monRang, a: m.de });
        return;
      }
      autre = null; // quelqu'un prend la place (ou le même joueur revient d'un onglet fermé)
    }
    if (!hote && m.k === 'etat' && m.inv && m.inv !== moi.id) {
      refuse = true;
      dire('complet');
      return;
    }
    if (m.k === 'heure') {
      if (m.a === moi.id) horloge.mesurer(m.h, m.t, maintenant());
      return;
    }
    if (m.k === 'adieu') {
      if (!autre) return;
      if (Number.isFinite(m.h)) adieux.set(m.de, m.h);
      present = false;
      parti = true;
      if (enManche()) {
        fini = { ...compter(prises), finie: true, gagnant: monRang, abandon: true };
        phase = 'fin';
        dire('fin', fini);
      } else {
        dire('adieu', autre);
        if (phase === 'attente') autre = null;
        autrePret = false;
      }
      return;
    }
    if (m.h <= adieux.get(m.de)) return; // message parti avant l'au revoir, arrivé après
    vu = maintenant();
    const nouveau = !autre;
    if (nouveau || autre.nom !== nomPropre(m.nom)) autre = { id: m.de, nom: nomPropre(m.nom) };
    if (nouveau) autrePret = false;
    parti = false;
    if (nouveau) {
      present = true;
      dire('arrivee', autre);
      parler();
    } else if (!present) {
      present = true;
      dire('retour', autre);
    }
    if (m.k === 'coin') { dire('coin', autre); return; }
    if (m.k !== 'etat') return;

    if (hote && Number.isFinite(m.h)) envoyer({ k: 'heure', de: moi.id, r: monRang, a: m.de, h: m.h, t: maintenant() });
    autrePret = Boolean(m.pret) && (hote ? Boolean(m.cale) : true);
    if (Number.isInteger(m.rv) && m.rv > manche && m.rv !== revancheDe[1 - monRang] && phase === 'fin') {
      revancheDe[1 - monRang] = m.rv;
      dire('revanche', autre);
    }
    if (!hote) {
      if (typeof m.ville === 'string' && !lieu) {
        lieu = { ville: m.ville, version: m.version, empreinte: m.empreinte };
        dire('salon', { ...lieu, hote: autre });
      }
      // une nouvelle manche, ou celle en cours si on arrive après un rechargement
      if (Number.isInteger(m.m) && m.m > manche && Number.isFinite(m.g) && Number.isFinite(m.d) && jePret) {
        commencerManche(m.m, m.g, m.d);
      }
    }
    if (m.m === manche && manche > 0 && fusionner(m.p)) dire('change');
    verifierFin();
  }

  function tic() {
    if (jePars) return;
    const t = maintenant();
    if (autre && present && t - vu > ABSENT_MS) {
      present = false;
      dire('absent', autre);
    }
    if (hote && autre && present && jePret && autrePret) {
      const premiere = manche === 0;
      const revanche = phase === 'fin' && revancheDe[0] > manche && revancheDe[1] > manche;
      if (premiere || revanche) {
        commencerManche(manche + 1, graineDe(), Math.round(commun() + COMPTE_MS));
        parler();
      }
    }
    if (phase === 'compte' && commun() >= depart && annonce !== manche) {
      annonce = manche;
      phase = 'jeu';
      dire('depart', { manche });
    }
    verifierFin();
    const reglage = !hote && autre && horloge.nombre() < MESURES_MINI;
    if (!refuse && t - dernierEnvoi >= (reglage ? RYTHME_REGLAGE_MS : RYTHME_MS)) parler();
  }

  // page rechargée en pleine manche : on la reprend où elle en est
  if (memoire?.manche) {
    phase = commun() < depart ? 'compte' : 'jeu';
    annonce = phase === 'jeu' ? manche : 0;
  }

  return {
    recevoir,
    tic,
    /** Ma ville est chargée : prêt à jouer. */
    pret() {
      jePret = true;
      parler();
    },
    /** Changement de prénom : part avec le prochain état. */
    nommer(nom) { moi = { ...moi, nom }; },
    /** Je touche le canard. @returns {boolean} true si la prise est notée (l'autre a pu être plus rapide) */
    prendre(canard) {
      if (!hote && !horloge.connue()) return false; // page tout juste rechargée : heure encore inconnue
      if (phase !== 'jeu' || prises.has(canard) || canard < 0 || canard >= CANARDS_DUEL) return false;
      if (compter(prises).finie) return false;
      noterPrise(prises, canard, { j: monRang, t: Math.round(commun()) });
      parler();
      return true;
    },
    revanche() {
      if (phase !== 'fin') return;
      revancheDe[monRang] = manche + 1;
      parler();
    },
    /** Un « coin coin » moqueur chez l'autre ; pas plus d'un toutes les 1,5 s. */
    coin() {
      if (maintenant() - dernierCoin < COIN_MS || !present) return false;
      dernierCoin = maintenant();
      envoyer({ k: 'coin', de: moi.id, nom: moi.nom, r: monRang, h: maintenant() });
      return true;
    },
    adieu() {
      jePars = true;
      envoyer({ k: 'adieu', de: moi.id, r: monRang, h: maintenant() });
    },
    /** L'horloge locale a pu sauter (téléphone en veille) : on la recale. */
    reveiller() {
      horloge.oublier();
      dernierEnvoi = -Infinity;
    },
    sauver: () => ({ naissance, manche, graine, depart, prises: emballer(prises), autre, salon: lieu, ecart: horloge.connue() ? horloge.ecart() : null }),
    lire: () => ({
      phase, manche, graine, depart, autre, present, parti, jePret, autrePret, lieu, rang: monRang, prises: new Map(prises),
      ...compter(prises), jeVeuxRevanche: revancheDe[monRang] > manche, ilVeutRevanche: revancheDe[1 - monRang] > manche,
      avantDepart: depart - commun(), ecoule: Math.max(0, commun() - depart),
    }),
  };
}
