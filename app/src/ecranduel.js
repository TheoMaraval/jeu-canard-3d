// Écran du duel : deux téléphones, la même ville, les mêmes canards, en même temps.
// Assemble la liaison (canal.js), la séance (seance.js), la scène, les gestes et l'affichage.
//
// Adresse de l'hôte : `?ville=tokyo&duel=nouveau`, puis le numéro tiré remplace `nouveau`.
// Adresse de l'invité : `?duel=48213` (la ville vient de l'hôte).
import { chargerScene } from './scene.js';
import { ecouterEntrees } from './entrees.js';
import { choisirCanard } from './picking.js';
import { creerSon } from './son.js';
import { creerCanal } from './canal.js';
import { creerSeance } from './seance.js';
import { canardsDuDefi, chargerCachettes } from './cachettes.js';
import {
  ANONYME, CANARDS_DUEL, OBJECTIF, enPhrase, lienDuel, lienHote, lireNumero, nouveauNumero, texteInvitationDuel, texteScoreDuel,
  tirerCanards, verdict,
} from './duel.js';
import { nettoyerPrenom } from './defi.js';
import { dernierPrenom, retenirPrenom } from './mesdefis.js';
import { borner, creerVue, deplacer, estRevele, projeter, zoomer } from './vue.js';
import { decouperNom, lienJeu, partagerAvecRetour } from './partage.js';
import { afficherAide, afficherBref, afficherSon } from './hud.js';
import {
  afficherLiaison, afficherMoquerie, changerNumero, erreurSalon, fermerCompte, fermerFinDuel, fermerSalon, feterPrise,
  majCompte, majRevanche, majSalon, majScores, montrerVilleSalon, ouvrirCompte, ouvrirFinDuel, ouvrirHudDuel, ouvrirSalon,
} from './hudduel.js';

export const COULEUR_RIVAL = '#8b5cff'; // comme --rival dans style.css
const CLE_SEANCE = 'jeu-canard-3d:duel'; // sessionStorage : la partie survit à un rechargement
const SANS_REPONSE_MS = 9000;
const SANS_RELAIS_MS = 9000;
const AIDE_DUEL = {
  loin: `Les mêmes canards pour vous deux : le premier qui touche le prend. Premier à ${OBJECTIF} !`,
  pres: 'Touche le canard avant l’autre : bec orange, œil noir.',
};

function lireMemoire(numero, role) {
  try {
    const m = JSON.parse(sessionStorage.getItem(CLE_SEANCE));
    return m && m.numero === numero && m.role === role ? m : null;
  } catch {
    return null;
  }
}
function garder(m) {
  try {
    if (m) sessionStorage.setItem(CLE_SEANCE, JSON.stringify(m));
    else sessionStorage.removeItem(CLE_SEANCE);
  } catch {
    // stockage bloqué : la partie marche, elle ne survivra pas à un rechargement
  }
}

/**
 * @param scenes lignes de scenes.json
 * @returns {Promise<string|null>} null si le duel est lancé, sinon la raison à montrer sur l'accueil
 */
