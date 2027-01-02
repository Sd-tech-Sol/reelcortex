# Journal des changements

**Français** · [English](CHANGELOG.md)

Tous les changements notables de ReelCortex sont notés dans ce fichier.

Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/),
et le projet respecte le [versionnage sémantique](https://semver.org/lang/fr/).
Tant que la version commence par `0.`, une version mineure peut contenir des changements incompatibles; ton dossier
de cerveau et tes réglages sont toujours gardés.

## [Unreleased]

## [0.11.40] - 2027-01-02

### Ajouts

- **Tes IA peuvent organiser ton cerveau, avec ton accord à chaque fois** : créer une catégorie, déplacer une fiche, en mettre une à la corbeille. Une case à cocher dans
  Réglages › 🤝 IA, fermée au départ. Dans Claude, la demande de ReelCortex s'affiche avec un bouton pour accepter et un pour refuser. Une IA qui ne sait pas l'afficher
  doit te poser la question, et n'a pas accès à la corbeille.
- **Tous mes sujets, même ceux à venir** : une seule case au lieu de cocher chaque sujet.

### Changements

- Le connecteur des IA parle aussi la version 2026-07-28 de la norme MCP; les versions d'avant marchent toujours.
- **Graphe** a son bouton à côté de **Cerveau** et **Fiches**, en haut, au lieu d'un menu « ⋯ ».
- La présentation animée finit toute seule et montre ton écran d'accueil.

### Retraits

- **L'Atlas** (les étoiles et les planètes) est parti : le cerveau, les fiches et le graphe montrent déjà les mêmes fiches. Aucune fiche n'est touchée. ReelCortex ne demande plus
  à ton IA d'imaginer un monde pour chaque nouvelle catégorie : c'est autant d'utilisation gardée pour tes vidéos.

### Corrections

- Une catégorie créée par un autre programme (Claude Desktop, par exemple) paraît tout de suite dans la fenêtre ouverte.

## [0.11.39] - 2027-01-02

### Ajouts

- **Mettre à la corbeille**, au bas de chaque fiche : la fiche et ses images vont dans la corbeille de ton ordinateur, où tu peux les reprendre. Sur un disque sans
  corbeille (réseau, clé USB), la fiche est rangée à part dans le dossier de ton cerveau : rien n'est jamais effacé pour de bon. Une IA ne peut pas le faire.

### Changements

- **Une fiche ajoutée par Claude ou ChatGPT ressemble maintenant à celles de ReelCortex** : même guide d'écriture, mêmes sections, même mise en page, même source
  en bas. La ligne « ajoutée par… » a quitté la fiche; *Évolution* dit quelle IA l'a ajoutée.
- Des règles plus claires pour tes IA : ajouter seulement quand tu le demandes, chercher d'abord, un seul sujet par fiche, ne rien inventer. ReelCortex refuse un
  doublon ou une fiche incomplète, et dit pourquoi.

### Corrections

- Les « versions d'avant » d'une fiche ne restent plus à l'écran quand tu ouvres un document d'un cerveau relié.

## [0.11.38] - 2027-01-01

### Corrections

- **Le cerveau bouge en douceur.** Passer d'un bouton à l'autre coupait le mouvement net, et le cerveau sautait jusqu'à 13 degrés en une seule image. Maintenant il
  glisse d'un mouvement à l'autre. Les sept réactions et le recul derrière une fenêtre partent et s'arrêtent doucement.
- Ouvrir *Fiches* ne fige plus le cerveau un instant : les cartes arrivent par petits paquets.

## [0.11.37] - 2027-01-01

### Ajouts

- **Ton cerveau dans Claude sur le Web et au téléphone, et dans ChatGPT.** Dans Réglages → IA, ouvre l'accès à distance, colle l'adresse dans ton IA et écris
  le code affiché sur ton ordinateur. Fermé au départ; ton IA voit seulement les sujets cochés, et tu peux la retirer à tout moment. Demande Tailscale (gratuit).
- **Une IA peut modifier une fiche quand tu le demandes**, si tu le coches. L'ancienne version est toujours gardée : compare et remets-la au bas de la fiche.

### Corrections

- **Réglages → IA : chaque clic compte maintenant.** Décocher un sujet pendant que le changement d'avant s'enregistrait pouvait se perdre : la case semblait vide,
  mais l'IA pouvait encore lire. Le dernier clic gagne toujours, et si l'enregistrement échoue, les cases remontrent le vrai choix.
- **Tes appareils reliés sont mieux protégés.** Si leur fichier de réglages était pris un instant par un autre programme, ReelCortex pouvait repartir avec un
  fichier vide. Maintenant il attend, et n'écrit jamais par-dessus ce qu'il n'a pas pu lire.
- Les connexions coupées au milieu ne font plus grossir le journal du programme sans fin, et ce journal a maintenant une taille maximale.
- Au téléphone, un panneau défilé ne glisse plus de côté.

## [0.11.36] - 2027-01-01

### Corrections

Une revue indépendante a cherché comment perdre, écraser ou dédoubler une fiche. Elle a trouvé 17 cas; la plupart demandent que deux choses arrivent au même
instant.

- **Corriger pendant un classement :** si un autre programme change une fiche pendant que ReelCortex la classe, les deux changements restent. « Défaire »
  garde une étiquette corrigée depuis.
- **Retirer une catégorie** dont une fiche est ouverte ailleurs : rien ne bouge, rien ne se dédouble, et l'écran nomme la fiche à fermer.
- **« Supprimer les vidéos après apprentissage »** n'efface que la vidéo exacte qui a été apprise, même si une autre du même nom vient d'arriver.
- **Deux fichiers du même nom déposés** au même moment restent tous les deux. Même chose pour une fiche reçue de ton autre ordinateur et celle que tu corrigeais.
- **Sauvegarde :** une fiche déplacée pendant la sauvegarde n'est plus oubliée. Les copies déjà dans le nuage sont revérifiées; une copie abîmée est refaite.
- **Restaurer** ne remplace jamais un fichier, dit quand un mot de passe n'ouvre que la sauvegarde d'avant (et demande d'abord), et un document qui attendait
  son tour est appris une seule fois, dans le nouveau dossier.
- **Téléphone :** une réponse en retard ne remplace plus une fiche plus récente. Un dossier que l'ordinateur n'arrive pas à ouvrir un moment, ou un disque
  débranché, ne vide plus la copie.
- Liens : aucun n'est coupé dans un très long texte, aucun n'est perdu quand une lecture est interrompue, et « Ne plus suivre » garde ceux qui attendent.
- Une coupure juste après l'écriture d'une fiche n'en crée plus une deuxième. Un contenu très long est resserré par étapes au lieu d'être coupé sans le dire.

## [0.11.35] - 2027-01-01

### Corrections

- Enregistrer **Modifier l'accès** pour un téléphone lui retirait le droit de garder une copie, sans le dire, et le téléphone effaçait ses fiches. La
  case est maintenant montrée, rien de caché n'est changé, et retirer une copie demande d'abord.
- Ouvrir ReelCortex par un lien d'une autre application disait « pas encore jumelé » sur un téléphone qui l'était. La page revérifie et s'ouvre.
- Un téléphone qui n'a pas le droit de garder une copie dit où le permettre. La case « par Internet » dit qu'elle est inutile en Wi-Fi ou avec Tailscale.

## [0.11.34] - 2027-01-01

### Changements

- **Le téléphone lit toujours sa propre copie, tout de suite.** En mode avion avec Tailscale allumé, chaque toucher attendait l'ordinateur jusqu'à
  six secondes avant d'utiliser la copie. Maintenant, les fiches, les images et la recherche s'ouvrent à partir du téléphone, et l'ordinateur est
  consulté derrière : s'il a du neuf, l'écran se met à jour. Une nouvelle version de ReelCortex est prise au complet avant de remplacer l'ancienne.

### Corrections

- Pendant que les fiches se chargent, la fenêtre Fiches ne dit plus « 0 fiches » ni « ton cerveau est vide ». Les cartes montrent un dessin tout de
  suite en attendant leur image, et une fiche lente s'ouvre aussitôt avec son titre et son résumé.

## [0.11.33] - 2027-01-01

### Ajouté

- **Le mode avion sans rien installer sur le téléphone :** dans Réglages → Appareils, « Lire en mode avion » donne à ton ordinateur une
  adresse que les téléphones reconnaissent, grâce à Tailscale. Sur le téléphone, un bouton t'y amène avec le même accès et les mêmes réglages.
  Rien n'est ouvert sur Internet; on te dit d'abord que le nom Tailscale de l'ordinateur devient public. Le certificat se renouvelle tout seul.
- Quand tes fiches sont sur le téléphone, un bouton met l'icône de ReelCortex sur l'écran d'accueil (navigateurs qui le permettent).

## [0.11.32] - 2026-12-31

### Corrections

- **Mode avion sur un vrai téléphone :** Android et l'iPhone refusent de rouvrir sans réseau la page d'un ordinateur qu'ils ne reconnaissent pas.
  La copie était là, mais rien ne s'ouvrait. ReelCortex vérifie maintenant d'abord, montre l'étape qui manque (installer le certificat de ton
  ordinateur) et ne dit plus jamais « Copie » si ça ne peut pas marcher.
- Quand la copie est finie, la fenêtre le dit clairement : « Tes fiches sont sur ce téléphone », tout est à jour, prêt pour le mode avion.
  Vérifier les nouveautés ne ressemble plus à une nouvelle copie quand rien n'a changé.

## [0.11.31] - 2026-12-31

### Ajouts

- Sur le téléphone, **Chercher dans ton cerveau** est devant dès l'ouverture, au-dessus des boutons.
- Avant de copier tes fiches sur le téléphone, ReelCortex montre la place que ça va prendre et attend ton oui. Choisis une image par fiche ou
  toutes les images, suis l'avancement, arrête et reprends quand tu veux.
- **Évolution** a des jalons : sujets, profondeur, mois d'apprentissage, sources, outils, cerveaux reliés, améliorations. Chacun montre où est
  le prochain. Une pause ne fait rien perdre.

### Changements

- Les niveaux de ton cerveau ne s'arrêtent plus à 200 fiches : il y en a toujours un prochain. Un cerveau existant passe tout seul au bon niveau.

### Corrections

- **Mode avion :** le téléphone garde vraiment sa copie. Avec un gros cerveau, il abandonnait avant la réponse de l'ordinateur et affichait
  « Copie » sans rien avoir copié : sans réseau, la recherche, les fiches et l'Atlas ne faisaient rien.
- Sans réseau, la recherche lit le texte complet de tes fiches, et une fiche absente du téléphone le dit.
- Appuyer sur Entrée tout de suite après un mot montre ses résultats.
- Un 2e ordinateur attend maintenant assez longtemps la première copie d'un gros cerveau.

## [0.11.30] - 2026-12-31

### Corrections

- Chercher un ou deux mots n'allume plus que les fiches qui les contiennent. Celles qui s'en approchent par le sens sont sous « Autres résultats ».
- La recherche est prête à écrire dès le clic sur la loupe : la première lettre ne se perd plus.

## [0.11.29] - 2026-12-31

### Ajouts

- Le cerveau réagit quand tu passes la souris sur un bouton ou que tu cliques dessus, et chaque bouton a sa réaction à lui. Le curseur
  **Réactions** de l'égaliseur les règle ou les éteint.

### Corrections

- Quand aucune fiche ne contient tes mots, la recherche ne dit plus « 1 trouvé » : elle montre des suggestions, annoncées comme telles.
- Pendant une recherche, la souris ne touche que les points des fiches trouvées.

## [0.11.28] - 2026-12-31

### Corrections

- Le bouton **micro** est aussi dans la fenêtre Fiches qui s'ouvre depuis le cerveau.

## [0.11.27] - 2026-12-31

### Ajouts

- Bouton **micro** sur l'accueil et dans la recherche des Fiches : clique, parle, et tes mots s'écrivent dans la recherche. Tu peux les
  corriger. Ta voix est transcrite sur ton ordinateur puis effacée; elle n'est jamais envoyée sur Internet.

### Changements

- Un modèle de voix déjà téléchargé s'ouvre sans contacter Internet.

## [0.11.26] - 2026-12-30

### Corrections

- Avec deux IA en même temps, l'une pouvait s'arrêter avant la fin de la file (défaut de la 0.11.25). Aucune fiche n'était perdue.
- Une petite panne n'arrête plus une IA pour de bon : elle reprend où elle en était.

## [0.11.25] - 2026-12-30

### Ajouts

- Bouton **Réessayer** quand le cerveau ne répond pas. ReelCortex recommence aussi tout seul.
- **Accès en pause** : un accès donné vaut pour un seul cerveau. Quand tu en ouvres un autre, tu choisis si la personne le voit aussi.
- `S2B_VERSION` et `S2B_DESINSTALLER` dans l'installation en une commande : revenir à une version précise, ou tout retirer proprement.

### Corrections

- **Sauvegarde** : une copie interrompue reste restaurable, les versions précédentes sont gardées, et chaque fichier restauré est vérifié.
- **Fiches** : deux ajouts en même temps ne s'écrasent plus. Une coupure ne perd ni la fiche ni la vidéo d'origine.
- **Réglages** : un réglage refusé revient à sa valeur d'avant et le dit, au lieu de sembler enregistré.
- Une panne n'affiche plus « 0 fiches ». La recherche ne montre plus les résultats d'un ancien mot.
- **Téléphone** : texte lisible en thème clair; les liens en attente ne sont plus effacés sans le dire; boutons du tri dégagés.
- **Clavier** : les panneaux fermés ne sont plus sur le chemin de Tab, et une fenêtre garde le curseur.
- Longs documents : une partie que l'IA n'a pas lue est signalée dans la fiche.
- Une fenêtre étroite ne diminue plus la qualité du cerveau. Apparence indique la qualité utilisée.
- Désinstaller une copie ne retire plus le démarrage avec Windows d'une autre.

### Sécurité

- Les IA branchées ne reçoivent jamais la transcription, une version périmée d'un document, ni un dossier « local seulement ».
- Les mises à jour vérifient l'empreinte du fichier avant de l'installer.
- Avec Ollama, aucun contrôle n'est fait sur Internet avant ton accord.
- Le journal masque aussi les mots de passe, les invitations et les codes.

### Modifications

- Grosses files d'attente et recherche de doublons beaucoup plus légères.

## [0.11.24] - 2026-12-29

### Ajouts

- **Fermer ReelCortex** depuis Réglages › Essentiel.

### Modifications

- **Plus de petite fenêtre dans la barre des tâches.** Ouvert dans le navigateur ou démarré avec Windows, ReelCortex n'affiche plus rien d'autre.
- Avec `CERVEAU.cmd`, l'ouverture est plus rapide : les composants ne sont revus qu'après une mise à jour.

## [0.11.23] - 2026-12-29

### Modifications

- **Un fond plus calme.** Les rayons de lumière dans l'eau sont éteints au départ. Un curseur « Rayons », dans l'égaliseur, les rallume.

### Corrections

- Sur un écran bas, tous les curseurs de l'égaliseur tiennent sans défiler.

## [0.11.22] - 2026-12-29

### Ajouts

- **Un égaliseur pour le cerveau.** Un bouton à côté du zoom ouvre neuf curseurs : toute la lumière d'un coup, les points des fiches,
  leur taille, le cerveau, les liens, la lueur, le fond, les courants et le mouvement. Le cerveau change en direct, à côté.
- **Six ambiances prêtes** (Équilibré, Douce, Fiches en vedette, Dentelle, Vivante, Calme), et les tiennes à enregistrer.

### Améliorations

- **Ouverture plus rapide.** Les fiches qui n'ont pas changé ne sont plus relues à chaque affichage.
- La première recherche n'attend plus : le moteur se prépare dès que tu cliques dans la case.

### Corrections

- Un petit point de démarrage clignotait sans fin au centre du cerveau.

## [0.11.21] - 2026-12-29

### Corrections

- **Le menu du haut change vraiment le cerveau.** Choisis un cerveau relié : ses documents s'allument, un dossier par région; tu peux y
  entrer, chercher et ouvrir. « Tout » s'appelle maintenant « Mon cerveau ».
- **Le cerveau garde sa finesse.** Une fenêtre recouverte par une autre passait pour un ordinateur trop lent, et le cerveau restait en
  version allégée pendant 7 jours. Sur un ordinateur, plus rien ne baisse en silence.
- **Des points de fiches plus doux** : plus fins et moins éblouissants dans les régions bien remplies.
- **L'application rouvre toujours sur ton propre cerveau.** Rouverte sur un cerveau relié, elle affichait « 0 fiches », comme si tout
  avait disparu. Dans un cerveau relié, le bas de l'écran dit maintenant lequel, avec « Revenir à mon cerveau ».

## [0.11.19] - 2026-12-29

### Changements

- **Une apparence plus sobre** : une seule couleur, celle du cerveau; des boutons pleins, des onglets clairs, un seul cadre par
  fenêtre, moins de lueurs, des textes et des espaces réguliers, des dessins au trait au lieu des emojis. Le cerveau est intact.

## [0.11.18] - 2026-12-29

### Changements

- **Des textes plus clairs et plus professionnels** partout dans l'application, en français et en anglais : plus de mots
  familiers, plus d'emojis devant les titres et les boutons.
- **De nouveaux noms** : « Mutations » devient « Auto-amélioration », « Système immunitaire » devient « Contrôle de sécurité »,
  « Lobes » devient « Cerveaux reliés », « Réflexes » devient « Consignes enregistrées », et la « mère » devient l'« appareil
  principal ». Rien ne change dans leur fonctionnement, ni dans les commandes `s2b`.

### Corrections

- **Chercher avec un cerveau relié** : des documents qui n'avaient en commun qu'un petit mot (« pour », « avec ») remplissaient la
  liste, avant tes fiches un peu moins proches. Ceux qui ont tous tes mots restent en haut; ceux qui en ont la plupart passent
  dans le groupe du bas, quelques-uns seulement; les autres disparaissent.
- **Les vrais titres** des fiches s'affichent dans la liste de recherche même quand tu regardes un cerveau relié, au lieu de
  noms de fichiers.

## [0.11.16] - 2026-12-29

### Changements

- **La recherche par le sens montre deux groupes.** En haut, les fiches qui répondent bien; en dessous, plus discrètes,
  celles qui sont « un peu moins proches » : elles ressemblent aux meilleures, ou contiennent tes mots en passant. Le cerveau
  n'allume que les premières. Partout où tu cherches, téléphone relié compris.

## [0.11.15] - 2026-12-29

### Nouveautés

- **Recherche par le sens** (Réglages › Essentiel). Trouve une fiche même sans le mot exact : « me préparer pour un employeur »
  trouve tes fiches sur l'entrevue d'embauche. Marche dans toutes les recherches de l'application, téléphone relié compris.
  Éteinte tant que tu ne coches pas la case; un modèle gratuit d'environ 235 Mo se télécharge alors une seule fois. Tout se
  passe sur ton ordinateur : aucune fiche, aucune question n'en sort.

## [0.11.14] - 2026-12-29

### Nouveautés

- **Fiches liées** : au bas d'une fiche, celles qui parlent du même sujet, avec ce qu'elles ont en commun. Un clic l'ouvre.
  Les liens trop faibles ne sont pas montrés, et rien n'est écrit dans tes fiches.

## [0.11.13] - 2026-12-29

### Nouveautés

- **Démarrer ReelCortex avec Windows** (Réglages › Essentiel › Démarrage). En silence, à l'ouverture de ta session : aucune
  page ne s'ouvre, et ton téléphone peut le joindre dès que l'ordinateur est allumé. Éteint tant que tu ne coches pas la case.
  Si tu l'éteins dans Windows, c'est respecté.

### Corrections

- **L'icône du Bureau retrouve le ReelCortex qui roule déjà**, même quand un autre programme utilise le port 8765. Avant, elle
  en démarrait un deuxième.
- **ReelCortex se souvient d'un port utilisé par un autre programme** et le lui laisse : sa propre adresse ne change plus.

## [0.11.12] - 2026-12-29

### Changements

- **Touche ou clique à côté d'une fenêtre pour la fermer, partout** : cerveau, Graphe, Fiches et Atlas, sur le téléphone comme
  sur l'ordinateur. Plus besoin de retrouver le bouton qui l'a ouverte. Au doigt, ce toucher ferme seulement la fenêtre. À la
  souris, cliquer une autre fiche l'ouvre à la place, et tourner le graphe ne ferme rien. Un texte que tu as commencé à taper
  dans une fenêtre n'est jamais perdu.

### Corrections

- Dans le Graphe, le bouton Aide ne sort plus des écrans d'ordinateur moyens.

## [0.11.11] - 2026-12-29

### Corrections

- **ReelCortex s'ouvre toujours sur le cerveau.** Passer par Fiches ou par le Graphe changeait l'écran d'accueil sans le
  dire, même quand tu en avais choisi un. Seul le réglage « Écran d'accueil », dans les réglages du cerveau 3D, le change
  maintenant. Si tu y avais choisi un autre écran, choisis-le une fois de plus.

## [0.11.10] - 2026-12-29

### Corrections

- **Retirer un appareil, un invité ou un sujet pose toujours sa question dans l'appli.** La question passait par une
  fenêtre du navigateur. Si le navigateur la bloquait, rien n'était retiré et rien ne le disait. Le bouton dit maintenant
  exactement ce qu'il fait, et Échap annule sans fermer les réglages derrière.

- **La version téléphone fonctionne d'un bout à l'autre.** Boîte à outils et Réglages répondaient « Not Found » : la boîte
  ouvre maintenant tes outils en lecture, et Réglages contient ce qui se règle sur le téléphone. Ce qui ne se fait que sur
  l'ordinateur n'y est plus proposé.
- **Le cerveau n'éblouit plus.** Sa lumière suit le nombre de fiches et la taille de l'écran, sur le téléphone comme sur
  l'ordinateur. Un nouveau réglage Luminosité (Douce, Normale, Vive) permet de l'ajuster.
- **La fenêtre Fiches revenait sans son cadre** après un passage par le Graphe.

### Changements

- **Fiches : touche une catégorie pour y entrer.** La recherche ne cherche alors que dans cette catégorie, et un toucher
  suffit pour chercher partout. Le retour d'une fiche ramène au même endroit. Sur un téléphone, le clavier ne s'ouvre plus
  tout seul.
- **Beaucoup plus léger sur un téléphone.** La première ouverture télécharge environ trois fois moins, le cerveau se dessine
  plus légèrement, et rien ne se dessine derrière une fenêtre ouverte. La copie hors ligne attend que tu ne touches plus
  l'écran, et reprend où elle s'était arrêtée.
- **Ouvrir une fiche est environ dix fois plus rapide côté ordinateur** avec un gros cerveau (1 200 fiches).
- **Le bouton Retour du téléphone referme ce qui est devant**, une couche à la fois, au lieu de quitter ReelCortex.
- Sur un téléphone, toucher le cerveau entre d'abord dans la région; ses fiches sont alors listées.

## [0.11.9] - 2026-12-28

### Sécurité et vie privée

- **Le journal de l'appli ne laisse plus passer de jeton.** Les jetons d'accès, les témoins, les liens d'invitation et
  les clés écrits sous une forme plus longue sont maintenant cachés, comme le nom de ton dossier personnel, même dans les
  anciennes lignes que tu lis ou copies.
- **Une demande brisée ou trop grosse est refusée proprement** par chaque action, au lieu de causer une erreur interne.
- Les clés, les témoins et les mots de passe de sauvegarde sont privés dès la création de leur fichier (Linux et macOS).
- Une fiche ne peut plus afficher un faux bouton.

### Changements

- **Un gros cerveau s'ouvre plus vite.** Les liens entre les fiches se calculent environ dix fois plus vite à
  6000 fiches, et servent encore tant qu'aucun mot-clé ne change. Les liens restent les mêmes.
- Sur un téléphone, la barre du bas montre ses cinq boutons sans couper le dernier.
- Les lecteurs d'écran ont maintenant un vrai nom pour la vue du cerveau et son bouton de retour.

### Ajouts

- Le README explique comment revenir à la version précédente. Ton cerveau et tes réglages restent tels quels.

## [0.11.8] - 2026-12-28

### Corrections

- **Les gros PDF numérisés sont lus jusqu'au bout.** La lecture d'un long PDF numérisé était interrompue par la
  vérification régulière des nouveaux fichiers et recommençait à la première page : elle pouvait ne jamais finir. Chaque
  page est maintenant gardée dès qu'elle est lue.

## [0.11.7] - 2026-12-28

### Ajouts

- **Le texte des photos, des captures d'écran et des PDF numérisés.** Dans tes cerveaux reliés, ReelCortex lit
  maintenant le texte qui est dans les images et les pages numérisées : une lettre numérisée ou la capture d'un message
  se retrouve par ses mots, par toi et par les IA avec qui tu la partages. Tout se fait sur ton ordinateur : les modèles
  de lecture viennent avec le programme, rien n'est envoyé ni téléchargé. La lecture roule en arrière-plan après
  l'indexation, lit une seule fois les copies identiques, reprend où elle était, et se désactive dans Réglages ›
  Cerveaux.
- Quand une IA lit un de ces documents, elle est avertie que le texte vient d'une image et peut contenir des erreurs.

## [0.11.6] - 2026-12-28

### Ajouts

- **Chercher dans un seul cerveau.** Une IA branchée peut maintenant chercher dans un seul cerveau relié ou un seul
  sujet, par son nom (« dans le cerveau du jardin »), et chaque recherche dit combien de documents répondent dans
  chaque cerveau.
- **Les longs documents jusqu'au bout.** Une IA peut demander la suite d'un long document au lieu de s'arrêter à la
  première partie.

### Corrections

- **Les cerveaux reliés ne sont plus noyés.** Pour une IA branchée, tes propres fiches prenaient toutes les places :
  une réponse gardée dans un cerveau relié pouvait rester invisible. Les résultats sont maintenant classés ensemble :
  les documents qui couvrent le mieux la question viennent en premier, peu importe où ils sont.
- **Meilleur classement.** Les mots proches les uns des autres et les mots du titre comptent plus; les noms de dossiers
  et de fichiers des cerveaux reliés sont cherchés aussi; un mot court est cherché en entier; les fichiers techniques,
  les archives et les exports passent après les vrais documents, et une copie identique n'est montrée qu'une fois.

## [0.11.5] - 2026-12-28

### Ajouts

- **Partager seulement les parties choisies de ton cerveau avec une autre IA.** Réglages › 🤝 IA montre tes
  sujets avec deux cases : **Lire** et **Ajouter**, et tes cerveaux reliés, en entier ou dossier par dossier.
  Rien n'est partagé tant que tu ne coches rien, et décocher coupe l'accès tout de suite.
- **Connecteur MCP local** (`s2b mcp`). Claude Desktop et Claude Code peuvent chercher d'abord dans les fiches
  partagées, les lire, et ajouter des fiches neuves qui suivent le modèle de ReelCortex (titre, résumé, contenu
  Markdown, mots-clés). Les fiches ajoutées portent le nom de l'IA; rien n'est jamais modifié ni effacé. Tout
  reste sur ton ordinateur : rien n'est ouvert sur le réseau.
- Bouton **Brancher à Claude Desktop** : ajoute seulement l'entrée `reelcortex` aux réglages de Claude Desktop et
  garde tout le reste. La commande pour Claude Code est affichée, prête à copier.

## [0.11.4] - 2026-12-28

### Ajouts

- **Mise à jour en un clic pour une copie git.** Réglages › Version et mises à jour montre maintenant **Mettre à
  jour** aussi pour une installation git. Le cerveau se ferme, la copie avance (`git pull --ff-only`, jamais de
  fusion), le programme est réinstallé et le cerveau se rouvre. Une copie avec des changements locaux, ou qui ne
  suit pas une branche distante, est laissée telle quelle et la raison est affichée.

### Corrections

- **Vérifier maintenant** donne toujours le résultat, même quand rien n'a changé, et montre la dernière
  vérification.

## [0.11.3] - 2026-12-26

### Corrections

- **L'Atlas reste l'Atlas des planètes.** Zoomer sur une planète avec la molette ouvre maintenant sa galerie de
  fiches, comme un clic, au lieu de t'envoyer sur la vue au sol. La vue au sol reste dans le mode veille et la
  visite guidée.

## [0.11.2] - 2026-12-26

### Changements

- **De la lumière dans l'eau du cerveau.** Derrière le cerveau 3D, de doux rayons de lumière descendent maintenant
  de la surface et des reflets ondulent près du haut, aux couleurs du thème choisi. Le cerveau lui-même ne change
  pas. Le niveau de détail *Léger* garde le fond uni, et avec les animations réduites la lumière reste immobile.

## [0.11.1] - 2026-12-25

### Corrections

- Le fichier `LISEZ-MOI.txt` d'une sauvegarde indique maintenant le bon endroit : Réglages › Essentiel ›
  Sauvegarde dans ton nuage › *Restaurer une sauvegarde…* (il disait Réglages › Cerveaux).

## [0.11.0] - 2026-12-25

Ton cerveau, sauvegardé dans ton propre nuage.

### Ajouts

- **Sauvegarde dans ton nuage.** Réglages › Essentiel › *Sauvegarde dans ton nuage* : choisis ton dossier OneDrive,
  Google Drive, Dropbox ou iCloud Drive (ou une clé USB) et le cerveau y est copié tout seul, chaque heure, chaque
  jour ou chaque semaine. Seul ce qui a changé est copié, rien n'est jamais effacé de la sauvegarde, et un mot de
  passe peut la chiffrer pour que le nuage ne puisse lire ni tes fiches ni même leurs noms. *Restaurer une
  sauvegarde* reconstruit le cerveau dans un dossier vide sur un nouvel ordinateur. Désactivé au départ; c'est ton
  appli de nuage qui envoie les fichiers, jamais un serveur à nous.

## [0.10.0] - 2026-12-25

La version du cerveau 3D : ReelCortex s'ouvre maintenant sur un vrai cerveau 3D, apprend toute la nuit, te suit sur
un deuxième ordinateur et sur ton téléphone (même hors ligne), et vient avec 18 nouveaux tutoriels vidéo.

### Ajouts

- **Ouvrir ce que tu viens d'apprendre.** Dans Apprendre, « ✓ Apprises récemment » vient en premier, les plus
  récentes en haut, chacune avec *Ouvrir la fiche*; l'avis de nouvelle fiche a aussi un bouton *Ouvrir*.
- **18 tutoriels vidéo filmés en direct dans l'appli**, et une bande-annonce : narration en anglais, sous-titres en
  anglais et en français, numérotés dans l'ordre du cours. La galerie les enchaîne, dans un lecteur plus grand avec
  une bande pour passer d'une vidéo à l'autre.

- **Ton téléphone garde aussi une copie.** Quand le ReelCortex principal permet les copies, l'appli du téléphone
  garde la carte du cerveau, chaque fiche et son image d'aperçu. Sans connexion au ReelCortex principal, tu peux
  quand même parcourir, ouvrir les fiches et chercher. Les liens envoyés ou partagés hors ligne attendent sur le
  téléphone et partent dès qu'il est de retour. Touche la pastille en haut pour synchroniser tout de suite ou
  effacer la copie du téléphone.

- **Le même cerveau sur un deuxième ordinateur.** Au premier lancement, choisis « J’ai déjà un ReelCortex sur un
  autre appareil » : relie-toi à ton ReelCortex principal (même Wi-Fi ou Tailscale), compare son empreinte, tape le
  code, et ses fiches sont copiées sur cet ordinateur. La copie se met à jour toute seule toutes les 3 minutes, reste
  lisible hors ligne, et les liens que tu colles sont envoyés au ReelCortex principal, qui fait les fiches. Une
  pastille en haut montre si tu es à jour.

- **L'apprentissage garde l'ordinateur éveillé.** Pendant que la file apprend, y compris quand elle attend la fin
  d'une limite d'utilisation de l'IA, l'ordinateur ne se met plus en veille (l'écran peut quand même s'éteindre).
  Réglage : `moteur.garder_eveille`.
- **L'apprentissage reprend tout seul.** Si l'appli est fermée ou l'ordinateur redémarre pendant que la file
  apprend, la file repart d'elle-même au prochain lancement de ReelCortex (une pause que tu as mise reste en pause).
  Réglage : `moteur.reprendre_au_demarrage`.
- **Barre de zoom sur le cerveau.** Sous le cerveau : dézoomer, un curseur, zoomer et un bouton pour revenir au
  cerveau entier; les touches + et − marchent aussi, et le curseur suit la molette ou le pavé tactile (difficile à
  pincer sur certains portables).
- **Bouton plein écran.** Un bouton en haut à droite met toute l'appli en plein écran, sans la barre d'adresse du
  navigateur ni la barre des tâches; le même bouton ou Échap les ramène.

- **Un vrai cerveau 3D comme écran d'accueil.** ReelCortex s'ouvre maintenant sur un cerveau humain translucide vu
  de face, comme une méduse : chaque sujet vit dans sa propre région et chaque fiche est un point de lumière. Les
  noms apparaissent au survol; clique une fiche pour l'ouvrir, ou une région pour y plonger et voir ses fiches. Une
  activité vivante parcourt le cerveau pendant l'apprentissage des vidéos. L'animation d'ouverture (un seul point
  de lumière, puis les neurones nagent vers leurs régions), la musique et le mode veille fonctionnent dessus.
  Réglages : couleurs méduse, abysses ou corail, détail, lueur, rotation, noms des régions, activité au repos.
  Modèle du cerveau : Human Reference Atlas (HuBMAP), CC BY 4.0.
