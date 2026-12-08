# Charte des mondes (TASK-047)

Ce que tout monde de ReelCortex respecte — les nôtres comme ceux que l'IA de l'usager propose pour une nouvelle
catégorie. Source : `reelcortex/charte.py` (le guide envoyé à l'IA est généré à partir du même catalogue; ce
document est régénéré par `python -m reelcortex.charte`). L'IA n'écrit jamais de code : une recette JSON, validée et
corrigée par le serveur (`mondes.valider_recette`); les corrections sont montrées à l'usager, qui décide d'appliquer.

```text
RÈGLES (obligatoires) :
- Un monde « dehors » (forêt, jardin, plage, montagne) n'utilise aucun objet « dedans » (pas d'évier, de frigo, de bureau à écrans); un monde « dedans » n'utilise aucun objet « dehors » (pas de feu de camp, de ruisseau).
- Chaque poste a un geste permis pour son objet (liste ci-dessous).
- 4 à 9 postes, chacun lié à un vrai thème qui revient dans les fiches; ses mots-clés apparaissent dans les fiches.
- Couleurs en #rrggbb, lisibles (sol, murs, accent; haut, bas, chapeau du personnage).
- Aucune marque, aucun personnage, nom, logo ou élément d'un jeu, d'un film ou d'une œuvre existants.
- Noms et actions dans la langue de l'usager; mots-clés dans la langue des fiches.
- Le bâtiment BrainCraft suit le sujet : un genre de la liste et des matériaux de la liste.
OBJETS (nom — lieu — gestes permis — ce que c'est) :
- plan_travail — dedans — couper, dresser, inspecter — plan de travail de cuisine avec planche et couteau
- cuisiniere — dedans — remuer, inspecter — cuisinière avec poêle et marmite
- four — dedans — enfourner, ouvrir, inspecter — four de cuisine
- evier — dedans — laver — évier d'intérieur avec robinet (jamais dehors)
- frigo — dedans — ouvrir — réfrigérateur
- table_dressage — dedans — dresser, remuer — table où l'on dresse les assiettes
- etagere_epices — dedans — inspecter — étagère à épices
- banc_muscu — dedans — soulever — banc de musculation avec barre
- tapis_course — dedans — courir — tapis de course
- tapis_yoga — partout — etirer, soulever — tapis de yoga ou d'exercice au sol
- barre_traction — partout — tirer — barre de traction
- kettlebells — partout — balancer, soulever — kettlebells sur un support
- coin_nutrition — dedans — boire — table avec shaker et fruits
- sac_frappe — partout — frapper — sac de frappe suspendu
- baie_serveurs — dedans — inspecter, brancher — baie de serveurs aux voyants clignotants
- bureau_ecrans — dedans — taper, lire — bureau avec plusieurs écrans
- poste_hacker — dedans — taper — poste sombre au code vert
- mur_ecrans — dedans — inspecter, presenter — mur d'écrans de surveillance
- armoire_reseau — dedans — brancher, inspecter — armoire réseau et câbles
- robot — partout — presenter, inspecter — petit robot
- table — partout — ecrire, lire, inspecter, compter — table de travail simple
- etagere — dedans — lire, inspecter — étagère de livres ou d'objets
- ecran — dedans — taper, lire — écran sur une table
- machine — dedans — inspecter, brancher — machine ou appareil (imprimante 3D, instrument)
- plante — partout — arroser, inspecter — plante en pot
- etabli — partout — marteler, inspecter — établi avec outils
- tableau — dedans — ecrire, presenter — tableau blanc
- fauteuil — dedans — lire, boire — fauteuil confortable
- feu_camp — dehors — remuer — feu de camp entouré de pierres
- tente — dehors — marteler — tente
- arbre — dehors — marteler, couper — sapin avec souche
- chevalet — partout — peindre — chevalet de peintre
- micro — dedans — chanter — micro de studio
- coffre — partout — ouvrir, compter — coffre
- ruisseau — dehors — puiser, laver — ruisseau avec cailloux, gourde et filtre (l'eau dehors)
- souche_carte — dehors — lire — carte et boussole posées sur une souche
- billot — dehors — marteler, couper — billot, hache et bûches cordées
- marmite_feu — dehors — remuer — chaudron sur trépied au-dessus du feu
- corde_noeuds — dehors — nouer — corde tendue entre deux arbres, bâche
- canne_peche — dehors — pecher — canne à pêche au bord de l'eau, rocher
- trousse — partout — ouvrir — trousse de premiers soins
- bac_compost — dehors — balancer, ouvrir — bac à compost en bois et fourche
- arbre_fruitier — dehors — couper, inspecter — arbre fruitier avec panier
- carre_potager — dehors — arroser, inspecter — carré potager surélevé avec légumes et arrosoir
GESTES : couper (couper ou émincer); remuer (remuer, attiser); enfourner (enfourner); laver (laver, rincer); ouvrir (ouvrir une porte ou un couvercle); dresser (disposer avec soin); soulever (soulever une charge); courir (courir); etirer (s'étirer); tirer (se hisser à une barre); balancer (balancer un poids, retourner); boire (boire); frapper (frapper); taper (taper au clavier); inspecter (examiner); brancher (brancher, réparer à genoux); lire (lire); ecrire (écrire); arroser (arroser); marteler (marteler, fendre); presenter (présenter, montrer); peindre (peindre); chanter (chanter); compter (compter); puiser (s'accroupir pour puiser de l'eau); pecher (pêcher à la ligne); nouer (faire un nœud)
BÂTIMENTS BrainCraft (genre — style) : peche (cabane de pêche sur pilotis); camping (cabane en rondins, feu, tente, lac); cuisine (maison de briques, cheminée, potager); cyber (tour de pierre et néons); labo (labo de verre); arene (arène de sport); serre (serre de jardin); atelier (atelier en planches); maison (maison)
MATÉRIAUX BrainCraft : planches, planches_sombres, rondin, brique, pierre, pierre_taillee, verre, tuile, laine, sable, gravier, neige, neon, lanterne, terre
```