export async function duel(canvas, scenes, params) {
  let info = scenes.find((s) => s.id === params.get('ville')) ?? null;
  const role = info ? 'hote' : 'invite';
  const hote = role === 'hote';
  let numero = lireNumero(params.get('duel'));
  if (!hote && !numero) return 'Ce numéro de jeu n’est pas valable : il a 5 chiffres.';
  const tire = !numero; // numéro tiré par cette page : on peut en changer sans gêner personne
  if (tire) {
    numero = nouveauNumero();
    // le numéro dans l'adresse : un rechargement (fréquent sur iOS au retour de la messagerie) garde la partie
    history.replaceState(null, '', lienHote(location.href, info.id, numero));
  }
  const memoire = lireMemoire(numero, role);
  const moi = {
    id: memoire?.id ?? [...crypto.getRandomValues(new Uint8Array(6))].map((x) => x.toString(16).padStart(2, '0')).join(''),
    nom: memoire?.nom ?? nettoyerPrenom(dernierPrenom(localStorage)),
  };

  const son = creerSon();
  const debut = Date.now();
  let canal = null;
  let lot = null;
  let scene = null;
  let vue = null;
  let canards = []; // ceux de la manche, dans l'ordre du tirage ; vide avant le départ
  let taps = memoire?.taps ?? 0;
  let gagnees = memoire?.gagnees ?? {}; // manche -> 'moi' | 'rival'
  let arrete = false; // salon en erreur, ou page qu'on quitte

  const nomVille = () => decouperNom(info.nom).ville;
  const rang = hote ? 0 : 1;
  const envoyer = (o) => canal?.envoyer(o);
  const nomRival = () => seance.lire().autre?.nom ?? ANONYME;
  const nomCourt = () => (nomRival() === ANONYME ? 'Rival' : nomRival()); // là où la place manque
  const versMoi = ([a, b]) => (hote ? [a, b] : [b, a]);

  const sauver = () => { if (!arrete) garder({ numero, role, id: moi.id, nom: moi.nom, taps, gagnees, seance: seance.sauver() }); };

  /** Fin de la page de jeu : on prévient l'autre, on laisse au message le temps de partir. */
  async function partir(url) {
    arrete = true;
    garder(null);
    seance.adieu();
    await new Promise((r) => { setTimeout(r, 250); });
    canal?.fermer();
    location.href = url;
  }

  function echouer(texte) {
    if (arrete) return;
    arrete = true;
    clearInterval(pouls);
    garder(null);
    canal?.fermer();
    erreurSalon(texte);
  }

  function marquer(i, mien, rebond) {
    if (canards[i]) scene.marquerTrouve(canards[i].id, rebond, mien ? undefined : COULEUR_RIVAL);
  }

  // ------------------------------------------------------------- événements de la séance
  const surEvenement = {
    salon: ({ ville, version, empreinte }) => {
      info = scenes.find((s) => s.id === ville) ?? null;
      if (!info || info.version !== version || info.empreinte !== empreinte) {
        seance.adieu();
        setTimeout(() => echouer('Vous n’avez pas la même version du jeu. Rechargez la page tous les deux, puis recommencez.'), 250);
        return;
      }
      charger();
    },
    complet: () => echouer('Cette partie est déjà complète. Demande un nouveau numéro, ou crée ta propre partie !'),
    collision: () => {
      // numéro neuf déjà pris : on en change. Numéro lu dans l'adresse : l'ami a reçu l'adresse
      // de l'hôte au lieu de l'invitation, il devient l'invité.
      arrete = true;
      garder(null);
      location.replace(tire ? lienHote(location.href, info.id) : lienDuel(location.href, numero));
    },
    adieu: (qui) => { if (seance.lire().phase === 'attente') afficherBref(`${qui.nom} a quitté le salon.`); },
    compte: () => {
      fermerSalon();
      fermerFinDuel();
      canards = [];
      taps = 0;
      scene.placerCanards([]);
      vue = creerVue(ecran(), scene.limites);
      rafraichir();
      ouvrirCompte({ moi: moi.nom || 'Toi', rival: nomCourt(), ville: nomVille() });
      sauver();
    },
    depart: () => {
      fermerSalon();
      placerManche();
      fermerCompte();
      ouvrirHudDuel({ quitter, son: () => afficherSon(son.basculer(), 'duel-'), coin });
      afficherSon(son.actif(), 'duel-');
      afficherAide(revele(), AIDE_DUEL);
      sauver();
    },
    prise: ({ canard, j, vole }) => {
      const mienne = j === rang;
      marquer(canard, mienne, true);
      if (mienne) return; // retrouvée après un rechargement
      feterPrise(false);
      son.coin({ grave: true });
      if (vole) afficherBref(`${nomRival()} l’a touché ${(vole / 1000).toFixed(vole < 95 ? 2 : 1).replace('.', ',')} s avant toi !`);
    },
    coin: (qui) => {
      afficherMoquerie(qui.nom);
      son.coin({ grave: true });
    },
    retour: (qui) => { if (seance.lire().phase !== 'attente') afficherBref(`${qui.nom} est de retour.`); },
    fin: (issue) => finir(issue),
  };

  const seance = creerSeance({
    role,
    moi,
    salon: hote ? { ville: info.id, version: info.version, empreinte: info.empreinte } : null,
    envoyer,
    maintenant: Date.now,
    surEvenement: (nom, donnees) => {
      if (!arrete) surEvenement[nom]?.(donnees);
    },
    memoire: memoire?.seance ?? null,
  });

  // ------------------------------------------------------------------------ la ville
  const ecran = () => ({ w: canvas.clientWidth, h: canvas.clientHeight });
  const revele = () => estRevele(vue, scene.gabarit);
  function rafraichir() {
    vue = borner(vue, ecran(), scene.limites);
    scene.appliquerVue(vue, ecran(), revele());
    if (seance.lire().phase === 'jeu') afficherAide(revele(), AIDE_DUEL);
  }

  function placerManche() {
    const etat = seance.lire();
    canards = canardsDuDefi(lot.cachettes, tirerCanards(lot.cachettes, etat.graine));
    scene.placerCanards(canards);
    for (const [i, { j }] of etat.prises) marquer(i, j === rang, false);
  }

  async function charger() {
    montrerVilleSalon({ id: info.id, ...decouperNom(info.nom) });
    try {
      lot = await chargerCachettes(info.id);
      if (lot.version !== info.version || lot.empreinte !== info.empreinte) throw new Error('ville mise à jour : recharge la page');
      const s = await chargerScene(canvas, info, { canards: [], capacite: CANARDS_DUEL });
      vue = creerVue(ecran(), s.limites);
      scene = s;
    } catch (e) {
      console.error(e);
      echouer(`Impossible de charger la ville (${e.message}).`);
      return;
    }
    if (arrete) return;
    rafraichir();
    window.addEventListener('resize', rafraichir);
    ecouterEntrees(canvas, {
      deplacer: (dx, dy) => {
        vue = deplacer(vue, dx, dy);
        rafraichir();
      },
      zoomer: (facteur, point) => {
        vue = zoomer(vue, facteur, point, ecran(), scene.limites);
        rafraichir();
      },
      taper: toucher,
    });
    // page rechargée en pleine manche : on reprend sans repasser par le salon
    if (seance.lire().manche > 0) {
      seance.pret();
      if (seance.lire().phase === 'compte') ouvrirCompte({ moi: moi.nom || 'Toi', rival: nomCourt(), ville: nomVille() });
      else surEvenement.depart();
      fermerSalon();
    }
  }

  // ------------------------------------------------------------------------- jouer
  function toucher(point) {
    const { phase, prises } = seance.lire();
    if (phase !== 'jeu') return;
    son.deverrouiller();
    taps += 1;
    const e = ecran();
    const libres = scene.canards
      .map((c, id) => ({ id, ...projeter(c.centre, vue, e, scene.axes), rayon: (scene.gabarit / 2) * vue.ppm }))
      .filter((c) => !prises.has(c.id));
    const id = choisirCanard(point, libres, { revele: revele() });
    if (id !== null && seance.prendre(id)) {
      marquer(id, true, true);
      feterPrise(true);
      son.coin();
    }
    sauver();
  }

  function coin() {
    if (seance.coin()) son.coin();
  }

  function finir({ gagnant, scores, abandon, fin }) {
    const { manche, depart, ecoule } = seance.lire();
    if (gagnant !== null) gagnees = { ...gagnees, [manche]: gagnant === rang ? 'moi' : 'rival' };
    const [mien, sien] = versMoi(scores);
    const compte = (qui) => Object.values(gagnees).filter((g) => g === qui).length;
    const v = verdict({ gagnant, moi: rang, scores, nomAutre: nomRival(), abandon });
    fermerCompte();
    fermerSalon();
    ouvrirFinDuel({
      ...v,
      scores: [mien, sien],
      nomRival: nomCourt(),
      ecouleMs: fin ? fin - depart : ecoule,
      taps,
      precision: taps ? mien / taps : 0,
      manches: [compte('moi'), compte('rival')],
    }, {
      revanche: () => {
        son.deverrouiller();
        seance.revanche();
      },
      partager: () => partagerAvecRetour({
        texte: texteScoreDuel({ gagnant, moi: rang, scores, nomAutre: nomRival(), ville: nomVille() }), url: lienJeu(location.href),
      }),
      quitter: () => partir(lienJeu(location.href)),
    });
    if (v.issue === 'gagne') son.fanfare(0.6);
    sauver();
  }

  function quitter() {
    const { phase, present } = seance.lire();
    if ((phase === 'jeu' || phase === 'compte') && present && !window.confirm(`Quitter le duel ? ${nomRival()} gagnera par abandon.`)) return;
    partir(lienJeu(location.href));
  }

  // ------------------------------------------------------------------------ le salon
  function etatSalon() {
    const l = seance.lire();
    const relais = canal?.branches() ?? 0;
    const attente = Date.now() - debut;
    const base = { rival: l.autre && l.present ? nomCourt() : null, rivalPret: l.autrePret };
    let pret = 'non';
    if (l.jePret) pret = 'fait';
    else if (scene && base.rival) pret = 'possible';
    const nom = nomRival();
    let etat;
    let enAttente = true;
    if (!relais) {
      etat = attente > SANS_RELAIS_MS ? 'Impossible de joindre les relais du jeu. Vérifie ta connexion, on réessaie…' : 'Connexion…';
    } else if (!base.rival) {
      if (hote) etat = 'En attente de ton adversaire…';
      else etat = attente > SANS_REPONSE_MS ? `Personne ne répond au numéro ${numero}. Vérifie-le avec ton ami ; on continue à chercher…` : 'Recherche de la partie…';
    } else if (!scene) etat = `${nom} est là ! Chargement de ${info ? nomVille() : 'la ville'}…`;
    else if (!l.jePret) {
      etat = l.autrePret ? `${nom} n’attend plus que toi !` : `${nom} est là. Prêts pour le duel ?`;
      enAttente = false;
    } else etat = `On attend ${enPhrase(nom)}…`;
    majSalon({ ...base, etat, attente: enAttente, pret });
  }

  function battre() {
    seance.tic();
    if (arrete) return;
    const l = seance.lire();
    if (l.phase === 'attente') { etatSalon(); return; }
    if (l.phase === 'compte') {
      majCompte(l.avantDepart);
      return;
    }
    const nom = nomRival();
    if (l.phase === 'jeu') majScores({ scores: versMoi(l.scores), nomRival: nomCourt(), ecouleMs: l.ecoule });
    if (l.phase === 'fin') majRevanche({ parti: l.parti || !l.present, jeVeux: l.jeVeuxRevanche, ilVeut: l.ilVeutRevanche, nomRival: nom });
    if (!canal?.branches()) afficherLiaison('Connexion perdue, on réessaie…');
    else afficherLiaison(l.phase === 'jeu' && !l.present ? `${nom} ne répond plus… continue, tout se remettra d’accord.` : '');
  }

  ouvrirSalon({ hote, numero, prenom: moi.nom }, {
    pret: () => {
      son.deverrouiller(); // iOS n'autorise le son qu'après un geste
      seance.pret();
    },
    inviter: () => partagerAvecRetour({ texte: texteInvitationDuel({ numero, ville: nomVille() }), url: lienDuel(location.href, numero) }),
    quitter: () => partir(lienJeu(location.href)),
    nommer: (saisi) => {
      moi.nom = nettoyerPrenom(saisi);
      retenirPrenom(localStorage, moi.nom);
      seance.nommer(moi.nom);
    },
  });
  changerNumero(numero);
  etatSalon();
  const pouls = setInterval(battre, 100);

  addEventListener('pagehide', sauver);
  // page sortie du cache de navigation : ses liaisons sont mortes, on repart proprement
  addEventListener('pageshow', (e) => { if (e.persisted) location.reload(); });
  addEventListener('online', () => canal?.reveiller());
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { sauver(); return; }
    canal?.reveiller();
    seance.reveiller();
  });

  // pour les vérifications depuis la console (voir docs/05)
  window.jeu = {
    seance: () => seance.lire(), vue: () => vue, regler: (v) => { vue = v; rafraichir(); }, relais: () => canal?.branches() ?? 0,
    get canards() { return scene?.canards ?? []; }, get axes() { return scene?.axes; },
  };

  // un rechargement en pleine partie : l'invité connaît déjà la ville
  if (!hote && memoire?.seance?.salon) surEvenement.salon(memoire.seance.salon);
  else if (hote) charger();

  try {
    canal = await creerCanal({ numero, recevoir: (o) => { if (!arrete) seance.recevoir(o); } });
    if (arrete) canal.fermer();
  } catch (e) {
    console.error(e);
    echouer(e.message === 'chiffrement-indisponible'
      ? 'Le jeu à deux a besoin d’une adresse sécurisée (https).'
      : 'Impossible d’ouvrir la liaison entre les deux joueurs.');
  }
  return null;
}