- **Une icône de cortex.** L'appli, le raccourci du bureau et la page utilisent maintenant un cortex vu de face au
  lieu de la planète.
- **Plus clair autour du cerveau.** Sept options (Apprendre ressort), le reste sous Plus; l'apprentissage montre
  « étape n sur 5 » avec une barre de progression; une fiche apprise et une séance terminée ont chacune leur petit
  moment.
- **Fiches, le nouvel écran d'accueil.** ReelCortex s'ouvre sur un tableau de bord de tout ce que tu as appris :
  sujets et sous-catégories sur le côté, fiches récentes d'abord, filtres par type (recettes, techniques, astuces,
  outils, faits), cartes ou index de A à Z, et sa propre recherche dans tes fiches et tes dossiers reliés. Une fiche
  s'ouvre dans le panneau de côté habituel.
- **Les longues vidéos, lues au complet.** Vidéos YouTube entières, documentaires, cours et conférences : une
  transcription de plus d'environ 20 minutes de parole est lue partie par partie (l'IA prend des notes de lecture
  sur chaque partie, puis écrit une seule fiche à partir de toutes, avec des repères de temps). Les longues vidéos
  ont plus d'images (jusqu'à 32 pour l'IA, 12 dans la fiche) et sont téléchargées en 480p au plus après 20 minutes.
  Plus de formats vidéo sont acceptés (WMV, FLV, MPEG, TS…) et des fichiers jusqu'à 8 Go peuvent être déposés sur
  la page.
