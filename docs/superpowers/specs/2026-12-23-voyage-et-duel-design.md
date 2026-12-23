# Nouvelles cartes, ambiance dessinée et duel — conception

Date : 2026-12-23. Statut : **choix validés** par l'utilisateur (questions du 23/12/2026) ;
ordre demandé : **les cartes d'abord**, puis le duel.

## 1. Objectif

1. Sept nouvelles cartes générées par Blender, chacune avec ses propres briques.
2. Un rendu plus riche : matières dessinées, ambiance par ville, un peu de vie.
3. Un mode à deux, en direct, avec un numéro de jeu.

## 2. Décisions validées

| Question | Décision |
|---|---|
| Cartes | Tokyo la nuit, Venise, Strasbourg à Noël, Marrakech, et trois au choix : Rio, Londres, Luna Park |
| Liaison du duel | **Relais publics gratuits** (MQTT sur WebSocket), plusieurs à la fois, messages chiffrés |
| Règle du duel | **Le premier qui touche un canard le prend** ; le premier à 16 gagne |
| Ordre | Cartes et rendu, puis duel |

## 3. Ce qui ne doit pas bouger

- Les quatre villes actuelles : plan identique (empreintes de `test_cachettes_denses.py`),
  `placements.json` et `cachettes.json` inchangés, donc records et défis conservés. Toute
  brique nouvelle est derrière un réglage de style éteint par défaut, sans tirage au sort.
- Canards et leurres : même jaune, même gabarit, **même lumière**. Une ambiance (nuit, neige)
  s'applique aux deux de la même façon.
- Le jaune du décor reste la seule couleur `jaune`. Les lumières sont crème, roses, cyan.

## 4. Lot A — cartes et rendu

### Générateur

Les briques nouvelles vivent dans `citygen/voyage.py` (classe mère de `Plan`) et leurs modèles
dans `kit_voyage.py`. Chaque nouvelle ville embarque **son propre kit**
(`assets/scenes/<ville>/kit.glb`, seulement les modèles qu'elle utilise) : les anciennes villes
ne téléchargent rien de plus.

| Réglage | Effet | Villes |
|---|---|---|
| `style.chaussee: "canal"` | Rues d'eau, ponts, bateaux ; cachettes et leurres du lieu `eau` | Venise |
| `mer` (racine) | Bande de plage et de mer au sud de la carte | Rio |
| `places` (racine) | Plusieurs îlots-places au lieu d'un | Luna Park, Rio |
| `style.neige` | Toits, voitures et sapins enneigés | Strasbourg |
| `style.colombages` | Pans de bois sur les façades | Strasbourg |
| `style.ornements` | Modèles muraux : enseignes, arcs, lampes, couronnes | toutes les nouvelles |
| `style.cordes` | Guirlandes, lanternes, fanions, toiles tendus entre deux façades | plusieurs |
| `style.coiffes_ville`, `accessoires` | Chapeaux et objets propres à la ville (masques, parapluies) | plusieurs |

### Ambiance (`assets/scenes/<ville>/ambiance.json`)

Écrit depuis le thème par un script Python pur (sans Blender) : ciel, lumière, brume, météo
(`neige`, `pluie`, `petales`, `confettis`), part de nuit, matière de chaque couleur (brique,
tuile, pavé, crépi, bois, eau, sable). Absent : ambiance de jour neutre.

### App

- `matieres.js` : motifs à l'encre calculés dans le shader d'après la position (pas d'image à
  télécharger), qui s'effacent quand ils deviendraient plus fins qu'un pixel.
- `ciel.js` : fond dessiné et socle de maquette. `meteo.js` : particules.
- Animation : 30 images/s au repos, pleine vitesse pendant un geste ; coupée si le système
  demande moins de mouvement, si la page est cachée, ou si l'appareil est trop lent.

## 5. Lot B — duel

### Déroulé

1. Accueil → « Jouer à deux » → **Créer** (choix de la ville) ou **Rejoindre** (numéro).
2. L'hôte voit un numéro à 5 chiffres et peut envoyer un lien qui le contient.
3. Quand les deux villes sont chargées : compte à rebours 3-2-1 commun.
4. 30 canards **tirés au sort** dans `cachettes.json` à partir d'une graine envoyée par l'hôte :
   les deux joueurs ont les mêmes, et personne ne les connaît d'avance.
5. Mes canards passent au vert, ceux de l'adversaire à une autre couleur. À 16, écran de fin,
   puis « Revanche » (nouvelle graine, sans recharger la page).

### Qui a touché le premier

Chaque prise est un triplet (canard, joueur, instant sur l'horloge commune). Chaque téléphone
garde, pour chaque canard, l'instant **le plus petit**. L'ordre d'arrivée des messages, les
doublons et les coupures n'ont donc aucun effet : les deux écrans finissent toujours d'accord.
L'état complet est renvoyé régulièrement, ce qui répare tout message perdu.

### Liaison

`canal.js` : `envoyer(objet)`, écoute, `fermer()`. Il parle à plusieurs relais en même temps et
retire les doublons. Le sujet et la clé AES-GCM sont tirés du numéro : cela écarte les curieux
et les messages parasites, ce n'est pas un secret fort (100 000 numéros). Rien d'autre que le
prénom choisi et les canards trouvés n'est transmis. Un autre transport pourra remplacer
celui-ci sans toucher au reste.

### Cas prévus

| Cas | Réponse |
|---|---|
| Numéro inconnu ou hôte absent | « Personne ne répond au numéro 48213 » et nouvel essai |
| Troisième joueur | Refusé : « Cette partie est déjà complète » |
| Coupure, page en arrière-plan | Message, reconnexion automatique, états refondus |
| Versions de ville différentes | Refus clair : « recharge la page » |
| Aucun relais joignable | Message, retour à l'accueil |

## 6. Vérification

- Tests Python : plans des nouvelles villes, briques, empreintes des anciennes inchangées.
- Tests de l'app : ambiance, tirage des canards, fusion des prises, protocole, fin de partie.
- Dans le navigateur : chaque carte à 390 px et en grand ; un duel complet entre deux onglets.

## Journal des révisions

- 2026-12-23 : première version.
- 2026-12-23, après réalisation :
  - le compte à rebours part quand **chacun a appuyé sur « On y va ! »**, pas dès que les villes
    sont chargées : on a le temps d'écrire son prénom, et ce geste débloque le son sur iPhone ;
  - deux relais seulement (EMQX, HiveMQ) : `test.mosquitto.org` et deux autres ne répondaient pas ;
  - l'horloge est `Date.now` et non `performance.now`, qui peut s'arrêter pendant la veille ;
  - ajouts : « coin coin » moqueur, reprise après un rechargement, place reprise après 20 s
    d'absence, ami qui ouvre l'adresse de l'hôte redirigé comme invité, manches gagnées ;
  - animation : 30 images/s, puis 15, puis figée selon l'appareil ;
  - de près, halos et vitres allumées s'effacent (`approche` dans `matieres.js`) : ils délavaient les
    canards derrière les vitres de Tokyo, contre la règle « bec et œil visibles » ;
  - réglage `mesure` : la mesure rapide change l'empreinte de Lille, d'où `exacte` pour les quatre
    premières villes ; `places`, `aveugles`, `matieres` et `leurres_plus` ajoutés aux thèmes.