- **Documents.** Dépose un fichier PDF, Word (`.docx`) ou OpenDocument (`.odt`) : son texte est lu page par page,
  les images utiles d'un PDF sont gardées, et il devient une fiche comme une vidéo (en parties quand il est long).
- **Tes propres prompts et skills.** Colle un prompt (ou un `SKILL.md`) dans Apprendre ou dans la boîte à outils IA
  (**＋ Ajouter un prompt ou un skill**), ou dépose un prompt `.prompt`, un skill `.skill` ou un paquet de skill `.zip`
  sur la page. Ton IA le range dans le bon domaine de la boîte à outils (ou en crée un) et écrit un court mode
  d'emploi en haut : à quoi il sert, quand et comment l'utiliser, quoi remplir d'abord, un exemple. Le texte est
  gardé exactement tel quel; un paquet de skill est gardé entier et jamais décompressé; rien n'est installé ni
  lancé, et il reste « à essayer » tant que tu ne l'adoptes pas. Les outils s'affichent maintenant par type et par
  domaine dans le tableau de bord Fiches.
- **La source, toujours visible.** Chaque fiche montre le lien de la vidéo bien en vue en haut du panneau de la
  fiche et au bas du fichier Markdown, avec le créateur, la durée et la date de publication; pour un fichier que tu
  as donné, son nom, sa durée ou ses pages, sa taille et sa date d'ajout.
- Trois vues dans la barre du haut : **Fiches**, **Graphe** et **Atlas**. Ton dernier choix entre Fiches et Graphe
  est gardé pour la prochaine fois. Sur un téléphone, les sujets défilent en rangée au-dessus des fiches.

### Changements

- **Chaque option du cerveau ouvre une fenêtre holographique.** Apprendre, Fiches, Boîte à outils, Évolution,
  Mutations, Réglages et Plus s'ouvrent maintenant dans une fenêtre presque plein écran qui sort du cerveau : la
  région de l'option s'allume, une ligne de lumière court vers le centre et se déplie en écran transparent, pendant
  que le cerveau recule et reste visible derrière. Cliquer une autre option replie la fenêtre dans le cerveau et
  ouvre la suivante. Chaque fenêtre a son emblème lumineux, sa couleur, sa courte phrase et ses chiffres en direct.
  Fiches ouvre une galerie avec recherche et filtres par sujet; le tableau complet est à un clic. Tous les boutons et
  fonctions existants restent les mêmes, et hors du cerveau les panneaux gardent leur place.

- **Le graphe et l'atlas passent au second plan.** Ils restent à un clic, derrière ⋯ dans les onglets et Plus autour
  du cerveau.

- L'animation d'ouverture ne joue plus à chaque lancement quand Fiches est l'écran d'accueil; active-la dans
  Apparence › Fond, ou fais du Graphe ton écran d'accueil pour la garder comme avant. La démo en ligne arrive aussi
  sur Fiches.
- Les boutons propres au graphe (vitesse, musique, 2D/3D, étiquettes, effets, lumière, recentrer, mode veille)
  s'affichent seulement dans la vue Graphe; le bouton rond de l'Atlas est remplacé par l'onglet Atlas.
- Le README, la page du projet et leurs captures mettent maintenant en avant le tableau de bord Fiches, et
  expliquent ce que ReelCortex accepte (vidéos courtes et longues, fichiers vidéo, documents, tes autres seconds
  cerveaux) et comment tout reste sur ton ordinateur.
- L'IA reçoit seulement le nom d'un fichier vidéo ou d'un document, jamais son chemin complet sur ton ordinateur.

### Retraits

- **Les parties en monde de blocs** : BrainCraft, les pièces des catégories (cuisine, forêt, salle des serveurs,
  labo…) avec leur personnage, le camp de bushcraft, la chasse au trésor et le style Blocs des paysages de planètes.
  L'Atlas garde ses galeries, ses paysages et ses objets de planète, maintenant aux couleurs sous-marines du cerveau
  quand aucun style de ciel n'est choisi (60 styles de ciel, deux nouvelles palettes). Les liens d'invitation qui
  ouvrent l'Atlas marchent toujours.

### Corrections

- **Le cerveau ne paraît plus vide, puis plein.** Dans un grand cerveau, les fiches arrivaient après que l'ouverture
  avait été sautée; maintenant l'ouverture joue toujours et les fiches s'allument une à une, en se reliant entre
  elles.
- **Les suggestions de sujets** (Réglages › Apprentissage) s'affichent en rangées de verre comme le reste de l'appli,
  et non plus en simples liens soulignés.
- **Une limite hebdomadaire de l'IA attend maintenant son jour.** « resets Dec 21, 12am » était lu comme une heure
  inconnue, et le moteur réessayait toutes les 30 minutes pendant deux jours; il attend maintenant la date donnée.

- **Plus de fenêtres de terminal pendant l'apprentissage (Windows).** Chaque fiche ouvrait des fenêtres de console
  pour Claude Code, Codex et ffmpeg; elles tournent maintenant toutes cachées (les fenêtres demandées exprès, comme
  la mise à jour, s'ouvrent toujours).

- **Éclairs pendant l'ouverture du cerveau.** Une rare valeur invalide dans la lueur pouvait rendre une image
  entière noire; l'ouverture est aussi plus douce (les neurones apparaissent en fondu, le point de lumière respire
  lentement).
- **La musique n'éblouit plus.** En suivant la musique, le cerveau scintille maintenant neurone par neurone au lieu
  d'allumer des régions entières, avec une lueur adoucie et plafonnée, et il bat comme un cœur (deux pulsations à
  chaque temps) au lieu d'un faible gonflement constant.
- **L'activité ressemble à des circuits électriques.** L'activité d'apprentissage et de repos allume des pistes de
  circuit à angles qui se ramifient dans chaque région, et des courants parcourent les faisceaux, à la place des
  grosses boules de lumière colorées.
- **Thème clair sur le cerveau.** L'accueil du cerveau est toujours montré de nuit (un cerveau lumineux et
  translucide disparaît sur un fond clair), donc le bouton de thème y est caché au lieu de ne rien faire; le thème
  clair s'applique toujours au tableau des fiches, au graphe et à l'Atlas.

## [0.9.0] - 2026-12-12

### Ajouts

- Les planètes de l'Atlas ouvrent une galerie illustrée de fiches. Choisis une affiche pour lire la fiche complète
  et ses captures, puis ferme-la pour revenir à la même galerie et à la même planète.
- Chaque cerveau a des planètes et des paysages stables, générés sur place, y compris pour les nouvelles
  catégories. La pêche et le camping restent séparés.
- Les apparences Paysage et Blocs partagent les mêmes catégories et les mêmes fiches.

- Trois fonds de graphe procéduraux : Aurore polaire, Horizon lunaire et Pluie de météores.
- L'atlas spatial a des commandes directes pour Apparence, Réglages et Mode veille. Sortir du plein écran ramène à
  la vue de l'Atlas d'où tu es parti.
- La galerie du projet commence maintenant par trois looks 2D, une courte vue 3D et une fiche de recette.
- Une démo en ligne sur la page du projet : la vraie interface sur le cerveau de démonstration synthétique, dans ton
  navigateur, rien à installer (lecture seulement). Liens en haut du README et sur la page du projet.
- Ollama sans terminal : quand tu choisis le moteur local gratuit, ReelCortex te dit si Ollama est installé et
  lancé, ouvre sa page de téléchargement officielle au besoin, et télécharge pour toi le modèle de vision (environ
  6 Go) avec une barre de progression.

### Changements

- Les étiquettes de la carte de l'Atlas ont une typographie plus discrète, des statistiques neutres et des
  repères colorés; sa navigation utilise des icônes au trait.
- Le mode veille cache les étiquettes du graphe et de l'Atlas sans changer ta préférence d'affichage normale.
- L'Atlas s'ouvre sur une vue en orbite épurée. La navigation est offerte sur demande; choisir une sous-catégorie
  montre sa planète sans ouvrir la galerie. Clique la planète, ou appuie sur Entrée quand elle a le focus, pour
  ouvrir la galerie.
- Le mode veille de l'Atlas visite le paysage 3D de la catégorie avant de revenir en orbite, avec les mondes de
  blocs d'origine comme style de rechange.

### Corrections

- La démo publique s'ouvre de nouveau sur la présentation animée, aussi pour les visiteurs qui reviennent. Zoome
  pour entrer dans l'Atlas.
- Le vieux fond mandala et ses scènes sont retirés de l'appli et de la démo. Les mandalas enregistrés passent au
  champ d'étoiles ou à Cristal infini sans changer tes autres préférences.
- Le graphe 2D respecte maintenant les réglages de forme et de taille des fiches, de lueur et d'opacité des liens.
- La fabrication de la démo en ligne ne lit plus les modèles de projet de la machine qui fabrique la démo.

## [0.8.1] - 2026-12-10

### Corrections

- Une proposition de monde enregistrée par une ancienne version avec moins de 4 stations n'est plus offerte ni
  appliquée; tu peux en demander une nouvelle.
- Les visiteurs invités qui ont choisi « arriver directement dans l'Atlas » y arrivent maintenant d'eux-mêmes après
  l'animation d'ouverture, au lieu de s'arrêter sur le choix Atlas · Graphe.
- Quand tu changes ce qu'un invité peut voir, sa page ouverte se met à jour en quelques secondes (elle se recharge
  avec les nouvelles catégories) au lieu de montrer les anciennes jusqu'à ce qu'il recharge, même si sa page se
  reconnecte plus tard.
- Les mondes imaginés par l'IA doivent maintenant avoir au moins 4 stations, comme le dit la charte des mondes
  (3 étaient acceptées).
- Page du projet : elle ne dit plus que chaque vidéo est effacée; les fichiers vidéo que tu déposes sont déplacés,
  les fichiers ailleurs restent en place.
- Atlas : les noms des étoiles et des planètes ne se chevauchent plus jamais, quel que soit le style de ciel ou
  l'angle de la caméra. Un nom qui en couvrirait un autre se déplace sur le côté ou plus bas, ou s'efface quand il
  n'y a pas de place.
- README et FAQ : exception macOS pour suivre le son de l'ordinateur, ce qu'une fiche garde d'un fichier vidéo
  (son nom de fichier), et comment ReelCortex s'ouvre après l'installateur Windows (sa propre fenêtre) ou après la
  commande d'une ligne (ton navigateur).

### Changements

- README : chaque capture et l'animation du haut ont été refaites pour montrer à quoi l'appli peut ressembler
  (50 ambiances × 101 scènes), avec des prompts prêts à l'emploi pour installer ReelCortex avec un assistant IA
  (ChatGPT, Claude, Gemini, Copilot, Claude Code, Codex…) sur Windows, macOS ou Linux, en anglais et en français.
- README : une FAQ beaucoup plus longue (ce qui arrive exactement à une vidéo, ce qui sort de ton ordinateur, usage
  hors ligne, sûreté de l'IA, doublons, espace disque, désinstallation…), chaque réponse vérifiée dans le code et
  gardée vraie par des tests automatiques. Les notes sur la vie privée ne disent plus que la vérification des mises
  à jour est la seule requête automatique : le système immunitaire lit aussi un dépôt GitHub ou un paquet PyPI/npm
  qu'une vidéo suggère (il ne le lance jamais).

## [0.8.0] - 2026-12-09

### Ajouts

- Un seul chemin à travers ton cerveau, chaque vue dans la suivante : le ciel (Atlas) › une planète › son monde de
  blocs (BrainCraft) › entre dans le bâtiment de la catégorie (ou passe la barrière de son site extérieur :
  camping, quai de pêche, potager) pour arriver dans le monde détaillé de cette catégorie, avec son personnage et
  ses stations; ressors par la porte pour revenir. Les raccourcis de côté vers le monde et vers BrainCraft sont
  retirés.
- BrainCraft est maintenant le sol des planètes de l'Atlas : choisis une étoile, puis une planète, et **Atterrir à
  la surface** pour marcher dans un monde de blocs 3D fait seulement des fiches de cette planète (il remplace le sol
  2D; le bouton BrainCraft séparé est retiré). Entre dans les bâtiments par la porte : à l'intérieur, les murs sont
  des bibliothèques et chaque livre est une fiche (appuie sur E ou clique-le pour le lire). Espace pour sauter. Les
  visiteurs invités arrivent maintenant dans l'Atlas.
- Un arbre de la connaissance se dresse au milieu de chaque monde de blocs : chaque fruit est une de tes catégories
  et ouvre un portail (avec un effet de tunnel de lumière) vers son monde. Des murs invisibles t'empêchent
  maintenant de tomber du bord.
- Recherche dans le monde de blocs : tape dans « 🔎 Chercher ici… » et choisis une fiche; ton personnage marche
  jusqu'au bâtiment de la catégorie, y entre, et le monde s'ouvre sur la station qui contient la fiche (mise en
  évidence). Dans une destination, il marche jusqu'à la balise de la fiche; dans une maison de livres, il se tourne
  vers le bon livre.
- La pêche a son propre monde au bord de l'eau (lancer, nœuds de pêche, leurres, poissons, préparation des
  prises…), séparé du camping.
- Atlas : 50 styles de ciel au choix (🎨 dans l'Atlas, ou Apparence › « Ciel de l’Atlas ») : 5 familles (Réaliste,
  Nébuleuse, Galaxie, Constellation, Cerveau) × 10 palettes inspirées de vraies nébuleuses. Le fond a maintenant
  l'allure d'une photo détaillée du ciel profond, calculée une seule fois par la carte graphique (filaments, bandes
  de poussière sombre, la bande de la Voie lactée, fine poussière d'étoiles), avec beaucoup moins de lignes au
  départ.
- Quand tu demandes à l'IA d'imaginer un monde, tu peux maintenant écrire un souhait (par exemple « un chalet de
  montagne avec un poêle à bois »); la charte des mondes encadre toujours ce qu'elle peut proposer.

### Changements

- La page d'ouverture se termine sur une vue lointaine de l'étoile centrale de ton cerveau : clique-la ou zoome
  pour plonger dans l'Atlas; des liens discrets **Atlas · Graphe** en dessous. Dézoomer complètement hors de l'Atlas
  (ou Échap sur la carte des étoiles, ou le logo en haut à gauche) te ramène à cette page sans recharger.
- La carte des étoiles de l'Atlas continue maintenant la page d'ouverture : plus de sol quadrillé; l'étoile centrale
  de ton cerveau est au milieu, chaque catégorie est une étoile enveloppée de son propre nuage de neurones et de
  courtes synapses, reliée au centre par de fins fils colorés; tu arrives de loin, comme en plongeant dans l'étoile
  de l'ouverture.
- L'animation d'ouverture joue maintenant chaque fois que la page s'ouvre, F5 compris. Seuls les rechargements faits
  par l'appli elle-même (2D/3D, langue, cerveau, apparence, mise à jour) la sautent.
- L'écran séparé du « camp de bushcraft » est retiré : ses coins de forêt (hamac, abri de neige, pièges, fumoir…)
  s'affichent maintenant dans la liste du monde Forêt. Choisir une station arrête la relecture automatique, et ses
  fiches défilent jusqu'à l'écran.
- 3D beaucoup plus fluide : BrainCraft et l'Atlas demandent la carte graphique puissante, le cerveau caché arrête de
  se dessiner derrière eux, seules les faces visibles des blocs sont dessinées (environ 7 fois moins de triangles),
  3 lumières au plus, et la résolution s'adapte quand des images sautent. Un petit compteur d'images par seconde
  s'affiche dans BrainCraft.
- Ouverture plus fluide : le graphe du cerveau ne se dessine plus (et ne fait plus aucun travail à chaque image)
  sous l'ouverture, l'Atlas, le monde de blocs ou un monde; il reprend quand tu y reviens.
- Windows (installation depuis les sources) : `CERVEAU.cmd` ne laisse plus de fenêtre de console noire ouverte. Le
  cerveau s'ouvre dans ton navigateur, la console se ferme, et une petite fenêtre « Cerveau » attend réduite dans la
  barre des tâches : ferme-la pour arrêter le cerveau. `CERVEAU.cmd console` garde l'ancien comportement. Relance
  `RACCOURCI.cmd` pour que le raccourci du bureau démarre réduit.

### Corrections

- Corrections après un test complet par un utilisateur : Échap revient maintenant en arrière une étape à la fois
  (recherche, Personnaliser, plein écran, fond de l'océan); l'Atlas ne reste plus noir après un redimensionnement;
  les étiquettes du monde de blocs ne se couvrent plus et ne se cachent plus sous la barre du haut; la molette entre
  dans l'étoile ou la planète sous le pointeur; les touchers marchent sur les téléphones; les mondes ne changent
  plus d'eux-mêmes la station choisie; la plongée dans l'Atlas ne fait plus d'éclair blanc; passer en 2D/3D ne
  rejoue plus l'ouverture; « marteau » et « marinade » ne mènent plus au fond de l'océan.

## [0.7.1] - 2026-12-09

### Sécurité

- Accès à distance : le tunnel Internet a maintenant sa propre entrée, réservée à l'ordinateur lui-même
  (`http://127.0.0.1:<port+2>`); l'écoute du réseau local refuse les requêtes relayées et le nom public. **Si tu as
  configuré Tailscale Funnel avec la 0.7.0, lance la nouvelle commande affichée dans Réglages › Appareils.** Les
  appareils jumelés n'entrent plus par Internet sauf si tu le permets; une invitation sans Internet n'a pas de lien
  public.
- Invités limités à certaines catégories : la copie, le flux d'événements et les compteurs respectent maintenant
  leurs catégories; un accès retiré pendant qu'un flux d'événements est ouvert est coupé en quelques secondes.
- Chasse au trésor : un coffre ne révèle plus une fiche d'une catégorie cachée; vérification plus stricte des
  fichiers médias (pas de liens).
- Funnel est seulement activé vers l'entrée en marche de ReelCortex lui-même, et retiré quand tu fermes l'accès
  Internet. Les droits Internet enregistrés par la 0.7.0 pour les appareils jumelés sont remis à zéro (permets-les de
  nouveau dans Réglages › Appareils si tu veux).
- Les fiches liées (liens symboliques) ne sont plus montrées sous la catégorie du lien; l'index de recherche les
  retire.
- Le relais Funnel est retiré quand ReelCortex se ferme (rouvre-le dans Réglages › Appareils au prochain lancement);
  un retrait raté est réessayé; un relais mis à la main est géré; un vieux relais 0.7.0 vers le port local est
  signalé.

### Corrections

- Apprendre un sujet tout seul : une recherche va toujours dans le cerveau où elle a commencé; ✓/✗ doit être
  explicite; les sujets inactifs ne sont pas cherchés à la création; un passage quotidien est réservé avant de
  chercher.

## [0.7.0] - 2026-12-08

### Ajouts

- **Apprendre un sujet tout seul** (Réglages › Apprentissage) : donne un sujet et ton cerveau cherche chaque jour
  de courtes vidéos YouTube (sans compte, sans clé). Au départ, elles attendent ton ✓; ou choisis « direct ».
  Vidéos par jour, durée maximale, mots exclus; une chaîne que tu écartes 3 fois n'est plus suggérée.
- **Chasse au trésor dans BrainCraft** : cache une fiche, une photo, une vidéo ou un son près d'un bâtiment, sur la
  place ou sur la Lune, pour tout le monde ou pour des invités choisis, avec un indice et un ordre facultatif. Les
  invités ont leur propre carte au trésor; ouvrir un coffre le fait sauter et éclater d'or. Tu vois qui a trouvé
  quoi. Les médias restent dans ton cerveau, jamais envoyés ailleurs.
- **Destinations BrainCraft** : les fiches sur la Lune, Mars, l'espace, l'océan, les montagnes ou le vol ont leur
  propre lieu. Une fusée, un sous-marin, une montgolfière ou une arche lumineuse t'y emmène; chaque lieu a son
  avant-poste et une balise lumineuse par fiche (faible gravité sur la Lune!).
- **Inviter quelqu'un directement dans BrainCraft** : coche « Atterrir directement dans BrainCraft » en invitant;
  ton invité arrive sur l'île de blocs et voit seulement les bâtiments des catégories que tu as choisies.
- **51 nouvelles figures de cerveau** (101 scènes en tout) : tes fiches placées dans un œil cosmique qui cligne et
  réagit quand tu cliques, un arbre de vie lumineux avec des spores qui montent, la spirale de Fibonacci, des
  mandalas, la fleur de vie, le cube de Métatron, des nébuleuses, un atome aux électrons rapides, un soleil, un
  lotus, un tore, un nautile, le yin-yang, un flocon de neige, une ruche, un vortex… Aperçus animés dans la galerie;
  réglages de couleur, de vitesse, de densité et d'animation.
- **Ouverture animée** : le logo cerveau-planète, des neurones qui naissent aux couleurs de tes régions, le nom et
  le stade de ton cerveau, puis un zoom doux dans le cerveau. On peut la sauter d'un clic, une fois par onglet, la
  désactiver ou la rejouer (Apparence › Fond).
- **Inviter quelqu'un dans ton cerveau, rien à installer** (Réglages › Appareils › « Qui peut voir mon cerveau ») :
  un lien personnel à usage unique et un QR par personne, avec ce qu'elle peut voir (tout le cerveau ou des
  catégories choisies), si elle peut envoyer des vidéos, et la durée du lien. Change ou retire l'accès de n'importe
  qui en un clic. Accès Internet facultatif par Tailscale Funnel (guidé en 3 étapes) : les invités ouvrent un simple
  lien https de chez eux; seules les invitations marchent ainsi.
- **BrainCraft** : ton cerveau transformé en monde de blocs, généré à partir de tes catégories. Un repère en forme
  de cerveau au milieu; un bâtiment par catégorie, dans le style de son sujet (cabane en rondins et feu de camp pour
  le camping, cabane sur pilotis pour la pêche, maison de briques à la cheminée fumante pour la cuisine, tour néon
  pour la cybersécurité, labo de verre pour l'IA…). Les bâtiments grandissent avec tes fiches et chaque fenêtre
  allumée est une fiche. Promène-toi, clique un bâtiment pour voir ses fiches. Cycle jour et nuit. Tout est dessiné
  en code (aucun élément de jeux existants).
- **Fonds** : Apparence › Fond — uni, dégradé, ciel étoilé, nébuleuse, un mandala cosmique animé, ou ta propre
  image. « Auto » donne à chacune des 50 ambiances un fond assorti.
- **Icône Appareils** 📱 dans la barre du haut; l'onglet Appareils s'ouvre au démarrage tant qu'aucun appareil n'est
  jumelé.
- Bouton **plein écran** ⛶ sur les téléphones (cerveau et mondes); dans les mondes, la liste des stations se replie
  sur les téléphones.
- Le jumelage montre un code QR par réseau : le Wi-Fi d'abord, puis Tailscale (joignable de partout).
- **Charte des mondes** : quand une nouvelle catégorie apparaît, ton IA propose son monde (pièce, stations et
  bâtiment BrainCraft) selon les règles de l'appli — rien d'intérieur dehors, des gestes qui vont avec chaque objet,
  des mots-clés qui apparaissent vraiment dans tes fiches. L'IA écrit seulement une recette que ReelCortex vérifie
  et corrige; tu vois les corrections et décides de l'appliquer ou non. Peut être désactivée.
- Monde Forêt : tout est dehors maintenant (un ruisseau au lieu d'un évier, une souche pour la carte, un billot, une
  marmite sur le feu) avec trois nouvelles stations : nœuds, pêche, premiers soins. Potager : bacs à compost et
  arbre fruitier.

### Corrections

- Fil d'Ariane : cliquer un niveau intermédiaire (par exemple « Sport › Entraînement ») y ramène maintenant.
- Le code QR de jumelage pointait vers l'adresse Tailscale avant celle du Wi-Fi sur les ordinateurs avec Tailscale.

## [0.6.0] - 2026-12-07

### Ajouts

- Labo des mutations : dans une version installée (uv, pipx, pip), une mutation qui ajoute une bibliothèque peut
  maintenant être intégrée. Les paquets (wheels) sont téléchargés pour ton ordinateur dans un conteneur qui a accès
  au réseau mais à aucun code de la mutation, puis vérifiés sur ton ordinateur sans rien lancer (empreinte PyPI,
  pas de fichier `.pth`, aucun changement à un paquet installé, analyse immunitaire de chaque paquet ajouté). Les
  tests du labo utilisent les mêmes versions, et tout est installé hors ligne en une étape. Annuler garde les paquets
  ajoutés (inutilisés). Un paquet réservé à Windows, qui ne s'installe pas dans le conteneur de test Linux, ne peut
  pas être testé, donc une telle mutation reste non intégrable.

### Changements

- Nouvelle dépendance : `packaging` (étiquettes, marqueurs et versions des paquets pour le labo).
- Les fabrications utilisent maintenant des actions GitHub qui tournent sur Node 24 (checkout v7, setup-python v7,
  artifacts v7/v8, Pages v5/v6), avant le retrait de Node 20 des machines de GitHub.

## [0.5.0] - 2026-12-07

### Ajouts

- **Le labo peut maintenant intégrer une mutation dans une version installée** (uv, pipx, pip). Le paquet de la
  mutation et celui de la version d'avant sont fabriqués une fois dans le conteneur sans réseau et comparés aux
  sources; les tests tournent sur le paquet lui-même. *Intégrer* ferme le cerveau, installe ce paquet exact hors
  ligne (sans résolution de dépendances, sans fabrication sur ton ordinateur), rouvre le cerveau, et la mutation
  devient *Intégrée* seulement quand les fichiers utilisés sont exactement ceux qui ont été testés. *Annuler* remet
  la version d'avant de la même façon. Une mutation qui ajoute une dépendance ou change les points d'entrée du
  programme s'intègre encore seulement dans une copie git ou un dossier de sources. L'appli Windows empaquetée
  (`.exe`) garde seulement le rapport.

### Corrections

- Après une mise à jour lancée en ligne de commande sur Windows, le message ne dit plus que le cerveau se rouvre
  tout seul (seule la fenêtre du cerveau est rouverte, jamais une commande ponctuelle).

## [0.4.0] - 2026-12-07

### Ajouts

- **Le labo des mutations.** Une mutation d'outil ou de raisonnement que tu approuves peut maintenant être codée
  pour vrai : *Lancer le labo* fait une copie du programme et ton agent (Claude Code limité à lire et modifier des
  fichiers, Codex dans son propre bac à sable sans réseau, ou une commande que tu choisis) y réalise l'idée. La copie
  est ensuite **figée** (empreintes SHA-256), le système immunitaire vérifie ce qui a changé (versions des
  dépendances, système de fabrication, code risqué, fichiers sensibles, binaires, liens symboliques), et les tests
  tournent **dans un conteneur Docker ou Podman** : sans réseau, sans privilèges, copie en lecture seule, les tests
  et réglages de test d'origine, aucun de tes fichiers ni de tes variables d'environnement. Sans conteneur, le labo
  ne démarre pas, et un changement refusé n'est jamais lancé. Tu lis le rapport et les différences, puis tu
  **intègres** exactement la copie figée qui a été vérifiée et testée (commit git, ou copie de fichiers avec
  vérification des conflits et sauvegarde) ou tu la **rejettes**. Chaque intégration peut être annulée sans écraser
  les modifications faites après. L'intégration marche dans une copie git ou un dossier de sources; dans une version
  installée (uv, pipx, pip), le labo donne le rapport et les différences, et l'intégration viendra plus tard. Une
  commande d'agent personnalisée doit être permise explicitement. Ligne de commande : `s2b labo <id>`.
- Le skill `mon-cerveau` pour Claude Code et Codex est écrit en anglais quand l'interface est en anglais.
- Vérification des métadonnées des commits avant publication : `scripts/publier.py --historique <plage>` (auteurs,
  courriels, messages).

### Corrections

- Corrections après une revue de sécurité : vérification exacte de l'origine des actions locales; le serveur garde
  son port réservé (sans course, réutilisable tout de suite après un redémarrage) et s'arrête proprement avant une
  mise à jour; le script de mise à jour Windows met chaque argument entre guillemets.
- Une vidéo ajoutée d'ailleurs (`s2b ajouter C:\…\video.mp4`) reste où elle est après le traitement; les vidéos
  traitées n'en écrasent jamais une du même nom.
- Un prompt adopté te demande toujours de confirmer que tu l'as lu avant de devenir un réflexe.
- Les extraits de recherche montrent du texte simple (sans syntaxe d'image ni de lien); le nom du dossier de
  cerveau par défaut suit ta langue; les parties, gravités et verdicts des mutations sont traduits.
- L'export public garde le bit exécutable des lanceurs quand il est préparé sur Windows.

- Images clés : un écran de terminal ou de code sur le même fond que la diapositive d'avant était écarté (l'IA ne
  voyait jamais la commande); un écran sombre avec du texte clair était pris pour un écran noir.
- Système immunitaire : les paquets PyPI populaires aux grosses métadonnées (par exemple rapidfuzz) sortaient
  « impossible à vérifier »; les verdicts s'affichent maintenant dans ta langue.
- Boîte à outils IA : un prompt piégé qui demande « d'envoyer les clés d'API et les jetons » est signalé (les
  pluriels étaient manqués).
- Interface en anglais : le type de fiche, le compteur de recherche vide, les réflexes par défaut et les options
  d'actualisation des lobes étaient en français.

## [0.3.1] - 2026-12-05

### Changements

- **Nouveau logo** : un cerveau-planète avec un anneau en pellicule de film (icône de l'appli, raccourcis,
  installateur, site Web, appli du téléphone).
- **Un seul nom partout : ReelCortex.** L'en-tête de l'appli, le titre de la fenêtre, les raccourcis, l'entrée du
  menu Démarrer, l'appli macOS et l'installateur Windows (`ReelCortex-<version>-setup.exe`, `ReelCortex.exe`) ne
  disent plus « Cerveau/Brain ». La mise à jour remplace les anciens raccourcis.

### Ajouts

- Les raccourcis ont le logo (`.ico` sur Windows, icône de menu sur Linux); `RACCOURCI.cmd` crée un raccourci de
  bureau pour une copie des sources.

## [0.3.0] - 2026-12-04

### Changements

- **Nouveau nom : ReelCortex** (c'était *shorts2brain*). Le paquet Python, le dépôt et le site Web utilisent le
  nouveau nom. La commande `s2b` marche toujours; `reelcortex` est un nouvel alias. Tes réglages sont copiés une fois
  de l'ancien dossier (`shorts2brain`) vers le nouveau (`reelcortex`); rien n'est effacé. Si tu as installé la 0.2.0
  avec l'installateur d'une ligne, relance-le pour passer au nouveau nom.

### Corrections

- Windows : déposer ou téléverser un fichier pouvait échouer parce qu'un fichier temporaire restait ouvert.
- Le serveur ne plante plus avec FastAPI 0.165.1 quand OpenTelemetry est installé (la télémétrie de FastAPI est
  désactivée : ReelCortex n'envoie rien nulle part).
- `--host 0.0.0.0` est refusé : utilise Réglages › Appareils pour un accès sûr depuis tes autres appareils.

### Ajouts

- Plus de captures, une démo animée, une image d'aperçu pour les réseaux sociaux, `llms.txt`, un plan du site et
  des données structurées sur le site Web.

## [0.2.0] - 2026-12-03

Première version publique.

### Ajouts

- **Anglais et français.** Toute l'interface, la ligne de commande et l'installateur sont bilingues. L'anglais est
  la langue par défaut; la langue suit ton système (`auto`) et peut être changée dans Réglages. Les fiches sont
  écrites dans la langue que tu choisis, à part de l'interface.
- **Installation sur Windows, macOS et Linux** en une commande (`install.ps1` / `install.sh`), plus un installateur
  Windows (`.exe`) joint à chaque version. Des lanceurs pour chaque système.
- **Mises à jour.** L'appli montre sa version, peut vérifier la dernière version de ce dépôt (désactivable, sans
  télémétrie) et se mettre à jour elle-même. Une mise à jour ne touche jamais à ton cerveau ni à tes réglages.
- **Appareils reliés.** Désactivé au départ. Jumelle un téléphone ou un autre ordinateur sur ton réseau de la maison
  avec un code ou un code QR. Les téléphones sont des compagnons : parcourir ton cerveau, chercher, et envoyer des
  vidéos à l'ordinateur qui fait le traitement.
- **Mondes.** Chaque catégorie a sa propre pièce 3D (une cuisine pour les recettes, une forêt pour le camping, une
  salle des serveurs pour la cybersécurité, un labo, un atelier…) dont les stations se débloquent à mesure que tu
  apprends.
- **Atlas spatial.** Tes catégories comme des planètes dans une galaxie, aux couleurs de leurs mondes.
- **Mode veille.** Le cerveau en plein écran qui danse sur la musique qui joue sur ton ordinateur (plusieurs écrans
  sur Windows et Linux).
- **Cerveau de démonstration.** `s2b demo` crée 60 fiches synthétiques en anglais pour explorer l'appli sans tes
  propres vidéos.
- **Moteurs d'IA.** Claude Code, Codex, l'API d'Anthropic ou un modèle Ollama entièrement local, avec un bouton
  « Tester ».
- **Cerveaux reliés (lobes).** Montre un autre dossier ou un autre cerveau comme un lobe en lecture seule de ton
  cerveau.
- **Boîte à outils IA, réflexes et mutations.** Le cerveau remarque les outils et les idées dans les vidéos, vérifie
  les dépôts et paquets liés avec un « système immunitaire » statique, et suggère des améliorations que tu approuves
  ou refuses. Il n'installe et ne lance jamais de code tiers.
- **File d'apprentissage** avec des voies en parallèle, tri rapide, détection des doublons, sous-catégories et une
  ligne du temps de l'évolution.
- Page publique du projet, guide de contribution, code de conduite et politique de sécurité.

### Changements

- Le README est maintenant en anglais; le français est dans `README.fr.md`.
- Les dossiers personnels utilisent les emplacements standard de chaque système.

### Sécurité

- Serveur local lié à `127.0.0.1` au départ, liste permise pour l'en-tête `Host` et protection CSRF.
- Le contenu des vidéos est toujours traité comme des données non fiables; Claude Code tourne avec un outil en
  lecture seule et sans serveur MCP.
- Les secrets sont masqués dans les journaux et rangés hors du cerveau.

## [0.1.0] - 2026-11-27

Aperçu privé (non publié).

### Ajouts

- Transformer les reels, Shorts et TikToks en fiches Markdown : téléchargement (yt-dlp), transcription locale
  (Whisper), images clés sans doublons, fiches écrites par l'IA (recettes avec quantités, techniques étape par étape
  avec images, astuces avec un encadré « à vérifier »).
- Une recherche qui ignore les accents et les pluriels simples; le cerveau lumineux 3D/2D avec régions, synapses et
  stades de croissance.
- Import d'un export Messenger/Facebook; script d'installation Windows.

[Unreleased]: https://github.com/Sd-tech-Sol/reelcortex/compare/v0.8.1...HEAD
[0.8.1]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.8.1
[0.8.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.8.0
[0.7.1]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.7.1
[0.7.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.7.0
[0.6.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.6.0
[0.5.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.5.0
[0.4.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.4.0
[0.3.1]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.3.1
[0.3.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.3.0
[0.2.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.2.0
